import asyncio
import base64
import json
import os
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

import cv2
import numpy as np
import redis.asyncio as redis
from aiokafka import AIOKafkaProducer
from prometheus_client import Counter, start_http_server
from pydantic import BaseModel

from shared.config import settings
from shared.event_schema import EventEnvelope, EventType, MetadataPayload
from app.logger import configure_json_logger

logger = configure_json_logger('detection')
FRAME_SIZE = 640
CONFIDENCE_THRESHOLD = 0.35
NMS_THRESHOLD = 0.4
METRICS_PORT = 9101
REQUEST_COUNTER = Counter('detection_events_total', 'Number of detection events processed')
DETECTED_COUNTER = Counter('detection_objects_total', 'Number of detection objects published')

COCO_CLASSES = [
    'person', 'bicycle', 'car', 'motorbike', 'aeroplane', 'bus', 'train', 'truck',
    'boat', 'traffic light', 'fire hydrant', 'stop sign', 'parking meter', 'bench',
    'bird', 'cat', 'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra',
    'giraffe', 'backpack', 'umbrella', 'handbag', 'tie', 'suitcase', 'frisbee',
    'skis', 'snowboard', 'sports ball', 'kite', 'baseball bat', 'baseball glove',
    'skateboard', 'surfboard', 'tennis racket', 'bottle', 'wine glass', 'cup',
    'fork', 'knife', 'spoon', 'bowl', 'banana', 'apple', 'sandwich', 'orange',
    'broccoli', 'carrot', 'hot dog', 'pizza', 'donut', 'cake', 'chair', 'sofa',
    'pottedplant', 'bed', 'diningtable', 'toilet', 'tvmonitor', 'laptop', 'mouse',
    'remote', 'keyboard', 'cell phone', 'microwave', 'oven', 'toaster', 'sink',
    'refrigerator', 'book', 'clock', 'vase', 'scissors', 'teddy bear', 'hair drier',
    'toothbrush',
]


class CameraFrameEvent(BaseModel):
    event_id: str
    timestamp: datetime
    camera_id: str
    store_id: str
    event_type: EventType
    confidence: float
    metadata: MetadataPayload


def load_model() -> Optional[cv2.dnn_Net]:
    model_path = os.environ.get('DETECTION_MODEL_PATH', '/models/yolov8n.onnx')
    if not model_path or not os.path.exists(model_path):
        logger.warning('YOLO model file not found at %s; detection service will use fallback boxes', model_path)
        return None

    net = cv2.dnn.readNetFromONNX(model_path)
    net.setPreferableBackend(cv2.dnn.DNN_BACKEND_DEFAULT)
    net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
    logger.info('Loaded YOLO detection model from %s', model_path)
    return net


def decode_frame(encoded_image: Optional[str]) -> Optional[Any]:
    if not encoded_image:
        return None
    try:
        raw = base64.b64decode(encoded_image)
        matrix = np.frombuffer(raw, dtype=np.uint8)
        frame = cv2.imdecode(matrix, cv2.IMREAD_COLOR)
        return frame
    except Exception as exc:
        logger.error('Unable to decode frame image: %s', exc)
        return None


def extract_detections(net: Optional[Any], frame: Any) -> List[Dict[str, Any]]:
    height, width = frame.shape[:2]
    if net is None:
        logger.debug('Using fallback detection for frame size %dx%d', width, height)
        return [
            {
                'bbox': [width // 4, height // 4, width // 2, height // 2],
                'confidence': 0.6,
                'label': 'person',
            }
        ]

    blob = cv2.dnn.blobFromImage(frame, 1 / 255.0, (FRAME_SIZE, FRAME_SIZE), swapRB=True, crop=False)
    net.setInput(blob)
    outputs = net.forward()
    if outputs.ndim == 3:
        outputs = outputs[0]

    candidates: List[Dict[str, Any]] = []
    for row in outputs:
        if len(row) < 6:
            continue
        x_c, y_c, w_box, h_box, objectness = row[:5]
        class_scores = row[5:]
        if class_scores.size == 0:
            continue
        class_id = int(np.argmax(class_scores))
        confidence = float(objectness * class_scores[class_id])
        if confidence < CONFIDENCE_THRESHOLD or class_id != 0:
            continue

        x = int((x_c - w_box / 2.0) * width)
        y = int((y_c - h_box / 2.0) * height)
        w_box = int(w_box * width)
        h_box = int(h_box * height)

        candidates.append({
            'bbox': [max(0, x), max(0, y), max(1, w_box), max(1, h_box)],
            'confidence': confidence,
            'label': COCO_CLASSES[class_id] if class_id < len(COCO_CLASSES) else 'object',
        })

    if not candidates:
        return []

    boxes = [item['bbox'] for item in candidates]
    scores = [item['confidence'] for item in candidates]
    indices = cv2.dnn.NMSBoxes(boxes, scores, CONFIDENCE_THRESHOLD, NMS_THRESHOLD)
    result: List[Dict[str, Any]] = []
    if len(indices) > 0:
        for entry in indices:
            idx = entry[0] if isinstance(entry, (list, tuple, np.ndarray)) else int(entry)
            result.append(candidates[idx])
    return result


async def publish_detection(producer: AIOKafkaProducer, source: CameraFrameEvent, frame_index: int, fps: float, detection: Dict[str, Any]):
    event = EventEnvelope(
        event_id=str(uuid.uuid4()),
        timestamp=datetime.utcnow(),
        camera_id=source.camera_id,
        store_id=source.store_id,
        event_type=EventType.detection,
        confidence=detection.get('confidence', 0.0),
        metadata=MetadataPayload(
            bbox=detection.get('bbox'),
            confidence=detection.get('confidence'),
            label=detection.get('label'),
            extra={
                'frame_index': frame_index,
                'fps': fps,
            },
        ),
    )
    await producer.send_and_wait('camera.detections', event.model_dump_json().encode('utf-8'))
    DETECTED_COUNTER.inc()
    logger.info('Published detection %s camera=%s label=%s conf=%.2f', event.event_id, source.camera_id, detection.get('label'), detection.get('confidence'))


async def process_frames(net: Optional[Any]):
    redis_url = os.environ.get('REDIS_URL', 'redis://redis:6379')
    r = redis.from_url(redis_url)
    await r.ping()
    producer = AIOKafkaProducer(bootstrap_servers=settings.kafka_bootstrap)
    await producer.start()

    last_id = '0'
    consumer_name = f'detection-{uuid.uuid4().hex}'

    try:
        while True:
            try:
                resp = await r.xread({'camera.frames': last_id}, count=10, block=1000)
                if not resp:
                    continue
                for stream_key, messages in resp:
                    for msg_id, fields in messages:
                        try:
                            REQUEST_COUNTER.inc()
                            payload = fields.get(b'payload') or fields.get('payload')
                            if isinstance(payload, bytes):
                                payload = payload.decode('utf-8')
                            data = json.loads(payload)
                            frame_event = CameraFrameEvent.model_validate(data)
                            frame = decode_frame(frame_event.metadata.extra.get('frame_image') if frame_event.metadata.extra else None)
                            if frame is None:
                                logger.warning('Skipping frame event %s because image is missing or invalid', frame_event.event_id)
                                last_id = msg_id
                                continue
                            detections = extract_detections(net, frame)
                            for detection in detections:
                                await publish_detection(producer, frame_event, frame_event.metadata.extra.get('frame_index', 0), frame_event.metadata.extra.get('fps', 0.0), detection)
                        except Exception as exc:
                            logger.error('Failed to process frame event: %s', exc)
                        finally:
                            last_id = msg_id
            except Exception as exc:
                logger.error('Redis read error: %s', exc)
                await asyncio.sleep(1)
    finally:
        await producer.stop()


async def main():
    net = load_model()
    start_http_server(METRICS_PORT)
    logger.info('Starting detection service with metrics on port %d', METRICS_PORT)
    await process_frames(net)


if __name__ == '__main__':
    asyncio.run(main())
