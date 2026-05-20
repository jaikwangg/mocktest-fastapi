from fastapi import APIRouter, Query, status

from app.schemas import DoctorCreate, DoctorOut, DoctorUpdate, Page


router = APIRouter(prefix="/doctors", tags=["doctors"])


@router.post("", response_model=DoctorOut, status_code=status.HTTP_201_CREATED)
async def create_doctor(payload: DoctorCreate):
    raise NotImplementedError("Implement doctor creation")


@router.get("", response_model=Page)
async def list_doctors(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    specialty: str | None = None,
    is_active: bool | None = None,
):
    raise NotImplementedError("Implement doctor listing")


@router.get("/{doctor_id}", response_model=DoctorOut)
async def get_doctor(doctor_id: int):
    raise NotImplementedError("Implement get doctor")


@router.patch("/{doctor_id}", response_model=DoctorOut)
async def update_doctor(doctor_id: int, payload: DoctorUpdate):
    raise NotImplementedError("Implement doctor update")

