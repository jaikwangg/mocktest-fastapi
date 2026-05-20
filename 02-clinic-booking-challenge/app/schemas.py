from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class AppointmentStatus(StrEnum):
    scheduled = "scheduled"
    completed = "completed"
    cancelled = "cancelled"
    no_show = "no_show"


class PaymentStatus(StrEnum):
    unpaid = "unpaid"
    paid = "paid"
    refunded = "refunded"


class PaymentMethod(StrEnum):
    cash = "cash"
    card = "card"
    bank_transfer = "bank_transfer"


class Pagination(BaseModel):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class PatientCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    phone: str = Field(min_length=3, max_length=50)
    date_of_birth: date

    @field_validator("full_name", "phone")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value.strip()


class PatientUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=3, max_length=50)
    is_active: bool | None = None


class PatientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    phone: str
    date_of_birth: date
    is_active: bool
    created_at: datetime


class DoctorCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    specialty: str = Field(min_length=1, max_length=100)
    license_number: str = Field(min_length=1, max_length=100)


class DoctorUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    specialty: str | None = Field(default=None, min_length=1, max_length=100)
    is_active: bool | None = None


class DoctorOut(BaseModel):
    id: int
    full_name: str
    specialty: str
    license_number: str
    is_active: bool
    created_at: datetime


class AppointmentCreate(BaseModel):
    patient_id: int
    doctor_id: int
    starts_at: datetime
    ends_at: datetime
    reason: str | None = None
    fee: Decimal = Field(ge=0, max_digits=12, decimal_places=2)

    @field_validator("ends_at")
    @classmethod
    def end_must_follow_start(cls, ends_at: datetime, info) -> datetime:
        starts_at = info.data.get("starts_at")
        if starts_at and ends_at <= starts_at:
            raise ValueError("ends_at must be after starts_at")
        return ends_at


class AppointmentStatusUpdate(BaseModel):
    status: AppointmentStatus


class AppointmentCancel(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


class AppointmentOut(BaseModel):
    id: int
    patient_id: int
    doctor_id: int
    starts_at: datetime
    ends_at: datetime
    status: AppointmentStatus
    payment_status: PaymentStatus
    reason: str | None
    fee: Decimal
    created_at: datetime


class PaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    method: PaymentMethod
    external_reference: str | None = Field(default=None, max_length=200)


class PaymentOut(BaseModel):
    id: int
    appointment_id: int
    amount: Decimal
    method: PaymentMethod
    status: str
    external_reference: str | None
    created_at: datetime


class Page(BaseModel):
    items: list
    limit: int
    offset: int
    total: int | None = None

