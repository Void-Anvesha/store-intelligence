from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, constr


class CameraCreate(BaseModel):
    camera_id: constr(min_length=1)
    store_id: constr(min_length=1)
    uri: constr(min_length=1)
    label: Optional[str] = None
    active: bool = True
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class CameraResponse(CameraCreate):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True


class EventResponse(BaseModel):
    event_id: str
    timestamp: datetime
    camera_id: str
    store_id: str
    event_type: str
    confidence: Optional[float]
    metadata: Dict[str, Any]

    class Config:
        orm_mode = True


class AnalyticsResponse(BaseModel):
    metric_name: str
    store_id: str
    camera_id: Optional[str]
    value: float
    payload: Dict[str, Any]
    timestamp: datetime

    class Config:
        orm_mode = True


class AlertResponse(BaseModel):
    alert_id: str
    timestamp: datetime
    camera_id: Optional[str]
    store_id: Optional[str]
    severity: str
    alert_type: str
    confidence: Optional[float]
    metadata: Dict[str, Any]
    resolved: bool

    class Config:
        orm_mode = True


class UserCreate(BaseModel):
    username: constr(min_length=1)
    password: constr(min_length=8)
    full_name: Optional[str] = None
    email: Optional[str] = None


class UserResponse(BaseModel):
    id: str
    username: str
    full_name: Optional[str]
    email: Optional[str]
    is_active: bool
    is_superuser: bool

    class Config:
        orm_mode = True


class TokenRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = 'bearer'
