import asyncio
import json
import uuid
from datetime import datetime
from typing import Any, Optional

from aiokafka import AIOKafkaConsumer
from prometheus_client import Counter, start_http_server
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from shared.config import settings
from shared.event_schema import EventEnvelope, EventType
from app.logger import configure_json_logger
from app.models import Base, EventRecord, VisitorEvent, VisitorSession, ZoneDwell

logger = configure_json_logger('event_processor')
METRICS_PORT = 9103
EVENT_COUNTER = Counter('event_records_received_total', 'Total event messages consumed')
STORE_COUNTER = Counter('event_records_stored_total', 'Events stored in the database')
SESSION_COUNTER = Counter('visitor_sessions_materialized_total', 'Visitor sessions created or updated')

CAMERA_ZONES = {
    'CAM_1': 'Skincare',
    'CAM_2': 'Makeup',
    'CAM_3': 'Entry',
    'CAM_4': 'Stockroom',
    'CAM_5': 'Checkout',
}


def get_engine():
    return create_async_engine(
        settings.database_url,
        future=True,
        echo=False,
        pool_size=10,
        max_overflow=5,
    )


def get_session(engine):
    return sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)


def _metadata_dict(event: EventEnvelope) -> dict[str, Any]:
    return event.metadata.model_dump(exclude_none=True)


def _text_id(value: Any) -> Optional[str]:
    if value is None:
        return None
    return str(value)


def _bbox_dict(raw_bbox: Optional[list[float]]) -> dict[str, float]:
    if not raw_bbox or len(raw_bbox) < 4:
        return {}
    x, y, width, height = [float(value) for value in raw_bbox[:4]]
    return {'x1': x, 'y1': y, 'x2': x + width, 'y2': y + height, 'width': width, 'height': height}


def _is_staff(label: Optional[str], extra: dict[str, Any]) -> bool:
    if bool(extra.get('is_staff')):
        return True
    return (label or '').strip().lower() in {'staff', 'employee', 'associate'}


def _zone_for_event(event: EventEnvelope, extra: dict[str, Any]) -> Optional[str]:
    return event.metadata.zone_id or extra.get('zone') or extra.get('zone_id') or CAMERA_ZONES.get(event.camera_id)


async def _get_open_session(session: AsyncSession, global_track_id: str) -> Optional[VisitorSession]:
    result = await session.execute(
        select(VisitorSession)
        .where(VisitorSession.global_track_id == global_track_id)
        .order_by(VisitorSession.entry_time.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def materialize_tracking_event(session: AsyncSession, event: EventEnvelope) -> None:
    if event.event_type != EventType.tracking:
        return

    metadata = _metadata_dict(event)
    extra = metadata.get('extra') or {}
    track_id = _text_id(metadata.get('track_id'))
    if not track_id:
        return

    global_track_id = _text_id(extra.get('global_track_id') or extra.get('person_id') or track_id)
    group_id = _text_id(extra.get('group_id'))
    zone = _zone_for_event(event, extra)
    is_staff = _is_staff(metadata.get('label'), extra)
    now = event.timestamp

    existing_session = await _get_open_session(session, global_track_id)
    is_new_session = existing_session is None
    if existing_session is None:
        previous_count = await session.scalar(
            select(VisitorSession.id).where(VisitorSession.global_track_id == global_track_id).limit(1)
        )
        existing_session = VisitorSession(
            id=str(uuid.uuid4()),
            global_track_id=global_track_id,
            entry_time=now,
            entry_camera=event.camera_id,
            zones_visited=[],
            is_staff=is_staff,
            is_reentry=previous_count is not None,
        )
        session.add(existing_session)
        session.add(
            VisitorEvent(
                id=str(uuid.uuid4()),
                event_type='entry',
                track_id=track_id,
                global_track_id=global_track_id,
                camera_id=event.camera_id,
                zone=zone,
                timestamp=now,
                confidence=event.confidence,
                bounding_box=_bbox_dict(event.metadata.bbox),
                is_staff=is_staff,
                group_id=group_id,
            )
        )

    zones = list(existing_session.zones_visited or [])
    if zone and zone not in zones:
        zones.append(zone)
        existing_session.zones_visited = zones

    existing_session.exit_time = now
    existing_session.exit_camera = event.camera_id
    existing_session.dwell_minutes = max((now - existing_session.entry_time).total_seconds() / 60.0, 0.0)
    existing_session.is_staff = existing_session.is_staff or is_staff

    if zone:
        session.add(
            VisitorEvent(
                id=str(uuid.uuid4()),
                event_type='zone_enter',
                track_id=track_id,
                global_track_id=global_track_id,
                camera_id=event.camera_id,
                zone=zone,
                timestamp=now,
                confidence=event.confidence,
                bounding_box=_bbox_dict(event.metadata.bbox),
                is_staff=is_staff,
                group_id=group_id,
            )
        )
        open_zone = (
            await session.execute(
                select(ZoneDwell)
                .where(ZoneDwell.session_id == uuid.UUID(str(existing_session.id)))
                .order_by(ZoneDwell.enter_time.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if open_zone and open_zone.zone == zone:
            open_zone.exit_time = now
            open_zone.dwell_seconds = max((now - open_zone.enter_time).total_seconds(), 0.0)
        else:
            if open_zone and open_zone.exit_time is None:
                open_zone.exit_time = now
                open_zone.dwell_seconds = max((now - open_zone.enter_time).total_seconds(), 0.0)
            session.add(
                ZoneDwell(
                    id=str(uuid.uuid4()),
                    session_id=str(existing_session.id),
                    global_track_id=global_track_id,
                    zone=zone,
                    camera_id=event.camera_id,
                    enter_time=now,
                    exit_time=now if not is_new_session else None,
                    dwell_seconds=0.0 if not is_new_session else None,
                )
            )

    SESSION_COUNTER.inc()


async def persist_event(session: AsyncSession, data: Any) -> None:
    event = EventEnvelope.model_validate(data)
    record = EventRecord(
        event_id=event.event_id,
        timestamp=event.timestamp,
        camera_id=event.camera_id,
        store_id=event.store_id,
        event_type=event.event_type.value,
        confidence=event.confidence,
        meta=event.metadata.model_dump(),
        raw_payload=data,
    )
    session.add(record)
    await materialize_tracking_event(session, event)
    await session.commit()
    STORE_COUNTER.inc()
    logger.info('Stored event %s type=%s camera=%s', event.event_id, event.event_type, event.camera_id)


async def consume_events():
    consumer = AIOKafkaConsumer(
        'camera.frames',
        'camera.detections',
        'camera.tracking',
        'analytics.events',
        'alert.events',
        bootstrap_servers=settings.kafka_bootstrap,
        auto_offset_reset='earliest',
        value_deserializer=lambda v: json.loads(v.decode('utf-8')),
        enable_auto_commit=True,
    )
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = get_session(engine)
    await consumer.start()
    try:
        async for message in consumer:
            EVENT_COUNTER.inc()
            try:
                async with session_factory() as session:
                    await persist_event(session, message.value)
            except Exception as exc:
                logger.error('Error persisting event: %s', exc)
    finally:
        await consumer.stop()
        await engine.dispose()


async def main():
    start_http_server(METRICS_PORT)
    logger.info('Event processor started, metrics available on port %d', METRICS_PORT)
    await consume_events()


if __name__ == '__main__':
    asyncio.run(main())
