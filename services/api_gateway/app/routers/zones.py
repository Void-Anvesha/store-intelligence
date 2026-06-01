from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import ZoneDwell
from app.schemas import ZoneResponse

router = APIRouter(tags=['zones'])


@router.get('/zones', response_model=list[ZoneResponse])
async def get_zones(
    date: Optional[date] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(
            ZoneDwell.zone,
            func.avg(ZoneDwell.dwell_seconds).label('avg_dwell_sec'),
            func.count().label('traffic_count'),
            ZoneDwell.camera_id,
        )
        .group_by(ZoneDwell.zone, ZoneDwell.camera_id)
        .order_by(ZoneDwell.zone)
    )
    if date:
        query = query.where(func.date(ZoneDwell.enter_time) == date)

    result = await db.execute(query)
    rows = result.all()
    return [ZoneResponse(zone=row.zone, avg_dwell_sec=float(row.avg_dwell_sec or 0.0), traffic_count=int(row.traffic_count), camera=row.camera_id) for row in rows]
