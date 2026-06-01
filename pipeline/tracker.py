import asyncio
import json
import os
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import redis.asyncio as redis
from shared.event_schema import EventEnvelope, EventType, MetadataPayload
from shared.logger import configure_json_logger

logger = configure_json_logger('pipeline.tracker')
IOU_THRESHOLD = 0.3
TRACK_TIMEOUT = timedelta(seconds=5)


class Track:
    def __init__(self, track_id: str, camera_id: str, bbox: List[int], store_id: str):
        self.track_id = track_id
        self.camera_id = camera_id
        self.bbox = bbox
        self.store_id = store_id
        self.last_seen = datetime.utcnow()

    def update(self, bbox: List[int]):
        self.bbox = bbox
        self.last_seen = datetime.utcnow()


def calculate_iou(a: List[int], b: List[int]) -> float:
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[0] + a[2], b[0] + b[2])
    y2 = min(a[1] + a[3], b[1] + b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    union = a[2] * a[3] + b[2] * b[3] - inter
    return inter / union if union > 0 else 0.0


async def publish_track(redis_client: redis.Redis, source_event: EventEnvelope, track_id: str):
    envelope = EventEnvelope(
        event_id=str(uuid.uuid4()),
        timestamp=datetime.utcnow(),
        camera_id=source_event.camera_id,
        store_id=source_event.store_id,
        event_type=EventType.tracking,
        confidence=source_event.confidence,
        metadata=MetadataPayload(bbox=source_event.metadata.bbox, confidence=source_event.confidence, label=source_event.metadata.label, extra={'track_id': track_id}),
    )
    await redis_client.xadd('tracking.events', {'payload': envelope.model_dump_json()})


async def run_tracker():
    redis_url = os.environ.get('REDIS_URL', 'redis://redis:6379')
    redis_client = redis.from_url(redis_url)
    active_tracks: Dict[str, Track] = {}
    last_id = '0'

    while True:
        records = await redis_client.xread({'camera.detections': last_id}, count=10, block=500)
        if not records:
            continue
        for _, messages in records:
            for message_id, fields in messages:
                payload = fields.get(b'payload') or fields.get('payload')
                if isinstance(payload, bytes):
                    payload = payload.decode('utf-8')
                event_json = json.loads(payload)
                event = EventEnvelope.model_validate(event_json)
                bbox = event.metadata.bbox
                best_match = None
                best_iou = 0.0
                for track in list(active_tracks.values()):
                    if track.camera_id != event.camera_id:
                        continue
                    iou = calculate_iou(bbox, track.bbox)
                    if iou > best_iou and iou >= IOU_THRESHOLD:
                        best_iou = iou
                        best_match = track
                if best_match:
                    best_match.update(bbox)
                    track_id = best_match.track_id
                else:
                    track_id = str(uuid.uuid4())
                    active_tracks[track_id] = Track(track_id, event.camera_id, bbox, event.store_id)
                await publish_track(redis_client, event, track_id)
                last_id = message_id
        now = datetime.utcnow()
        for tid, track in list(active_tracks.items()):
            if now - track.last_seen > TRACK_TIMEOUT:
                del active_tracks[tid]
        await asyncio.sleep(0.1)
