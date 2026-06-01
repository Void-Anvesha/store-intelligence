from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Anomaly
from app.schemas import AnomalyResponse

router = APIRouter(tags=['anomalies'])


@router.get('/anomalies', response_model=list[AnomalyResponse])
async def get_anomalies(
    severity: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    from_ts: Optional[datetime] = Query(None, alias='from'),
    db: AsyncSession = Depends(get_db),
):
    query = select(Anomaly)
    if severity:
        query = query.where(Anomaly.severity == severity)
    if from_ts:
        query = query.where(Anomaly.timestamp >= from_ts)
    query = query.order_by(Anomaly.timestamp.desc()).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()
