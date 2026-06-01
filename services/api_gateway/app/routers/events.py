from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import EventRecord
from app.schemas import EventResponse
from app.auth import get_current_user

router = APIRouter(tags=['events'])


@router.get('/events', response_model=List[EventResponse])
async def get_events(
    camera_id: str | None = Query(None),
    store_id: str | None = Query(None),
    event_type: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(EventRecord)
    if camera_id:
        query = query.where(EventRecord.camera_id == camera_id)
    if store_id:
        query = query.where(EventRecord.store_id == store_id)
    if event_type:
        query = query.where(EventRecord.event_type == event_type)
    query = query.limit(limit).offset(offset).order_by(EventRecord.timestamp.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.get('/events/{event_id}', response_model=EventResponse)
async def get_event(event_id: str, current_user: str = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(EventRecord).where(EventRecord.event_id == event_id))
    event = result.scalar_one_or_none()
    if event is None:
        raise HTTPException(status_code=404, detail='Event not found')
    return event
