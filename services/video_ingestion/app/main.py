import asyncio
import base64
import json
import cv2
import numpy as np
import os
import time
import uuid
from datetime import datetime
from pydantic import BaseModel
import redis.asyncio as redis
from shared.config import settings
from shared.event_schema import EventEnvelope, EventType, MetadataPayload
from app.logger import configure_json_logger

logger = configure_json_logger('video_ingestion')
FRAME_SKIP = int(os.environ.get('FRAME_SKIP', '5'))
FRAME_STREAM_MAXLEN = int(os.environ.get('FRAME_STREAM_MAXLEN', '200'))
INGESTION_TARGET_FPS = float(os.environ.get('INGESTION_TARGET_FPS', '2.0'))


class CameraSource(BaseModel):
    camera_id: str
    store_id: str
    uri: str
    label: str | None = None


async def produce_frame_event(r: redis.Redis, source: CameraSource, frame_index: int, width: int, height: int, fps: float, frame_image: bytes | None = None):
    meta = {
        'frame_index': frame_index,
        'width': width,
        'height': height,
        'fps': fps,
    }
    if frame_image is not None:
        meta['frame_image'] = base64.b64encode(frame_image).decode('utf-8')

    event = EventEnvelope(
        event_id=str(uuid.uuid4()),
        timestamp=datetime.utcnow(),
        camera_id=source.camera_id,
        store_id=source.store_id,
        event_type=EventType.camera_frame,
        confidence=1.0,
        metadata=MetadataPayload(extra=meta),
    )
    payload = event.model_dump_json()
    await r.xadd('camera.frames', {'payload': payload}, maxlen=FRAME_STREAM_MAXLEN, approximate=True)
    logger.info(f'Published frame event {event.event_id} camera={source.camera_id} frame={frame_index}')


def generate_synthetic_frame(frame_index: int, width: int = 640, height: int = 480):
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    x = (frame_index * 8) % (width - 120)
    y = int((height / 2) + 100 * np.sin(frame_index * 0.12))
    y = max(0, min(y, height - 120))
    cv2.rectangle(frame, (x, y), (x + 100, y + 120), (0, 255, 0), -1)
    cv2.putText(frame, f'Demo {frame_index}', (24, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    return frame


async def stream_synthetic_camera(source: CameraSource, r: redis.Redis):
    frame_index = 0
    width = 640
    height = 480
    fps = 10.0
    logger.info(f'Starting synthetic camera {source.camera_id} uri={source.uri}')
    while True:
        try:
            frame_index += 1
            if frame_index % FRAME_SKIP != 0:
                await asyncio.sleep(0)
                continue
            frame = generate_synthetic_frame(frame_index, width, height)
            _, buf = cv2.imencode('.jpg', frame)
            await produce_frame_event(r, source, frame_index, width, height, fps, buf.tobytes())
            await asyncio.sleep(1 / max(INGESTION_TARGET_FPS, 0.1))
        except Exception as exc:
            logger.error(f'Synthetic camera error {source.camera_id}: {exc}')
            await asyncio.sleep(1)


async def stream_camera(source: CameraSource, r: redis.Redis):
    if source.uri.startswith('synthetic://'):
        await stream_synthetic_camera(source, r)
        return

    capture = None
    frame_index = 0
    while True:
        try:
            if capture is None or not capture.isOpened():
                logger.info(f'Connecting to camera {source.camera_id} uri={source.uri}')
                capture = cv2.VideoCapture(source.uri)
                await asyncio.sleep(1)
                continue
            ret, frame = await asyncio.to_thread(capture.read)
            if not ret:
                logger.warning(f'Camera {source.camera_id} read failed, reconnecting')
                capture.release()
                capture = None
                await asyncio.sleep(2)
                continue
            frame_index += 1
            if frame_index % FRAME_SKIP != 0:
                continue
            height, width = frame.shape[:2]
            fps = capture.get(cv2.CAP_PROP_FPS) or 0.0
            # encode frame as jpg to include in event (optional, can be omitted to save bandwidth)
            _, buf = cv2.imencode('.jpg', frame)
            await produce_frame_event(r, source, frame_index, width, height, fps, buf.tobytes())
            await asyncio.sleep(1 / max(INGESTION_TARGET_FPS, 0.1))
        except Exception as exc:
            logger.error(f'Camera streaming error {source.camera_id}: {exc}')
            if capture is not None:
                capture.release()
            capture = None
            await asyncio.sleep(3)


async def main():
    sources_data = settings.video_sources or []
    sources = [CameraSource(**item) for item in sources_data]
    if not sources:
        logger.warning('No video sources configured; using built-in synthetic demo feed')
        sources = [
            CameraSource(camera_id='cam-1', store_id='store-1', uri='synthetic://demo', label='Synthetic Demo Camera')
        ]

    redis_url = os.environ.get('REDIS_URL', 'redis://redis:6379')
    r = redis.from_url(redis_url)
    await r.ping()
    try:
        tasks = [asyncio.create_task(stream_camera(source, r)) for source in sources]
        await asyncio.gather(*tasks)
    finally:
        await r.close()


if __name__ == '__main__':
    asyncio.run(main())
