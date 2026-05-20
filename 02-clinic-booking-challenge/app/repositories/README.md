# Repositories

Place SQL query functions here if you choose a repository pattern.

Do not build SQL with unsafe string interpolation. Prefer parameterized SQL:

```python
await conn.fetchrow("SELECT * FROM patients WHERE id = $1", patient_id)
```

