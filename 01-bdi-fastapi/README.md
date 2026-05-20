# BDI Technical Assessment

## 📁 Path: `@Github/mocktest-fastapi/**`

### Challenges Implemented:
1. **Schema & Migration:** `app/db.py` (Constraints: Unique patient/date, Check fee >= 0)
2. **Data Ingestion:** `app/services.py` (Upsert with conflict handling, Error resilience)
3. **Analytic API:** `app/services.py` (Window function: `DENSE_RANK()`)

### To run:
1. `pip install -r requirements.txt`
2. Start PostgreSQL:
   ```bash
   docker compose up -d postgres
   ```
3. Optional: copy `.env.example` to `.env` and update DB settings if you use a different database.
4. Start the API:
   ```bash
   uvicorn app.main:app --reload
   ```

The default database URL is `postgresql://postgres:postgres@localhost:5432/bdi_db`.
