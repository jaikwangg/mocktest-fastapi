from contextlib import asynccontextmanager
from typing import Any
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.middleware.base import BaseHTTPMiddleware

from app.auth import HospitalPrincipal, authenticate_hospital
from app.config import settings
from app.db import db, initialize_schema
from app.schemas import AppointmentIn, AppointmentOut
from app.services import ingest_appointment, write_audit_log


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.connect()
    await initialize_schema()
    yield
    await db.disconnect()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(RequestIdMiddleware)


@app.exception_handler(ValidationError)
async def validation_error_handler(request: Request, exc: ValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "validation_error",
            "detail": exc.errors(),
            "request_id": getattr(request.state, "request_id", None),
        },
    )


@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "validation_error",
            "detail": exc.errors(),
            "request_id": getattr(request.state, "request_id", None),
        },
    )


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "http_error",
            "detail": exc.detail,
            "request_id": getattr(request.state, "request_id", None),
        },
        headers=exc.headers,
    )


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/appointments/ingest",
    response_model=AppointmentOut,
    status_code=status.HTTP_201_CREATED,
)
async def receive_appointment(
    request: Request,
    response: Response,
    appointment: AppointmentIn,
    principal: HospitalPrincipal = Depends(authenticate_hospital),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> AppointmentOut:
    raw_payload: dict[str, Any] = await request.json()
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("User-Agent")
    request_id = request.state.request_id

    async for conn in db.connection():
        ingest_result = await ingest_appointment(
            conn,
            principal.code,
            appointment,
            raw_payload,
            idempotency_key,
        )
        result = ingest_result.appointment
        response.status_code = (
            status.HTTP_200_OK if result.duplicate else status.HTTP_201_CREATED
        )
        await write_audit_log(
            conn,
            actor_type="hospital_api_key",
            actor_id=principal.code,
            hospital_id=ingest_result.hospital_id,
            action="appointment.ingest",
            resource_type="appointment",
            resource_id=str(result.id),
            request_id=request_id,
            client_ip=client_ip,
            user_agent=user_agent,
            status_code=response.status_code,
            metadata={
                "external_appointment_id": result.external_appointment_id,
                "duplicate": result.duplicate,
            },
        )
        return result

    raise RuntimeError("database connection was not yielded")
