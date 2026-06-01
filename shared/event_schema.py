from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class EventType(str, Enum):
    camera_frame = 'camera.frame'
    detection = 'detection.event'
    tracking = 'tracking.event'
    analytics = 'analytics.event'
    anomaly = 'anomaly.event'
    alert = 'alert.event'


class MetadataPayload(BaseModel):
    bbox: Optional[List[float]] = None
    confidence: Optional[float] = None
    label: Optional[str] = None
    track_id: Optional[str] = None
    zone_id: Optional[str] = None
    fps: Optional[float] = None
    cpu: Optional[float] = None
    gpu: Optional[float] = None
    extra: Optional[Dict[str, Any]] = None


class EventEnvelope(BaseModel):
    event_id: str
    timestamp: datetime
    camera_id: str
    store_id: str
    event_type: EventType
    schema_version: str = 'v1'
    confidence: Optional[float] = None
    metadata: MetadataPayload = Field(default_factory=MetadataPayload)
