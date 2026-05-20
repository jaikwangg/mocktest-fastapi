from datetime import date, datetime
from enum import StrEnum

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator


class AppointmentStatus(StrEnum):
    booked = "booked"
    checked_in = "checked_in"
    completed = "completed"
    cancelled = "cancelled"
    no_show = "no_show"


class PatientIn(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    external_patient_id: str = Field(
        min_length=1,
        max_length=100,
        validation_alias=AliasChoices("external_patient_id", "patient_id", "hn", "mrn"),
    )
    full_name: str = Field(
        min_length=1,
        max_length=200,
        validation_alias=AliasChoices("full_name", "name", "patient_name"),
    )
    date_of_birth: date | None = Field(
        default=None,
        validation_alias=AliasChoices("date_of_birth", "dob", "birth_date"),
    )
    phone: str | None = Field(
        default=None,
        max_length=50,
        validation_alias=AliasChoices("phone", "mobile", "telephone"),
    )
    national_id_hash: str | None = Field(default=None, max_length=128)

    @field_validator("external_patient_id", "full_name")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value.strip()


class AppointmentIn(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    external_appointment_id: str = Field(
        min_length=1,
        max_length=120,
        validation_alias=AliasChoices(
            "external_appointment_id", "appointment_id", "booking_id", "visit_id"
        ),
    )
    patient: PatientIn
    starts_at: datetime = Field(
        validation_alias=AliasChoices("starts_at", "start_time", "appointment_time")
    )
    ends_at: datetime | None = Field(
        default=None,
        validation_alias=AliasChoices("ends_at", "end_time"),
    )
    status: AppointmentStatus = AppointmentStatus.booked
    department: str | None = Field(default=None, max_length=120)
    doctor_name: str | None = Field(default=None, max_length=200)
    reason: str | None = Field(default=None, max_length=500)
    source_system: str | None = Field(default=None, max_length=120)

    @field_validator("external_appointment_id")
    @classmethod
    def external_id_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value.strip()

    @field_validator("ends_at")
    @classmethod
    def end_after_start(cls, ends_at: datetime | None, info) -> datetime | None:
        starts_at = info.data.get("starts_at")
        if starts_at and ends_at and ends_at <= starts_at:
            raise ValueError("ends_at must be after starts_at")
        return ends_at


class AppointmentOut(BaseModel):
    id: int
    hospital_code: str
    external_appointment_id: str
    patient_id: int
    external_patient_id: str
    starts_at: datetime
    ends_at: datetime | None
    status: AppointmentStatus
    duplicate: bool
    created_at: datetime
    updated_at: datetime


class ErrorOut(BaseModel):
    error: str
    detail: str
    request_id: str | None = None
