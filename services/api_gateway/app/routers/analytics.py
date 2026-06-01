from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import AnalyticsRecord
from app.schemas import AnalyticsResponse
from app.auth import get_current_user

router = APIRouter(tags=['analytics'])


@router.get('/analytics/footfall', response_model=List[AnalyticsResponse])
async def footfall(
    store_id: str | None = Query(None),
    camera_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(AnalyticsRecord).where(AnalyticsRecord.metric_name == 'footfall')
    if store_id:
        query = query.where(AnalyticsRecord.store_id == store_id)
    if camera_id:
        query = query.where(AnalyticsRecord.camera_id == camera_id)
    result = await db.execute(query.limit(limit).offset(offset).order_by(AnalyticsRecord.timestamp.desc()))
    return result.scalars().all()


@router.get('/analytics/heatmap', response_model=List[AnalyticsResponse])
async def heatmap(
    store_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(AnalyticsRecord).where(AnalyticsRecord.metric_name == 'heatmap')
    if store_id:
        query = query.where(AnalyticsRecord.store_id == store_id)
    result = await db.execute(query.limit(limit).offset(offset).order_by(AnalyticsRecord.timestamp.desc()))
    return result.scalars().all()


@router.get('/analytics/queues', response_model=List[AnalyticsResponse])
async def queues(
    store_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(AnalyticsRecord).where(AnalyticsRecord.metric_name == 'queue_length')
    if store_id:
        query = query.where(AnalyticsRecord.store_id == store_id)
    result = await db.execute(query.limit(limit).offset(offset).order_by(AnalyticsRecord.timestamp.desc()))
    return result.scalars().all()


@router.get('/analytics/zones', response_model=List[AnalyticsResponse])
async def zones(
    store_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(AnalyticsRecord).where(AnalyticsRecord.metric_name == 'zone_occupancy')
    if store_id:
        query = query.where(AnalyticsRecord.store_id == store_id)
    result = await db.execute(query.limit(limit).offset(offset).order_by(AnalyticsRecord.timestamp.desc()))
    return result.scalars().all()
