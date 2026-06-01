import asyncio
import json
import uuid
from datetime import datetime
from typing import Dict, List, Optional

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from prometheus_client import Counter, start_http_server
from pydantic import BaseModel

from shared.config import settings
from shared.event_schema import EventEnvelope, EventType, MetadataPayload
from app.logger import configure_json_logger

logger = configure_json_logger('tracking')
METRICS_PORT = 9102
REQUEST_COUNTER = Counter('tracking_events_total', 'Number of detection messages received')
TRACKED_COUNTER = Counter('tracked_objects_total', 'Number of tracking objects published')


class KafkaDetectionEvent(BaseModel):
    event_id: str
    timestamp: datetime
    camera_id: str
    store_id: str
    event_type: EventType
    confidence: float
    metadata: MetadataPayload


class Track:
    def __init__(self, track_id: str, bbox: List[int], label: str, confidence: float):
        self.track_id = track_id
        self.bbox = bbox
        self.label = label
        self.confidence = confidence
        self.last_seen = datetime.utcnow()
        self.missed = 0

    def update(self, bbox: List[int], confidence: float) -> None:
        self.bbox = bbox
        self.confidence = confidence
        self.last_seen = datetime.utcnow()
        self.missed = 0


def iou(box_a: List[int], box_b: List[int]) -> float:
    x1 = max(box_a[0], box_b[0])
    y1 = max(box_a[1], box_b[1])
    x2 = min(box_a[0] + box_a[2], box_b[0] + box_b[2])
    y2 = min(box_a[1] + box_a[3], box_b[1] + box_b[3])
    inter_area = max(0, x2 - x1) * max(0, y2 - y1)
    a_area = box_a[2] * box_a[3]
    b_area = box_b[2] * box_b[3]
    if a_area == 0 or b_area == 0:
        return 0.0
    return inter_area / float(a_area + b_area - inter_area)


class CameraTracker:
    def __init__(self) -> None:
        self.tracks: List[Track] = []

    def update(self, detections: List[Dict[str, any]]) -> List[Track]:
        matched = set()
        for detection in sorted(detections, key=lambda d: -d['confidence']):
            best_track = None
            best_iou = 0.25
            for track in self.tracks:
                if track.track_id in matched:
                    continue
                score = iou(track.bbox, detection['bbox'])
                if score > best_iou:
                    best_iou = score
                    best_track = track
            if best_track is not None:
                best_track.update(detection['bbox'], detection['confidence'])
                matched.add(best_track.track_id)
            else:
                new_track = Track(str(uuid.uuid4()), detection['bbox'], detection.get('label', 'person'), detection['confidence'])
                self.tracks.append(new_track)
                matched.add(new_track.track_id)

        for track in self.tracks:
            if track.track_id not in matched:
                track.missed += 1

        self.tracks = [track for track in self.tracks if track.missed < 5]
        return [track for track in self.tracks if track.track_id in matched]


async def publish_tracking(producer: AIOKafkaProducer, event: KafkaDetectionEvent, track: Track) -> None:
    envelope = EventEnvelope(
        event_id=str(uuid.uuid4()),
        timestamp=datetime.utcnow(),
        camera_id=event.camera_id,
        store_id=event.store_id,
        event_type=EventType.tracking,
        confidence=track.confidence,
        metadata=MetadataPayload(
            bbox=track.bbox,
            confidence=track.confidence,
            label=track.label,
            track_id=track.track_id,
            extra={
                'source_event_id': event.event_id,
            },
        ),
    )
    await producer.send_and_wait('camera.tracking', envelope.model_dump_json().encode('utf-8'))
    TRACKED_COUNTER.inc()
    logger.info('Published track %s camera=%s label=%s confidence=%.2f', track.track_id, event.camera_id, track.label, track.confidence)


async def consume_detections() -> None:
    consumer = AIOKafkaConsumer(
        'camera.detections',
        bootstrap_servers=settings.kafka_bootstrap,
        auto_offset_reset='earliest',
        value_deserializer=lambda v: json.loads(v.decode('utf-8')),
        enable_auto_commit=True,
    )
    producer = AIOKafkaProducer(bootstrap_servers=settings.kafka_bootstrap)
    await consumer.start()
    await producer.start()
    trackers: Dict[str, CameraTracker] = {}
    try:
        async for message in consumer:
            REQUEST_COUNTER.inc()
            try:
                payload = message.value
                event = KafkaDetectionEvent.model_validate(payload)
                if event.event_type != EventType.detection or not event.metadata.bbox:
                    continue
                camera_id = event.camera_id
                tracker = trackers.setdefault(camera_id, CameraTracker())
                detections = [
                    {
                        'bbox': event.metadata.bbox,
                        'confidence': event.metadata.confidence or 0.0,
                        'label': event.metadata.label or 'person',
                    }
                ]
                updated = tracker.update(detections)
                for track in updated:
                    await publish_tracking(producer, event, track)
            except Exception as exc:
                logger.error('Tracking failure: %s', exc)
    finally:
        await consumer.stop()
        await producer.stop()


async def main() -> None:
    start_http_server(METRICS_PORT)
    logger.info('Tracking service started, metrics available on port %d', METRICS_PORT)
    await consume_detections()


if __name__ == '__main__':
    asyncio.run(main())
