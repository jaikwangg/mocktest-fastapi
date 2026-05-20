from datetime import date

from fastapi import APIRouter, Query, status

from app.schemas import (
    AppointmentCancel,
    AppointmentCreate,
    AppointmentOut,
    AppointmentStatus,
    AppointmentStatusUpdate,
    Page,
    PaymentCreate,
    PaymentOut,
)


router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.post("", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
async def create_appointment(payload: AppointmentCreate):
    raise NotImplementedError("Implement appointment booking with conflict checks")


@router.get("", response_model=Page)
async def list_appointments(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    patient_id: int | None = None,
    doctor_id: int | None = None,
    status_filter: AppointmentStatus | None = Query(default=None, alias="status"),
    from_date: date | None = None,
    to_date: date | None = None,
    search: str | None = None,
):
    raise NotImplementedError("Implement appointment listing with filters")


@router.get("/{appointment_id}", response_model=AppointmentOut)
async def get_appointment(appointment_id: int):
    raise NotImplementedError("Implement get appointment")


@router.patch("/{appointment_id}/status")
async def update_appointment_status(appointment_id: int, payload: AppointmentStatusUpdate):
    raise NotImplementedError("Implement status transition rules")


@router.post("/{appointment_id}/cancel")
async def cancel_appointment(appointment_id: int, payload: AppointmentCancel):
    raise NotImplementedError("Implement cancellation rules")


@router.post("/{appointment_id}/payments", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
async def record_payment(appointment_id: int, payload: PaymentCreate):
    raise NotImplementedError("Implement transactional payment recording")

