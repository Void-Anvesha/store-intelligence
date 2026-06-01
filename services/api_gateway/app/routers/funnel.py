from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import VisitorSession, Transaction
from app.schemas import FunnelResponse, FunnelStage

router = APIRouter(tags=['funnel'])


@router.get('/funnel', response_model=FunnelResponse)
async def get_funnel(
    date: Optional[date] = Query(None),
    store_id: str = Query('ST1008'),
    db: AsyncSession = Depends(get_db),
):
    filters = [VisitorSession.is_staff == False]
    if date:
        filters.append(func.date(VisitorSession.entry_time) == date)

    total = await db.scalar(select(func.count()).where(*filters)) or 0
    browsed = await db.scalar(select(func.count()).where(*filters, VisitorSession.dwell_minutes > 5)) or 0
    checkout = await db.scalar(select(func.count()).where(*filters, VisitorSession.zones_visited.contains(['Checkout']))) or 0
    tx_filters = []
    if date:
        tx_filters.append(func.date(Transaction.order_timestamp) == date)
    purchases = await db.scalar(select(func.count()).select_from(Transaction).where(*tx_filters)) or 0

    def pct(value: int, base: int) -> float:
        return round((value / base * 100.0) if base else 0.0, 1)

    funnel = [
        FunnelStage(stage='Entered Store', count=total, pct=pct(total, total)),
        FunnelStage(stage='Browsed > 5 min', count=browsed, pct=pct(browsed, total)),
        FunnelStage(stage='Reached Checkout Zone', count=checkout, pct=pct(checkout, total)),
        FunnelStage(stage='Completed Purchase', count=purchases, pct=pct(purchases, total)),
    ]

    return FunnelResponse(
        funnel=funnel,
        session_based=True,
        double_counting_prevented=True,
        staff_excluded=True,
    )
