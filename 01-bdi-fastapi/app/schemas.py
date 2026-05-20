from pydantic import BaseModel
from typing import List, Optional

class AppointmentInput(BaseModel):
    patient_id: Optional[str] = None
    app_date: Optional[str] = None
    status: Optional[str] = None
    fee: Optional[float] = None

class IngestionResponse(BaseModel):
    success: int
    failed: int
    errors: List[str]

class AnalyticsResponse(BaseModel):
    patient_id: str
    total_spent: float
    spending_rank: int
