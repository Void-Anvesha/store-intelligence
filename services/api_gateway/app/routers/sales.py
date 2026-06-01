from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import VisitorSession, Transaction
from app.schemas import SalesCorrelationResponse, HourlyDataPoint

router = APIRouter(tags=['sales'])


@router.get('/sales-correlation', response_model=SalesCorrelationResponse)
async def get_sales_correlation(
    date: Optional[date] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    session_query = select(
        func.date_trunc('hour', VisitorSession.entry_time).label('hour_ts'),
        func.count().label('visitors'),
    ).where(VisitorSession.is_staff == False)
    if date:
        session_query = session_query.where(func.date(VisitorSession.entry_time) == date)
    session_query = session_query.group_by('hour_ts').order_by('hour_ts')

    tx_query = select(
        func.date_trunc('hour', Transaction.order_timestamp).label('hour_ts'),
        func.count().label('transactions'),
    )
    if date:
        tx_query = tx_query.where(func.date(Transaction.order_timestamp) == date)
    tx_query = tx_query.group_by('hour_ts').order_by('hour_ts')

    session_rows = (await db.execute(session_query)).all()
    tx_rows = (await db.execute(tx_query)).all()

    session_data = {row.hour_ts.strftime('%H:00'): int(row.visitors) for row in session_rows}
    tx_data = {row.hour_ts.strftime('%H:00'): int(row.transactions) for row in tx_rows}
    hours = sorted(set(session_data) | set(tx_data))

    visitors = [session_data.get(hour, 0) for hour in hours]
    transactions = [tx_data.get(hour, 0) for hour in hours]
    # import pandas lazily to avoid requiring pandas at module import time
    import pandas as pd
    df = pd.DataFrame({'visitors': visitors, 'transactions': transactions}, index=hours)

    correlation = 0.0
    if len(df) > 1:
        corr = df['visitors'].corr(df['transactions'])
        correlation = float(corr) if pd.notna(corr) else 0.0
    peak_sales_hour = max(tx_data, key=tx_data.get) if tx_data else 'N/A'
    peak_footfall_hour = max(session_data, key=session_data.get) if session_data else 'N/A'
    lag_minutes = 0
    if peak_sales_hour != 'N/A' and peak_footfall_hour != 'N/A':
        sales_hour = int(peak_sales_hour.split(':')[0])
        footfall_hour = int(peak_footfall_hour.split(':')[0])
        lag_minutes = abs(sales_hour - footfall_hour) * 60

    hourly_data = [HourlyDataPoint(hour=hour, visitors=visitors[i], transactions=transactions[i]) for i, hour in enumerate(hours)]

    return SalesCorrelationResponse(
        correlation_coefficient=round(correlation, 2),
        peak_sales_hour=peak_sales_hour,
        peak_footfall_hour=peak_footfall_hour,
        lag_minutes=lag_minutes,
        hourly_data=hourly_data,
        insight='Purchases follow peak footfall with an observable hourly correlation.',
    )
