import asyncio
import json
import uuid
from datetime import datetime
from typing import Any, Dict

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from redis.asyncio import from_url
from prometheus_client import Counter, start_http_server
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from shared.config import settings
from shared.event_schema import EventEnvelope, EventType, MetadataPayload
from app.logger import configure_json_logger
from app.models import AlertRecord, Base

logger = configure_json_logger('alerting')
METRICS_PORT = 9105
TRACKING_COUNT = Counter('alerting_tracking_events_total', 'Tracking events consumed for alerting')
ALERT_CREATED = Counter('alerts_created_total', 'Number of alerts created')

THRESHOLD_ACTIVE = 6


def get_engine():
    return create_async_engine(settings.database_url, future=True, echo=False, pool_size=10, max_overflow=5)


def get_session(engine):
    return sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)


async def publish_redis_alert(redis_url: str, alert_payload: Dict[str, Any]) -> None:
    redis = from_url(redis_url, encoding='utf-8', decode_responses=True)
    await redis.publish('alerts.updates', json.dumps(alert_payload))
    await redis.close()


async def create_alert(session: AsyncSession, producer: AIOKafkaProducer, event: EventEnvelope, active_count: int) -> None:
    alert_id = str(uuid.uuid4())
    alert_type = 'crowd_threshold'
    severity = 'critical' if active_count >= THRESHOLD_ACTIVE else 'warning'
    payload = {
        'alert_id': alert_id,
        'timestamp': datetime.utcnow().isoformat(),
        'camera_id': event.camera_id,
        'store_id': event.store_id,
        'severity': severity,
        'alert_type': alert_type,
        'confidence': float(event.confidence or 0.0),
        'metadata': {
            'active_tracks': active_count,
            'track_id': event.metadata.track_id,
            'bbox': event.metadata.bbox,
        },
        'resolved': False,
    }
    record = AlertRecord(
        alert_id=alert_id,
        timestamp=datetime.utcnow(),
        camera_id=event.camera_id,
        store_id=event.store_id,
        severity=severity,
        alert_type=alert_type,
        confidence=float(event.confidence or 0.0),
        meta=payload['metadata'],
        resolved=False,
    )
    session.add(record)
    await session.commit()
    ALERT_CREATED.inc()
    await producer.send_and_wait('alert.events', json.dumps(payload).encode('utf-8'))
    await publish_redis_alert(f'redis://{settings.redis_host}:{settings.redis_port}', payload)
    logger.info('Created alert %s camera=%s active_tracks=%d', alert_id, event.camera_id, active_count)


async def process_tracking(engine):
    consumer = AIOKafkaConsumer(
        'camera.tracking',
        bootstrap_servers=settings.kafka_bootstrap,
        auto_offset_reset='earliest',
        value_deserializer=lambda v: json.loads(v.decode('utf-8')),
        enable_auto_commit=True,
    )
    producer = AIOKafkaProducer(bootstrap_servers=settings.kafka_bootstrap)
    session_factory = get_session(engine)
    active_counts: Dict[str, int] = {}
    recent_alerts: Dict[str, bool] = {}

    await consumer.start()
    await producer.start()
    try:
        async for message in consumer:
            TRACKING_COUNT.inc()
            try:
                event = EventEnvelope.model_validate(message.value)
                if event.event_type != EventType.tracking:
                    continue
                active_counts.setdefault(event.camera_id, 0)
                active_counts[event.camera_id] = active_counts[event.camera_id] + 1
                if active_counts[event.camera_id] >= THRESHOLD_ACTIVE and not recent_alerts.get(event.camera_id, False):
                    async with session_factory() as session:
                        await create_alert(session, producer, event, active_counts[event.camera_id])
                    recent_alerts[event.camera_id] = True
                if active_counts[event.camera_id] < THRESHOLD_ACTIVE:
                    recent_alerts[event.camera_id] = False
            except Exception as exc:
                logger.error('Alerting failure: %s', exc)
    finally:
        await consumer.stop()
        await producer.stop()


async def main():
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    start_http_server(METRICS_PORT)
    logger.info('Alerting service started, metrics available on port %d', METRICS_PORT)
    await process_tracking(engine)


if __name__ == '__main__':
    asyncio.run(main())
