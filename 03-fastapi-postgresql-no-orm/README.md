# Patient Appointment Integration Service

FastAPI + PostgreSQL backend for Health Link appointment ingestion. This version intentionally does not use an ORM; database access is async SQL through `asyncpg`.

## Scope

- Receive appointment data from many hospitals through REST.
- Validate flexible hospital payload formats with Pydantic aliases.
- Save normalized patient and appointment rows in PostgreSQL.
- Prevent duplicates with database unique constraints and optional `Idempotency-Key`.
- Use API-key authentication per hospital.
- Write audit logs for traceability without storing sensitive request bodies in logs.
- Keep high traffic in mind with async I/O, connection pooling, indexes, and idempotent writes.
- Convert upstream timeout/unavailable cases to predictable `504` / `502` errors in the service layer.

## Run

```bash
cd 03-fastapi-postgresql-no-orm
cp .env.example .env
docker compose up --build
```

Health check:

```bash
curl http://localhost:8000/health
```

## Ingest Appointment

```bash
curl -X POST http://localhost:8000/appointments/ingest \
  -H 'Content-Type: application/json' \
  -H 'X-Hospital-Code: BKK-GENERAL' \
  -H 'X-API-Key: change-me-bkk' \
  -H 'Idempotency-Key: bkk-appt-10001' \
  -d '{
    "appointment_id": "A-10001",
    "patient": {
      "hn": "HN-7788",
      "patient_name": "Maya Chen",
      "dob": "1992-04-20",
      "mobile": "+66810001111",
      "national_id_hash": "sha256:example"
    },
    "appointment_time": "2026-06-01T09:00:00+07:00",
    "end_time": "2026-06-01T09:30:00+07:00",
    "department": "cardiology",
    "doctor_name": "Dr. Amina Patel",
    "reason": "Follow-up consultation",
    "source_system": "hospital-his"
  }'
```

## Design Notes

Authentication is done with `X-Hospital-Code` and `X-API-Key`. In production, store only hashed keys or use OAuth2/mTLS, rotate keys, and enforce TLS everywhere.

Duplicate protection is enforced by PostgreSQL:

- `UNIQUE (hospital_id, external_patient_id)` for source patient identity.
- `UNIQUE (hospital_id, external_appointment_id)` for appointment identity.
- `UNIQUE (hospital_id, idempotency_key)` for retry safety.

Audit logs record actor, action, resource, request ID, client IP, user agent, status code, and minimal metadata. The service avoids logging PHI such as full patient payloads.

High traffic support comes from async FastAPI, `asyncpg` pooling, narrow transactions, conflict-safe upserts, and indexes on source IDs, appointment time, status, and audit queries.

Upstream failures should not leak stack traces to clients. `services.fetch_upstream_json()` shows the pattern: timeout becomes `504 Gateway Timeout`, other upstream failures become `502 Bad Gateway`.
