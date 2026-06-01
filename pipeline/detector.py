import base64
import json
import os
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

import cv2
import numpy as np
import redis.asyncio as redis
from shared.event_schema import EventEnvelope, EventType, MetadataPayload
from shared.logger import configure_json_logger

logger = configure_json_logger('pipeline.detector')
FRAME_SIZE = 640
CONFIDENCE_THRESHOLD = 0.35
NMS_THRESHOLD = 0.4


def load_model() -> Optional[Any]:
    model_path = os.environ.get('DETECTION_MODEL_PATH', '/models/yolov8n.onnx')
    if not model_path or not os.path.exists(model_path):
        logger.warning('YOLO model file not found at %s; using fallback detector', model_path)
        return None
    net = cv2.dnn.readNetFromONNX(model_path)
    net.setPreferableBackend(cv2.dnn.DNN_BACKEND_DEFAULT)
    net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
    logger.info('Loaded detection model from %s', model_path)
    return net


def decode_frame(image_data: str) -> Optional[Any]:
    if not image_data:
        return None
    raw = base64.b64decode(image_data)
    array = np.frombuffer(raw, dtype=np.uint8)
    frame = cv2.imdecode(array, cv2.IMREAD_COLOR)
    return frame


def extract_detections(net: Optional[Any], frame: Any) -> List[Dict[str, Any]]:
    height, width = frame.shape[:2]
    if net is None:
        return [{'bbox': [width // 4, height // 4, width // 2, height // 2], 'confidence': 0.65, 'label': 'person'}]
    blob = cv2.dnn.blobFromImage(frame, 1 / 255.0, (FRAME_SIZE, FRAME_SIZE), swapRB=True, crop=False)
    net.setInput(blob)
    outputs = net.forward()
    if outputs.ndim == 3:
        outputs = outputs[0]
    candidates = []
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
        candidates.append({'bbox': [max(0, x), max(0, y), max(1, w_box), max(1, h_box)], 'confidence': confidence, 'label': 'person'})
    if not candidates:
        return []
    boxes = [item['bbox'] for item in candidates]
    scores = [item['confidence'] for item in candidates]
    indices = cv2.dnn.NMSBoxes(boxes, scores, CONFIDENCE_THRESHOLD, NMS_THRESHOLD)
    result = []
    if len(indices) > 0:
        for entry in indices:
            idx = entry[0] if isinstance(entry, (list, tuple, np.ndarray)) else int(entry)
            result.append(candidates[idx])
    return result


async def publish_detection(redis_client: redis.Redis, event: EventEnvelope, detection: Dict[str, Any]):
    envelope = EventEnvelope(
        event_id=str(uuid.uuid4()),
        timestamp=datetime.utcnow(),
        camera_id=event.camera_id,
        store_id=event.store_id,
        event_type=EventType.detection,
        confidence=detection['confidence'],
        metadata=MetadataPayload(bbox=detection['bbox'], confidence=detection['confidence'], label=detection['label'], extra={'frame_id': event.event_id}),
    )
    await redis_client.xadd('camera.detections', {'payload': envelope.model_dump_json()})


async def run_detector():
    redis_url = os.environ.get('REDIS_URL', 'redis://redis:6379')
    redis_client = redis.from_url(redis_url)
    net = load_model()
    last_id = '0'
    while True:
        records = await redis_client.xread({'camera.frames': last_id}, count=10, block=500)
        if not records:
            continue
        for _, messages in records:
            for message_id, fields in messages:
                payload = fields.get(b'payload') or fields.get('payload')
                if isinstance(payload, bytes):
                    payload = payload.decode('utf-8')
                event_json = json.loads(payload)
                event = EventEnvelope.model_validate(event_json)
                frame_image = None
                if event.metadata.extra:
                    frame_image = event.metadata.extra.get('frame_image')
                frame = decode_frame(frame_image)
                if frame is None:
                    continue
                detections = extract_detections(net, frame)
                for detection in detections:
                    await publish_detection(redis_client, event, detection)
                last_id = message_id
