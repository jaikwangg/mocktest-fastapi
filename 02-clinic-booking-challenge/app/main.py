from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.db import db, initialize_schema
from app.errors import register_exception_handlers
from app.routes import appointments, doctors, patients, reports


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.connect()
    await initialize_schema()
    yield
    await db.disconnect()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
register_exception_handlers(app)

app.include_router(patients.router)
app.include_router(doctors.router)
app.include_router(appointments.router)
app.include_router(reports.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}

