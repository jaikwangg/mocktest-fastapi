from fastapi import APIRouter, Query, status

from app.schemas import Page, PatientCreate, PatientOut, PatientUpdate
from app.services import patients as patient_service


router = APIRouter(prefix="/patients", tags=["patients"])


@router.post("", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
async def create_patient(payload: PatientCreate):
    return await patient_service.create_patient(payload)


@router.get("", response_model=Page)
async def list_patients(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: str | None = None,
):
    return await patient_service.list_patients(
        limit=limit,
        offset=offset,
        search=search,
    )


@router.get("/{patient_id}", response_model=PatientOut)
async def get_patient(patient_id: int):
    return await patient_service.get_patient(patient_id)


@router.patch("/{patient_id}", response_model=PatientOut)
async def update_patient(patient_id: int, payload: PatientUpdate):
    return await patient_service.update_patient(patient_id, payload)
