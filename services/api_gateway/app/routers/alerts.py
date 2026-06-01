from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import AlertRecord
from app.schemas import AlertResponse
from app.auth import get_current_user

router = APIRouter(tags=['alerts'])


@router.get('/alerts', response_model=List[AlertResponse])
async def get_alerts(
    store_id: str | None = Query(None),
    camera_id: str | None = Query(None),
    severity: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(AlertRecord)
    if store_id:
        query = query.where(AlertRecord.store_id == store_id)
    if camera_id:
        query = query.where(AlertRecord.camera_id == camera_id)
    if severity:
        query = query.where(AlertRecord.severity == severity)
    result = await db.execute(query.limit(limit).offset(offset).order_by(AlertRecord.timestamp.desc()))
    return result.scalars().all()
