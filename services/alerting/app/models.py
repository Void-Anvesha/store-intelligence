from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Float, JSON, Boolean
from sqlalchemy.orm import declarative_base

Base = declarative_base()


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
