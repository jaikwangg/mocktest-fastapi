from fastapi import APIRouter
from typing import List
from .schemas import AppointmentInput, IngestionResponse, AnalyticsResponse
from .services import ingest_appointments, get_patient_analytics ,get_appointments_by_patient

router = APIRouter(prefix="/api/v1")

@router.post("/ingest", response_model=IngestionResponse)
async def post_ingest(data: List[AppointmentInput]):
    return await ingest_appointments(data)

@router.get("/analytics/patient-spending", response_model=List[AnalyticsResponse])
async def get_analytics():
    return await get_patient_analytics()

@router.get("/patients/{patient_id}/appointments")
async def get_appointments(patient_id: str):
    return await get_appointments_by_patient(patient_id)
