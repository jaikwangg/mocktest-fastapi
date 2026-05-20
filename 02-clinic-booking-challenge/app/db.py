import logging
from collections.abc import AsyncIterator

import asyncpg

from app.config import settings


logger = logging.getLogger(__name__)


class Database:
    def __init__(self) -> None:
        self.pool: asyncpg.Pool | None = None

    async def connect(self, database_url: str | None = None) -> None:
        self.pool = await asyncpg.create_pool(dsn=database_url or settings.database_url)
        logger.info("Database pool created")

    async def disconnect(self) -> None:
        if self.pool:
            await self.pool.close()
            self.pool = None
            logger.info("Database pool closed")

    async def connection(self) -> AsyncIterator[asyncpg.Connection]:
        if self.pool is None:
            raise RuntimeError("Database pool is not initialized")
        async with self.pool.acquire() as conn:
            yield conn


db = Database()


SCHEMA_SQL = """
DO $$
BEGIN
    CREATE TYPE appointment_status AS ENUM ('scheduled', 'completed', 'cancelled', 'no_show');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$
BEGIN
    CREATE TYPE payment_status AS ENUM ('unpaid', 'paid', 'refunded');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$
BEGIN
    CREATE TYPE payment_method AS ENUM ('cash', 'card', 'bank_transfer');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$
BEGIN
    CREATE TYPE payment_result AS ENUM ('succeeded', 'failed');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS patients (
    id BIGSERIAL PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    date_of_birth DATE NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_patients_email UNIQUE (email),
    CONSTRAINT uq_patients_phone UNIQUE (phone),
    CONSTRAINT chk_patient_name_not_blank CHECK (length(trim(full_name)) > 0)
);

CREATE TABLE IF NOT EXISTS doctors (
    id BIGSERIAL PRIMARY KEY,
    full_name TEXT NOT NULL,
    specialty TEXT NOT NULL,
    license_number TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_doctors_license UNIQUE (license_number),
    CONSTRAINT chk_doctor_name_not_blank CHECK (length(trim(full_name)) > 0)
);

CREATE TABLE IF NOT EXISTS appointments (
    id BIGSERIAL PRIMARY KEY,
    patient_id BIGINT NOT NULL REFERENCES patients(id),
    doctor_id BIGINT NOT NULL REFERENCES doctors(id),
    starts_at TIMESTAMPTZ NOT NULL,
    ends_at TIMESTAMPTZ NOT NULL,
    status appointment_status NOT NULL DEFAULT 'scheduled',
    payment_status payment_status NOT NULL DEFAULT 'unpaid',
    reason TEXT,
    cancelled_reason TEXT,
    fee NUMERIC(12, 2) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_appointment_time_order CHECK (ends_at > starts_at),
    CONSTRAINT chk_appointment_fee_non_negative CHECK (fee >= 0)
);

CREATE TABLE IF NOT EXISTS payments (
    id BIGSERIAL PRIMARY KEY,
    appointment_id BIGINT NOT NULL REFERENCES appointments(id),
    amount NUMERIC(12, 2) NOT NULL,
    method payment_method NOT NULL,
    status payment_result NOT NULL DEFAULT 'succeeded',
    external_reference TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_payment_amount_positive CHECK (amount > 0)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_one_successful_payment_per_appointment
    ON payments (appointment_id)
    WHERE status = 'succeeded';

CREATE INDEX IF NOT EXISTS idx_doctors_specialty_active
    ON doctors (specialty, is_active);

CREATE INDEX IF NOT EXISTS idx_appointments_doctor_time
    ON appointments (doctor_id, starts_at, ends_at);

CREATE INDEX IF NOT EXISTS idx_appointments_patient_time
    ON appointments (patient_id, starts_at DESC);

CREATE INDEX IF NOT EXISTS idx_appointments_status_time
    ON appointments (status, starts_at DESC);

CREATE INDEX IF NOT EXISTS idx_payments_appointment_status
    ON payments (appointment_id, status);
"""


async def initialize_schema() -> None:
    if db.pool is None:
        raise RuntimeError("Database pool is not initialized")

    async with db.pool.acquire() as conn:
        await conn.execute(SCHEMA_SQL)
