import logging
from datetime import datetime
from decimal import Decimal, InvalidOperation
from asyncpg.exceptions import CheckViolationError, UniqueViolationError, DataError
from typing import List
from .schemas import AppointmentInput
from .db import db

logger = logging.getLogger(__name__)

async def ingest_appointments(raw_data: List[AppointmentInput]):
    results = {"success": 0, "failed": 0, "errors": []}
    
    if db.pool is None:
        raise RuntimeError("Database pool is not initialized")
    
    upsert_query = """
    INSERT INTO appointments (patient_id, app_date, status, fee)
    VALUES ($1, $2, $3, $4)
    ON CONFLICT (patient_id, app_date) 
    DO UPDATE SET 
        status = EXCLUDED.status,
        fee = EXCLUDED.fee;
    """
    async with db.pool.acquire() as conn:
        for index, item in enumerate(raw_data):
            try:
                p_id = item.patient_id
                a_date = item.app_date
                status = item.status
                fee_raw = item.fee

                # Basic validation for mandatory fields
                if not p_id or not a_date:
                    raise DataError("Missing mandatory fields: patient_id or app_date")

                # Handle date parsing
                if isinstance(a_date, str):
                    try:
                        a_date = datetime.strptime(a_date, "%Y-%m-%d").date()
                    except ValueError:
                        raise DataError(f"Invalid date format: {a_date}")

                # Use Decimal for financial accuracy (Challenge 2 requirement)
                try:
                    fee = Decimal(str(fee_raw)) if fee_raw is not None else Decimal('0.00')
                except (InvalidOperation, ValueError):
                    raise DataError(f"Invalid fee value: {fee_raw}")

                await conn.execute(upsert_query, p_id, a_date, status, fee)
                results["success"] += 1
                
            except (CheckViolationError, DataError, UniqueViolationError, Exception) as e:
                error_msg = f"Row {index} failed: {str(e)}"
                logger.warning(error_msg)
                results["failed"] += 1
                results["errors"].append(error_msg)
                
    return results

async def get_patient_analytics():
    
    if db.pool is None:
        raise RuntimeError("Database pool is not initialized")
    
    query = """
    SELECT 
        patient_id, 
        SUM(fee) as total_spent,
        DENSE_RANK() OVER (ORDER BY SUM(fee) DESC) as spending_rank
    FROM appointments
    GROUP BY patient_id
    ORDER BY spending_rank ASC;
    """
    async with db.pool.acquire() as conn:
        rows = await conn.fetch(query)
        return [dict(r) for r in rows]

async def get_appointments_by_patient(patient_id: str):
    if db.pool is None:
        raise RuntimeError("Database pool is not initialized")
    
    query = "SELECT * FROM appointments WHERE patient_id = $1 ORDER BY app_date DESC"
    async with db.pool.acquire() as conn:
        rows = await conn.fetch(query, patient_id)
        return [dict(r) for r in rows]