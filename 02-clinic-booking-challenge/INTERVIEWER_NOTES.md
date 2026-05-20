# Interviewer Notes: Expected Solution Architecture

This file is intended for interviewer reference. Do not share it with candidates during a timed exercise unless you want to turn the session into a design review.

## Expected Architecture

Recommended structure:

```text
app/
  main.py
  config.py
  db.py
  errors.py
  schemas.py
  routes/
  services/
  repositories/
tests/
```

The cleanest solutions separate:

- FastAPI routing and dependency extraction.
- Pydantic validation.
- Business logic and transaction orchestration.
- SQL queries and row mapping.
- Domain-specific exception types.

## Database Approach

Either asyncpg or SQLAlchemy async is acceptable. For a 60-120 minute exercise, asyncpg with explicit SQL is often easier to evaluate because it makes indexing, joins, transactions, and lock behavior visible.

Expected schema characteristics:

- `patients` one-to-many `appointments`.
- `doctors` one-to-many `appointments`.
- `appointments` one-to-many `payments`, with only one successful payment allowed by partial unique index.
- Unique constraints on patient email, patient phone, and doctor license number.
- Check constraints for money and time ordering.
- Indexes that support list filters and reports.

## Transactional Endpoint

The payment endpoint should:

1. Open a transaction.
2. Fetch the appointment with `FOR UPDATE`.
3. Verify it exists.
4. Verify status is `completed`.
5. Verify payment status is `unpaid`.
6. Verify amount equals fee.
7. Insert a payment row.
8. Update appointment `payment_status` to `paid`.
9. Commit.

The implementation should handle unique constraint race conditions and return `409` if a duplicate payment occurs.

## Booking Conflict Handling

The strongest solution uses a PostgreSQL exclusion constraint on `doctor_id` plus a `tstzrange(starts_at, ends_at, '[)')` range for scheduled appointments.

An acceptable timed-interview solution:

```sql
SELECT id
FROM appointments
WHERE doctor_id = $1
  AND status = 'scheduled'
  AND starts_at < $3
  AND ends_at > $2
LIMIT 1;
```

This should run inside a transaction. Candidates should be able to explain that application-level checks alone may race under high concurrency unless backed by a database constraint or stricter locking strategy.

## Reporting Query

Expected shape:

```sql
SELECT
    d.id AS doctor_id,
    d.full_name AS doctor_name,
    d.specialty,
    COUNT(a.id) AS appointment_count,
    COUNT(p.id) FILTER (WHERE p.status = 'succeeded') AS paid_appointment_count,
    COALESCE(SUM(p.amount) FILTER (WHERE p.status = 'succeeded'), 0) AS total_revenue,
    DENSE_RANK() OVER (
        ORDER BY COALESCE(SUM(p.amount) FILTER (WHERE p.status = 'succeeded'), 0) DESC
    ) AS revenue_rank
FROM doctors d
LEFT JOIN appointments a
    ON a.doctor_id = d.id
   AND a.starts_at >= $1
   AND a.starts_at < $2
LEFT JOIN payments p
    ON p.appointment_id = a.id
   AND p.status = 'succeeded'
GROUP BY d.id, d.full_name, d.specialty
ORDER BY total_revenue DESC, d.id ASC
LIMIT $3 OFFSET $4;
```

## High-Signal Tests

Good tests cover:

- Patient create and duplicate email.
- Doctor create and duplicate license.
- Appointment create happy path.
- Appointment overlap conflict.
- List appointments with filters.
- Payment rejects scheduled appointment.
- Payment succeeds for completed appointment.
- Duplicate payment rejected.
- Revenue report ranks doctors correctly.

## Interview Follow-Up Questions

- How would your booking conflict logic behave under concurrent requests?
- Which indexes would you add first if appointment listing became slow?
- How would you handle patient deletion in a regulated medical domain?
- What should happen if a payment provider callback arrives twice?
- How would you migrate this schema safely in production?
- How would you test transaction behavior without flaky tests?

## Scoring Guide

Use this guide as a loose rubric:

- 30% API correctness and validation.
- 25% relational schema and SQL quality.
- 20% transaction and business logic correctness.
- 15% tests.
- 10% code organization and operational polish.

Extra credit for candidates who clearly identify concurrency risks even if they do not fully implement a production-grade solution in the timebox.

