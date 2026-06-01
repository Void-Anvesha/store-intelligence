from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, JSON, Text, ForeignKey
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import declarative_base
from datetime import datetime

Base = declarative_base()


class Camera(Base):
    __tablename__ = 'cameras'
    id = Column(Integer, primary_key=True, index=True)
    camera_id = Column(String(64), unique=True, index=True, nullable=False)
    store_id = Column(String(64), index=True, nullable=False)
    label = Column(String(128), nullable=True)
    uri = Column(String(256), nullable=False)
    active = Column(Boolean, default=True)
    meta = Column('metadata', JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)


class VisitorEvent(Base):
    __tablename__ = 'visitor_events'
    id = Column(String(36), primary_key=True)
    event_type = Column(String(50), nullable=False)
    track_id = Column(String(128), nullable=False)
    global_track_id = Column(String(128), nullable=True)
    camera_id = Column(String(64), nullable=False)
    zone = Column(String(128), nullable=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    confidence = Column(Float, nullable=True)
    bounding_box = Column(JSON, default={})
    is_staff = Column(Boolean, default=False)
    group_id = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    @property
    def event_id(self):
        return str(self.id)


class EventRecord(Base):
    __tablename__ = 'events'
    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String(128), unique=True, index=True, nullable=False)
    timestamp = Column(DateTime, index=True, nullable=False)
    camera_id = Column(String(64), index=True, nullable=False)
    store_id = Column(String(64), index=True, nullable=False)
    event_type = Column(String(64), index=True, nullable=False)
    confidence = Column(Float, nullable=True)
    meta = Column('metadata', JSON, default={})
    raw_payload = Column(JSON, default={})


class AnalyticsRecord(Base):
    __tablename__ = 'analytics'
    id = Column(Integer, primary_key=True, index=True)
    metric_name = Column(String(100), index=True, nullable=False)
    store_id = Column(String(64), index=True, nullable=False)
    camera_id = Column(String(64), nullable=True)
    value = Column(Float, nullable=False)
    payload = Column(JSON, default={})
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)


class AlertRecord(Base):
    __tablename__ = 'alerts'
    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(String(128), unique=True, index=True, nullable=False)
    timestamp = Column(DateTime, index=True, nullable=False)
    camera_id = Column(String(64), nullable=True)
    store_id = Column(String(64), nullable=True)
    severity = Column(String(32), nullable=False)
    alert_type = Column(String(100), nullable=False)
    confidence = Column(Float, nullable=True)
    meta = Column('metadata', JSON, default={})
    resolved = Column(Boolean, default=False)


class VisitorSession(Base):
    __tablename__ = 'visitor_sessions'
    id = Column(String(36), primary_key=True)
    global_track_id = Column(String(128), nullable=False)
    entry_time = Column(DateTime, index=True, nullable=False)
    exit_time = Column(DateTime, nullable=True)
    dwell_minutes = Column(Float, nullable=True)
    entry_camera = Column(String(64), nullable=False)
    exit_camera = Column(String(64), nullable=True)
    zones_visited = Column(ARRAY(String), default=[])
    is_staff = Column(Boolean, default=False)
    is_reentry = Column(Boolean, default=False)
    converted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class ZoneDwell(Base):
    __tablename__ = 'zone_dwell'
    id = Column(String(36), primary_key=True)
    session_id = Column(String(36), ForeignKey('visitor_sessions.id', ondelete='CASCADE'), nullable=False)
    global_track_id = Column(String(128), nullable=False)
    zone = Column(String(128), nullable=False)
    camera_id = Column(String(64), nullable=False)
    enter_time = Column(DateTime, nullable=False)
    exit_time = Column(DateTime, nullable=True)
    dwell_seconds = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Anomaly(Base):
    __tablename__ = 'anomalies'
    id = Column(String(36), primary_key=True)
    anomaly_type = Column(String(64), nullable=False)
    description = Column(Text, nullable=False)
    severity = Column(String(16), nullable=False)
    camera_id = Column(String(64), nullable=True)
    zone = Column(String(128), nullable=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    metadata_json = Column('metadata', JSON, default={})
    resolved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    @property
    def alert_id(self):
        return str(self.id)


class Transaction(Base):
    __tablename__ = 'transactions'
    id = Column(String(36), primary_key=True)
    order_id = Column(String(128), unique=True, nullable=False)
    invoice_number = Column(String(128), nullable=True)
    order_date = Column(DateTime, nullable=True)
    order_time = Column(DateTime, nullable=True)
    order_timestamp = Column(DateTime, index=True, nullable=True)
    store_id = Column(String(64), nullable=True)
    customer_name = Column(String(256), nullable=True)
    customer_number = Column(String(64), nullable=True)
    product_name = Column(String(256), nullable=True)
    brand_name = Column(String(256), nullable=True)
    dep_name = Column(String(128), nullable=True)
    sub_category = Column(String(128), nullable=True)
    brand_type = Column(String(128), nullable=True)
    salesperson_id = Column(String(128), nullable=True)
    salesperson_name = Column(String(256), nullable=True)
    qty = Column(Integer, nullable=True)
    gmv = Column(Float, nullable=True)
    nmv = Column(Float, nullable=True)
    total_amount = Column(Float, nullable=True)
    linked_session_id = Column(String(36), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class CameraStatus(Base):
    __tablename__ = 'camera_status'
    camera_id = Column(String(64), primary_key=True)
    is_active = Column(Boolean, default=True)
    last_heartbeat = Column(DateTime, nullable=True)
    total_frames = Column(Integer, default=0)
    fps_current = Column(Float, nullable=True)
    zone_covered = Column(String(128), nullable=True)
    error_message = Column(String(256), nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow)


class User(Base):
    __tablename__ = 'users'
    id = Column(String(64), primary_key=True, index=True)
    username = Column(String(128), unique=True, index=True, nullable=False)
    hashed_password = Column(String(256), nullable=False)
    full_name = Column(String(256), nullable=True)
    email = Column(String(256), unique=True, nullable=True)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    roles = Column(ARRAY(String), default=[])
    created_at = Column(DateTime, default=datetime.utcnow)
