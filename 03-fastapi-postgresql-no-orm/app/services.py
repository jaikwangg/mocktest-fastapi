import json
from dataclasses import dataclass
from typing import Any

import asyncpg
import httpx
from fastapi import HTTPException, status

from app.config import settings
from app.schemas import AppointmentIn, AppointmentOut


@dataclass(frozen=True)
class AppointmentIngestResult:
    appointment: AppointmentOut
    hospital_id: int


async def ensure_hospital(conn: asyncpg.Connection, code: str) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        INSERT INTO hospitals (code, display_name)
        VALUES ($1, $1)
        ON CONFLICT (code) DO UPDATE
        SET display_name = EXCLUDED.display_name
        RETURNING id, code
        """,
        code,
    )


async def ingest_appointment(
    conn: asyncpg.Connection,
    hospital_code: str,
    payload: AppointmentIn,
    raw_payload: dict[str, Any],
    idempotency_key: str | None,
) -> AppointmentIngestResult:
    async with conn.transaction():
        hospital = await ensure_hospital(conn, hospital_code)

        patient = await conn.fetchrow(
            """
            INSERT INTO patients (
                hospital_id,
                external_patient_id,
                national_id_hash,
                full_name,
                date_of_birth,
                phone,
                raw_payload
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb)
            ON CONFLICT (hospital_id, external_patient_id) DO UPDATE
            SET national_id_hash = COALESCE(EXCLUDED.national_id_hash, patients.national_id_hash),
                full_name = EXCLUDED.full_name,
                date_of_birth = COALESCE(EXCLUDED.date_of_birth, patients.date_of_birth),
                phone = COALESCE(EXCLUDED.phone, patients.phone),
                raw_payload = EXCLUDED.raw_payload,
                updated_at = NOW()
            RETURNING id, external_patient_id
            """,
            hospital["id"],
            payload.patient.external_patient_id,
            payload.patient.national_id_hash,
            payload.patient.full_name,
            payload.patient.date_of_birth,
            payload.patient.phone,
            json.dumps(payload.patient.model_dump(mode="json")),
        )

        existing_id = await conn.fetchval(
            """
            SELECT id
            FROM appointments
            WHERE hospital_id = $1
              AND (
                    external_appointment_id = $2
                    OR ($3::text IS NOT NULL AND idempotency_key = $3)
                  )
            """,
            hospital["id"],
            payload.external_appointment_id,
            idempotency_key,
        )

        try:
            appointment = await conn.fetchrow(
                """
                INSERT INTO appointments (
                    hospital_id,
                    patient_id,
                    external_appointment_id,
                    department,
                    doctor_name,
                    starts_at,
                    ends_at,
                    status,
                    reason,
                    source_system,
                    raw_payload,
                    idempotency_key
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11::jsonb, $12)
                ON CONFLICT (hospital_id, external_appointment_id) DO UPDATE
                SET patient_id = EXCLUDED.patient_id,
                    department = EXCLUDED.department,
                    doctor_name = EXCLUDED.doctor_name,
                    starts_at = EXCLUDED.starts_at,
                    ends_at = EXCLUDED.ends_at,
                    status = EXCLUDED.status,
                    reason = EXCLUDED.reason,
                    source_system = EXCLUDED.source_system,
                    raw_payload = EXCLUDED.raw_payload,
                    updated_at = NOW()
                RETURNING id, external_appointment_id, starts_at, ends_at, status, created_at, updated_at
                """,
                hospital["id"],
                patient["id"],
                payload.external_appointment_id,
                payload.department,
                payload.doctor_name,
                payload.starts_at,
                payload.ends_at,
                payload.status,
                payload.reason,
                payload.source_system,
                json.dumps(raw_payload),
                idempotency_key,
            )
        except asyncpg.UniqueViolationError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="duplicate idempotency key with different appointment",
            ) from exc

    return AppointmentIngestResult(
        hospital_id=hospital["id"],
        appointment=AppointmentOut(
            id=appointment["id"],
            hospital_code=hospital["code"],
            external_appointment_id=appointment["external_appointment_id"],
            patient_id=patient["id"],
            external_patient_id=patient["external_patient_id"],
            starts_at=appointment["starts_at"],
            ends_at=appointment["ends_at"],
            status=appointment["status"],
            duplicate=existing_id is not None,
            created_at=appointment["created_at"],
            updated_at=appointment["updated_at"],
        ),
    )


async def write_audit_log(
    conn: asyncpg.Connection,
    *,
    actor_type: str,
    actor_id: str,
    hospital_id: int | None,
    action: str,
    resource_type: str,
    resource_id: str | None,
    request_id: str,
    client_ip: str | None,
    user_agent: str | None,
    status_code: int,
    metadata: dict[str, Any] | None = None,
) -> None:
    await conn.execute(
        """
        INSERT INTO audit_logs (
            actor_type,
            actor_id,
            hospital_id,
            action,
            resource_type,
            resource_id,
            request_id,
            client_ip,
            user_agent,
            status_code,
            metadata
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8::inet, $9, $10, $11::jsonb)
        """,
        actor_type,
        actor_id,
        hospital_id,
        action,
        resource_type,
        resource_id,
        request_id,
        client_ip,
        user_agent,
        status_code,
        json.dumps(metadata or {}),
    )


async def fetch_upstream_json(url: str) -> dict[str, Any]:
    timeout = httpx.Timeout(settings.external_timeout_seconds)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()
    except httpx.TimeoutException as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="upstream hospital API timeout",
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="upstream hospital API unavailable",
        ) from exc
