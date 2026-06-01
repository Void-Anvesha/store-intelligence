from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, distinct
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.cache import get_redis
from app.models import VisitorSession, Transaction, CameraStatus, VisitorEvent
from app.schemas import MetricsResponse, HeatmapResponse, HeatmapCell

router = APIRouter(tags=['metrics'])


@router.get('/metrics', response_model=MetricsResponse)
async def get_metrics(
    date: Optional[date] = Query(None),
    store_id: str = Query('ST1008'),
    db: AsyncSession = Depends(get_db),
    redis=None,
):
    if redis is None:
        redis = await get_redis()

    filters = [VisitorSession.is_staff == False]
    if date:
        filters.append(func.date(VisitorSession.entry_time) == date)

    total_visitors = await db.scalar(select(func.count()).where(*filters)) or 0
    unique_visitors = await db.scalar(select(func.count(distinct(VisitorSession.global_track_id))).where(*filters)) or 0
    reentry_count = await db.scalar(select(func.count()).where(*filters, VisitorSession.is_reentry == True)) or 0
    avg_dwell = await db.scalar(select(func.avg(VisitorSession.dwell_minutes)).where(*filters, VisitorSession.exit_time.isnot(None))) or 0.0
    staff_filters = [VisitorSession.is_staff == True]
    if date:
        staff_filters.append(func.date(VisitorSession.entry_time) == date)
    staff_excluded = await db.scalar(select(func.count()).select_from(VisitorSession).where(*staff_filters)) or 0
    peak_hour_row = await db.execute(
        select(func.date_trunc('hour', VisitorSession.entry_time).label('hour_ts'), func.count().label('count'))
        .where(*filters)
        .group_by('hour_ts')
        .order_by(func.count().desc())
        .limit(1)
    )
    peak_hour_row = peak_hour_row.first()
    peak_hour = None
    if peak_hour_row:
        hour_ts = peak_hour_row[0]
        peak_hour = f"{hour_ts.strftime('%H')}:00-{hour_ts.strftime('%H')}:59"

    tx_filters = []
    if date:
        tx_filters.append(func.date(Transaction.order_timestamp) == date)
    transactions_count = await db.scalar(select(func.count()).select_from(Transaction).where(*tx_filters)) or 0
    revenue_gmv = await db.scalar(select(func.coalesce(func.sum(Transaction.gmv), 0.0)).where(*tx_filters)) or 0.0
    revenue_nmv = await db.scalar(select(func.coalesce(func.sum(Transaction.nmv), 0.0)).where(*tx_filters)) or 0.0
    live_occupancy = await redis.get('live:occupancy') or 0
    cameras_active = await db.scalar(select(func.count()).select_from(CameraStatus).where(CameraStatus.is_active == True)) or 0

    conversion_rate = float(transactions_count) / unique_visitors if unique_visitors > 0 else 0.0
    response = MetricsResponse(
        store_id=store_id,
        date=date.isoformat() if date else datetime.utcnow().date().isoformat(),
        total_visitors=total_visitors,
        unique_visitors=unique_visitors,
        live_occupancy=int(live_occupancy),
        reentry_count=reentry_count,
        staff_excluded=int(staff_excluded),
        avg_dwell_time_minutes=float(avg_dwell or 0.0),
        peak_hour=peak_hour or 'N/A',
        transactions_count=transactions_count,
        conversion_rate=round(conversion_rate, 3),
        revenue_gmv=float(revenue_gmv),
        revenue_nmv=float(revenue_nmv),
        cameras_active=int(cameras_active),
        last_updated=datetime.utcnow(),
    )
    return response


@router.get('/heatmap', response_model=HeatmapResponse)
async def get_heatmap(
    date: Optional[date] = Query(None),
    store_id: str = Query('ST1008'),
    grid_size: int = Query(10, ge=5, le=20),
    db: AsyncSession = Depends(get_db),
):
    query = select(VisitorEvent).where(VisitorEvent.bounding_box.isnot(None))
    if date:
        query = query.where(func.date(VisitorEvent.timestamp) == date)
    if store_id:
        query = query.where(VisitorEvent.camera_id.ilike(f'%{store_id}%'))

    result = await db.execute(query)
    events = result.scalars().all()
    cells = {}
    for event in events:
        bbox = event.bounding_box or {}
        if not bbox or 'x1' not in bbox or 'y1' not in bbox:
            continue
        x = float(bbox.get('x1', 0))
        y = float(bbox.get('y1', 0))
        cell_x = min(grid_size - 1, int(x / 100.0))
        cell_y = min(grid_size - 1, int(y / 100.0))
        key = (event.camera_id, cell_x, cell_y)
        cells[key] = cells.get(key, 0) + 1

    heatmap = [HeatmapCell(camera_id=camera, cell_x=cell_x, cell_y=cell_y, density=count) for (camera, cell_x, cell_y), count in cells.items()]
    return HeatmapResponse(heatmap=heatmap, grid_size=grid_size)
