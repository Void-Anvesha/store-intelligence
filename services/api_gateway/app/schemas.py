from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, constr


class CameraCreate(BaseModel):
    camera_id: constr(min_length=1)
    store_id: constr(min_length=1)
    uri: constr(min_length=1)
    label: Optional[str] = None
    active: bool = True
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class CameraResponse(CameraCreate):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    created_at: datetime
    metadata: Dict[str, Any] = Field(default_factory=dict, validation_alias='meta')


class EventFilterParams(BaseModel):
    camera_id: Optional[str] = None
    store_id: Optional[str] = None
    event_type: Optional[str] = None
    limit: int = 50
    offset: int = 0


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    event_id: str
    timestamp: datetime
    camera_id: str
    store_id: str
    event_type: str
    confidence: Optional[float]
    metadata: Dict[str, Any] = Field(default_factory=dict, validation_alias='meta')


class AnalyticsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    metric_name: str
    store_id: str
    camera_id: Optional[str]
    value: float
    payload: Dict[str, Any]
    timestamp: datetime


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    alert_id: str
    timestamp: datetime
    camera_id: Optional[str]
    store_id: Optional[str]
    severity: str
    alert_type: str
    confidence: Optional[float]
    metadata: Dict[str, Any] = Field(default_factory=dict, validation_alias='meta')
    resolved: bool


class TokenRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = 'bearer'


# ----- Additional response models used by routers -----


class HeatmapCell(BaseModel):
    camera_id: str
    cell_x: int
    cell_y: int
    density: int


class HeatmapResponse(BaseModel):
    heatmap: List[HeatmapCell]
    grid_size: int


class MetricsResponse(BaseModel):
    store_id: str
    date: str
    total_visitors: int
    unique_visitors: int
    live_occupancy: int
    reentry_count: int
    staff_excluded: int
    avg_dwell_time_minutes: float
    peak_hour: str
    transactions_count: int
    conversion_rate: float
    revenue_gmv: float
    revenue_nmv: float
    cameras_active: int
    last_updated: datetime


class ZoneResponse(BaseModel):
    zone: str
    avg_dwell_sec: float
    traffic_count: int
    camera: str


class HourlyDataPoint(BaseModel):
    hour: str
    visitors: int
    transactions: int


class SalesCorrelationResponse(BaseModel):
    correlation_coefficient: float
    peak_sales_hour: str
    peak_footfall_hour: str
    lag_minutes: int
    hourly_data: List[HourlyDataPoint]
    insight: str


class FunnelStage(BaseModel):
    stage: str
    count: int
    pct: float


class FunnelResponse(BaseModel):
    funnel: List[FunnelStage]
    session_based: bool
    double_counting_prevented: bool
    staff_excluded: bool


class AnomalyResponse(BaseModel):
    alert_id: str
    anomaly_type: str
    description: str
    severity: str
    camera_id: Optional[str]
    zone: Optional[str]
    timestamp: datetime
    metadata: Dict[str, Any] = Field(default_factory=dict, validation_alias='meta')
    resolved: bool
