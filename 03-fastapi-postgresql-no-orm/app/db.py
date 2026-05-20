from collections.abc import AsyncIterator

import asyncpg

from app.config import settings


class Database:
    def __init__(self) -> None:
        self.pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        self.pool = await asyncpg.create_pool(
            dsn=settings.database_url,
            min_size=settings.db_min_size,
            max_size=settings.db_max_size,
            command_timeout=10,
        )

    async def disconnect(self) -> None:
        if self.pool:
            await self.pool.close()
            self.pool = None

    async def connection(self) -> AsyncIterator[asyncpg.Connection]:
        if self.pool is None:
            raise RuntimeError("Database pool is not initialized")
        async with self.pool.acquire() as conn:
            yield conn


db = Database()


SCHEMA_SQL = """
DO $$
BEGIN
    CREATE TYPE appointment_status AS ENUM (
        'booked',
        'checked_in',
        'completed',
        'cancelled',
        'no_show'
    );
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS hospitals (
    id BIGSERIAL PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_hospital_code_not_blank CHECK (length(trim(code)) > 0)
);

CREATE TABLE IF NOT EXISTS patients (
    id BIGSERIAL PRIMARY KEY,
    hospital_id BIGINT NOT NULL REFERENCES hospitals(id),
    external_patient_id TEXT NOT NULL,
    national_id_hash TEXT,
    full_name TEXT NOT NULL,
    date_of_birth DATE,
    phone TEXT,
    raw_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_patient_source UNIQUE (hospital_id, external_patient_id),
    CONSTRAINT chk_patient_external_id_not_blank CHECK (length(trim(external_patient_id)) > 0),
    CONSTRAINT chk_patient_name_not_blank CHECK (length(trim(full_name)) > 0)
);

CREATE TABLE IF NOT EXISTS appointments (
    id BIGSERIAL PRIMARY KEY,
    hospital_id BIGINT NOT NULL REFERENCES hospitals(id),
    patient_id BIGINT NOT NULL REFERENCES patients(id),
    external_appointment_id TEXT NOT NULL,
    department TEXT,
    doctor_name TEXT,
    starts_at TIMESTAMPTZ NOT NULL,
    ends_at TIMESTAMPTZ,
    status appointment_status NOT NULL DEFAULT 'booked',
    reason TEXT,
    source_system TEXT,
    raw_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    idempotency_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_appointment_source UNIQUE (hospital_id, external_appointment_id),
    CONSTRAINT uq_appointment_idempotency UNIQUE (hospital_id, idempotency_key),
    CONSTRAINT chk_appointment_external_id_not_blank CHECK (length(trim(external_appointment_id)) > 0),
    CONSTRAINT chk_appointment_time_order CHECK (ends_at IS NULL OR ends_at > starts_at)
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id BIGSERIAL PRIMARY KEY,
    actor_type TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    hospital_id BIGINT REFERENCES hospitals(id),
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT,
    request_id TEXT NOT NULL,
    client_ip INET,
    user_agent TEXT,
    status_code INTEGER,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_patients_hospital_external
    ON patients (hospital_id, external_patient_id);

CREATE INDEX IF NOT EXISTS idx_appointments_hospital_time
    ON appointments (hospital_id, starts_at DESC);

CREATE INDEX IF NOT EXISTS idx_appointments_status_time
    ON appointments (status, starts_at DESC);

CREATE INDEX IF NOT EXISTS idx_audit_actor_time
    ON audit_logs (actor_type, actor_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_audit_resource_time
    ON audit_logs (resource_type, resource_id, created_at DESC);
"""


async def initialize_schema() -> None:
    if db.pool is None:
        raise RuntimeError("Database pool is not initialized")
    async with db.pool.acquire() as conn:
        await conn.execute(SCHEMA_SQL)
