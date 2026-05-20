# Clinic Booking and Billing API Challenge

## Overview

You are building a backend service for a small outpatient clinic network. Front desk staff need to manage patients, doctors, appointments, and payments. Operations managers need basic revenue and utilization reports.

This is a medium-level backend coding challenge designed for a 60-120 minute interview. The goal is not to build a perfect production system, but to show clear API design, relational modeling, async database work, validation, error handling, transactions, and practical SQL thinking.

## Problem Statement

Build a REST API that allows clinic staff to:

- Create and manage patients.
- Create and manage doctors.
- Book, update, list, search, and cancel appointments.
- Collect payments for completed appointments.
- View reporting data for doctor revenue and appointment volume.

The system must prevent invalid bookings, avoid double-booking doctors, keep payment updates transactional, and expose predictable errors for clients.

## Functional Requirements

### Patients

- Create a patient with name, email, phone, and date of birth.
- Get a patient by ID.
- List patients with pagination and search by name/email/phone.
- Update patient contact details.
- Soft-delete or deactivate a patient.

### Doctors

- Create a doctor with name, specialty, license number, and active status.
- Get a doctor by ID.
- List doctors with pagination and optional filters by specialty and active status.
- Update doctor details.

### Appointments

- Book an appointment for a patient with a doctor.
- Appointment statuses:
  - `scheduled`
  - `completed`
  - `cancelled`
  - `no_show`
- List appointments with pagination and filters:
  - patient ID
  - doctor ID
  - status
  - date range
  - search by patient name or doctor name
- Get appointment details, including patient and doctor summary data.
- Update appointment status.
- Cancel an appointment with a cancellation reason.

### Payments

- Record a payment for a completed appointment.
- Payment methods:
  - `cash`
  - `card`
  - `bank_transfer`
- Prevent duplicate successful payments for the same appointment.
- Payment recording must run inside a database transaction:
  - lock or verify appointment state
  - insert payment row
  - update appointment payment status
  - commit or rollback atomically

### Reporting

Create one reporting endpoint:

- `GET /reports/doctor-revenue`
- Returns revenue per doctor for a date range.
- Include appointment count, paid appointment count, total revenue, and rank by revenue.
- Use SQL aggregation and either a window function such as `DENSE_RANK()` or a clear grouped aggregation query.

## Technical Requirements

- Python 3.12+
- FastAPI
- PostgreSQL
- asyncpg or SQLAlchemy async
- Pydantic
- Docker + docker-compose
- pytest + pytest-asyncio
- Async database operations only.
- Environment-based configuration.
- No global hardcoded secrets.
- Consistent JSON error responses.
- Clear separation between routes, schemas, services, and database code.

## API Specification

Base URL:

```text
http://localhost:8000
```

### Health

```http
GET /health
```

Response:

```json
{
  "status": "ok"
}
```

### Create Patient

```http
POST /patients
```

Request:

```json
{
  "full_name": "Maya Chen",
  "email": "maya.chen@example.com",
  "phone": "+15551234567",
  "date_of_birth": "1992-04-20"
}
```

Response `201`:

```json
{
  "id": 1,
  "full_name": "Maya Chen",
  "email": "maya.chen@example.com",
  "phone": "+15551234567",
  "date_of_birth": "1992-04-20",
  "is_active": true,
  "created_at": "2026-05-19T10:00:00Z"
}
```

### List Patients

```http
GET /patients?limit=20&offset=0&search=maya
```

Response `200`:

```json
{
  "items": [
    {
      "id": 1,
      "full_name": "Maya Chen",
      "email": "maya.chen@example.com",
      "phone": "+15551234567",
      "date_of_birth": "1992-04-20",
      "is_active": true,
      "created_at": "2026-05-19T10:00:00Z"
    }
  ],
  "limit": 20,
  "offset": 0,
  "total": 1
}
```

### Create Doctor

```http
POST /doctors
```

Request:

```json
{
  "full_name": "Dr. Amina Patel",
  "specialty": "cardiology",
  "license_number": "MD-TH-10293"
}
```

Response `201`:

```json
{
  "id": 10,
  "full_name": "Dr. Amina Patel",
  "specialty": "cardiology",
  "license_number": "MD-TH-10293",
  "is_active": true,
  "created_at": "2026-05-19T10:01:00Z"
}
```

### Book Appointment

```http
POST /appointments
```

Request:

```json
{
  "patient_id": 1,
  "doctor_id": 10,
  "starts_at": "2026-06-01T09:00:00Z",
  "ends_at": "2026-06-01T09:30:00Z",
  "reason": "Follow-up consultation",
  "fee": "1200.00"
}
```

Response `201`:

```json
{
  "id": 100,
  "patient_id": 1,
  "doctor_id": 10,
  "starts_at": "2026-06-01T09:00:00Z",
  "ends_at": "2026-06-01T09:30:00Z",
  "status": "scheduled",
  "payment_status": "unpaid",
  "reason": "Follow-up consultation",
  "fee": "1200.00",
  "created_at": "2026-05-19T10:02:00Z"
}
```

### List Appointments

```http
GET /appointments?doctor_id=10&status=scheduled&from_date=2026-06-01&to_date=2026-06-30&limit=20&offset=0
```

Response `200`:

```json
{
  "items": [
    {
      "id": 100,
      "patient": {
        "id": 1,
        "full_name": "Maya Chen"
      },
      "doctor": {
        "id": 10,
        "full_name": "Dr. Amina Patel",
        "specialty": "cardiology"
      },
      "starts_at": "2026-06-01T09:00:00Z",
      "ends_at": "2026-06-01T09:30:00Z",
      "status": "scheduled",
      "payment_status": "unpaid",
      "fee": "1200.00"
    }
  ],
  "limit": 20,
  "offset": 0,
  "total": 1
}
```

### Update Appointment Status

```http
PATCH /appointments/100/status
```

Request:

```json
{
  "status": "completed"
}
```

Response `200`:

```json
{
  "id": 100,
  "status": "completed",
  "payment_status": "unpaid"
}
```

### Cancel Appointment

```http
POST /appointments/100/cancel
```

Request:

```json
{
  "reason": "Patient requested reschedule"
}
```

Response `200`:

```json
{
  "id": 100,
  "status": "cancelled",
  "cancelled_reason": "Patient requested reschedule"
}
```

### Record Payment

```http
POST /appointments/100/payments
```

Request:

```json
{
  "amount": "1200.00",
  "method": "card",
  "external_reference": "ch_123456"
}
```

Response `201`:

```json
{
  "id": 500,
  "appointment_id": 100,
  "amount": "1200.00",
  "method": "card",
  "status": "succeeded",
  "external_reference": "ch_123456",
  "created_at": "2026-06-01T09:40:00Z"
}
```

### Doctor Revenue Report

```http
GET /reports/doctor-revenue?from_date=2026-06-01&to_date=2026-06-30&limit=10&offset=0
```

Response `200`:

```json
{
  "items": [
    {
      "doctor_id": 10,
      "doctor_name": "Dr. Amina Patel",
      "specialty": "cardiology",
      "appointment_count": 12,
      "paid_appointment_count": 10,
      "total_revenue": "16800.00",
      "revenue_rank": 1
    }
  ],
  "limit": 10,
  "offset": 0
}
```

## Database Schema

The implementation may use migrations or an app startup schema initializer for the exercise.

```sql
CREATE TYPE appointment_status AS ENUM ('scheduled', 'completed', 'cancelled', 'no_show');
CREATE TYPE payment_status AS ENUM ('unpaid', 'paid', 'refunded');
CREATE TYPE payment_method AS ENUM ('cash', 'card', 'bank_transfer');
CREATE TYPE payment_result AS ENUM ('succeeded', 'failed');

CREATE TABLE patients (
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

CREATE TABLE doctors (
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

CREATE TABLE appointments (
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

CREATE TABLE payments (
    id BIGSERIAL PRIMARY KEY,
    appointment_id BIGINT NOT NULL REFERENCES appointments(id),
    amount NUMERIC(12, 2) NOT NULL,
    method payment_method NOT NULL,
    status payment_result NOT NULL DEFAULT 'succeeded',
    external_reference TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_payment_amount_positive CHECK (amount > 0)
);

CREATE UNIQUE INDEX uq_one_successful_payment_per_appointment
    ON payments (appointment_id)
    WHERE status = 'succeeded';

CREATE INDEX idx_patients_search
    ON patients USING gin (to_tsvector('simple', full_name || ' ' || email || ' ' || phone));

CREATE INDEX idx_doctors_specialty_active
    ON doctors (specialty, is_active);

CREATE INDEX idx_appointments_doctor_time
    ON appointments (doctor_id, starts_at, ends_at);

CREATE INDEX idx_appointments_patient_time
    ON appointments (patient_id, starts_at DESC);

CREATE INDEX idx_appointments_status_time
    ON appointments (status, starts_at DESC);

CREATE INDEX idx_payments_appointment_status
    ON payments (appointment_id, status);
```

Optional stronger double-booking constraint:

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE appointments
ADD CONSTRAINT no_overlapping_scheduled_doctor_appointments
EXCLUDE USING gist (
    doctor_id WITH =,
    tstzrange(starts_at, ends_at, '[)') WITH &&
)
WHERE (status = 'scheduled');
```

If you do not use the exclusion constraint, enforce overlap checks inside a transaction when booking appointments.

## Validation Rules

- `full_name` must not be blank.
- `email` must be valid and unique.
- `phone` must not be blank and must be unique.
- Doctor `license_number` must be unique.
- Appointment `ends_at` must be after `starts_at`.
- Appointment must not be in the past.
- Appointment `fee` must be greater than or equal to zero.
- Cannot book with inactive patient or inactive doctor.
- Cannot double-book the same doctor for overlapping scheduled appointments.
- Cannot pay for appointments that are not `completed`.
- Payment amount must equal appointment fee unless you explicitly support partial payments as a bonus.
- Cannot cancel completed appointments after successful payment.

## Error Handling Expectations

Return consistent error payloads:

```json
{
  "error": {
    "code": "APPOINTMENT_CONFLICT",
    "message": "Doctor already has an appointment in this time range",
    "details": {
      "doctor_id": 10,
      "starts_at": "2026-06-01T09:00:00Z"
    }
  }
}
```

Recommended status codes:

- `400` for invalid business transitions.
- `404` for missing resources.
- `409` for unique constraint or booking conflicts.
- `422` for Pydantic validation errors.

## Edge Cases

- Creating patient with duplicate email or phone.
- Creating doctor with duplicate license number.
- Booking appointment with non-existent patient or doctor.
- Booking appointment with inactive patient or doctor.
- Booking appointment where `ends_at <= starts_at`.
- Booking appointment in the past.
- Booking appointment that overlaps an existing scheduled appointment for the same doctor.
- Updating a cancelled appointment to completed.
- Paying for a scheduled, cancelled, or no-show appointment.
- Paying twice for the same appointment.
- Payment amount differs from appointment fee.
- Listing with `limit` above maximum allowed value.
- Filtering with invalid date range where `from_date > to_date`.
- Report date range with no results.

## SQL Optimization Considerations

Candidates should be ready to discuss:

- Why appointment listing needs indexes on `doctor_id`, `patient_id`, `status`, and `starts_at`.
- How search is implemented:
  - simple `ILIKE` for interview speed
  - or PostgreSQL full-text search with a GIN index for stronger production behavior
- How to avoid N+1 queries when returning appointment details with patient and doctor summaries.
- How the revenue report groups and ranks records efficiently.
- How a partial unique index prevents duplicate successful payments.
- How transaction isolation and row locks affect booking and payment endpoints.

## Evaluation Criteria

Strong submissions usually show:

- Clean layered architecture with clear route/service/database boundaries.
- Correct async database usage.
- Thoughtful relational schema and constraints.
- Good Pydantic request and response models.
- Consistent error handling.
- Correct transaction handling for payment and booking conflict logic.
- Pagination and filtering without ad hoc unsafe SQL.
- A reporting query using aggregation/window functions.
- Focused tests for high-risk behavior.
- Code that is understandable under interview time pressure.

Weak submissions often:

- Store everything in one table.
- Use synchronous database calls inside async endpoints.
- Trust only application validation and ignore database constraints.
- Build SQL using unsafe string interpolation.
- Forget pagination metadata.
- Do not handle double-booking or duplicate payments.
- Return raw database exceptions to clients.

## Bonus Challenges

- Add partial payments and outstanding balance.
- Add appointment rescheduling with conflict checks.
- Add optimistic concurrency with `updated_at` or version numbers.
- Add database migrations using Alembic.
- Add structured logging and request IDs.
- Add OpenAPI examples for every endpoint.
- Add cursor-based pagination for appointment feeds.
- Add idempotency keys for payment creation.
- Add testcontainers-based integration tests.

## Getting Started

Start PostgreSQL:

```bash
docker compose up -d postgres
```

Create a virtual environment and install dependencies:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create local environment variables:

```bash
cp .env.example .env
```

Run the API:

```bash
uvicorn app.main:app --reload
```

Run tests:

```bash
pytest
```

Open docs:

```text
http://localhost:8000/docs
```

