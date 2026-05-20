import asyncpg

from app.db import db
from app.errors import ConflictError, NotFoundError
from app.schemas import Page, PatientCreate, PatientOut, PatientUpdate


def _patient_from_record(record: asyncpg.Record) -> PatientOut:
    return PatientOut(**dict(record))


async def create_patient(payload: PatientCreate) -> PatientOut:
    async for conn in db.connection():
        try:
            record = await conn.fetchrow(
                """
                INSERT INTO patients (full_name, email, phone, date_of_birth)
                VALUES ($1, $2, $3, $4)
                RETURNING id, full_name, email, phone, date_of_birth, is_active, created_at
                """,
                payload.full_name,
                str(payload.email),
                payload.phone,
                payload.date_of_birth,
            )
        except asyncpg.UniqueViolationError as exc:
            if exc.constraint_name == "uq_patients_email":
                raise ConflictError("Patient email already exists") from exc
            if exc.constraint_name == "uq_patients_phone":
                raise ConflictError("Patient phone already exists") from exc
            raise ConflictError("Patient already exists") from exc

        return _patient_from_record(record)

    raise RuntimeError("database connection was not yielded")


async def list_patients(
    *,
    limit: int,
    offset: int,
    search: str | None,
) -> Page:
    async for conn in db.connection():
        if search:
            pattern = f"%{search.strip()}%"
            rows = await conn.fetch(
                """
                SELECT id, full_name, email, phone, date_of_birth, is_active, created_at
                FROM patients
                WHERE full_name ILIKE $1
                   OR email ILIKE $1
                   OR phone ILIKE $1
                ORDER BY created_at DESC, id DESC
                LIMIT $2 OFFSET $3
                """,
                pattern,
                limit,
                offset,
            )
            total = await conn.fetchval(
                """
                SELECT COUNT(*)
                FROM patients
                WHERE full_name ILIKE $1
                   OR email ILIKE $1
                   OR phone ILIKE $1
                """,
                pattern,
            )
        else:
            rows = await conn.fetch(
                """
                SELECT id, full_name, email, phone, date_of_birth, is_active, created_at
                FROM patients
                ORDER BY created_at DESC, id DESC
                LIMIT $1 OFFSET $2
                """,
                limit,
                offset,
            )
            total = await conn.fetchval("SELECT COUNT(*) FROM patients")

        return Page(
            items=[_patient_from_record(row).model_dump(mode="json") for row in rows],
            limit=limit,
            offset=offset,
            total=total,
        )

    raise RuntimeError("database connection was not yielded")


async def get_patient(patient_id: int) -> PatientOut:
    async for conn in db.connection():
        record = await conn.fetchrow(
            """
            SELECT id, full_name, email, phone, date_of_birth, is_active, created_at
            FROM patients
            WHERE id = $1
            """,
            patient_id,
        )
        if record is None:
            raise NotFoundError("Patient not found", {"patient_id": patient_id})
        return _patient_from_record(record)

    raise RuntimeError("database connection was not yielded")


async def update_patient(patient_id: int, payload: PatientUpdate) -> PatientOut:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return await get_patient(patient_id)

    allowed_columns = {
        "full_name": "full_name",
        "email": "email",
        "phone": "phone",
        "is_active": "is_active",
    }
    assignments: list[str] = []
    values: list[object] = []

    for field_name, value in updates.items():
        column = allowed_columns[field_name]
        if field_name == "email" and value is not None:
            value = str(value)
        values.append(value)
        assignments.append(f"{column} = ${len(values)}")

    values.append(patient_id)
    patient_id_position = len(values)
    set_clause = ", ".join(assignments)

    async for conn in db.connection():
        try:
            record = await conn.fetchrow(
                f"""
                UPDATE patients
                SET {set_clause},
                    updated_at = NOW()
                WHERE id = ${patient_id_position}
                RETURNING id, full_name, email, phone, date_of_birth, is_active, created_at
                """,
                *values,
            )
        except asyncpg.UniqueViolationError as exc:
            if exc.constraint_name == "uq_patients_email":
                raise ConflictError("Patient email already exists") from exc
            if exc.constraint_name == "uq_patients_phone":
                raise ConflictError("Patient phone already exists") from exc
            raise ConflictError("Patient already exists") from exc

        if record is None:
            raise NotFoundError("Patient not found", {"patient_id": patient_id})
        return _patient_from_record(record)

    raise RuntimeError("database connection was not yielded")
