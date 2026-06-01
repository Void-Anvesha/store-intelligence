from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class AnalyticsRecord(Base):
    __tablename__ = 'analytics'

    id = Column(Integer, primary_key=True, index=True)
    metric_name = Column(String(100), index=True, nullable=False)
    store_id = Column(String(64), index=True, nullable=False)
    camera_id = Column(String(64), nullable=True)
    value = Column(Float, nullable=False)
    payload = Column(JSON, default={})
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)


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
