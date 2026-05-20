import hmac
from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, status

from app.config import settings


@dataclass(frozen=True)
class HospitalPrincipal:
    code: str
    api_key: str


def _configured_keys() -> dict[str, str]:
    pairs: dict[str, str] = {}
    for item in settings.hospital_api_keys.split(","):
        if not item.strip() or ":" not in item:
            continue
        code, key = item.split(":", 1)
        pairs[code.strip()] = key.strip()
    return pairs


async def authenticate_hospital(
    x_hospital_code: str = Header(..., alias="X-Hospital-Code"),
    x_api_key: str = Header(..., alias="X-API-Key"),
) -> HospitalPrincipal:
    expected = _configured_keys().get(x_hospital_code)
    if not expected or not hmac.compare_digest(expected, x_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid hospital credentials",
        )
    return HospitalPrincipal(code=x_hospital_code, api_key=x_api_key)
