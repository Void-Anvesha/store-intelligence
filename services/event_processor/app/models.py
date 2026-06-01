from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import declarative_base

Base = declarative_base()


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


class VisitorEvent(Base):
    __tablename__ = 'visitor_events'
    id = Column(UUID(as_uuid=False), primary_key=True)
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
    id = Column(UUID(as_uuid=False), primary_key=True)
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
    id = Column(UUID(as_uuid=False), primary_key=True)
    session_id = Column(UUID(as_uuid=False), ForeignKey('visitor_sessions.id', ondelete='CASCADE'), nullable=False)
    global_track_id = Column(String(128), nullable=False)
    zone = Column(String(128), nullable=False)
    camera_id = Column(String(64), nullable=False)
    enter_time = Column(DateTime, nullable=False)
    exit_time = Column(DateTime, nullable=True)
    dwell_seconds = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
