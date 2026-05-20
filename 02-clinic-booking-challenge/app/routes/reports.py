from datetime import date

from fastapi import APIRouter, Query

from app.schemas import Page


router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/doctor-revenue", response_model=Page)
async def doctor_revenue_report(
    from_date: date,
    to_date: date,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    raise NotImplementedError("Implement report using SQL aggregation/window function")

