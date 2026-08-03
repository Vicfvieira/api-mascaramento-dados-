from datetime import UTC, datetime

from pydantic import BaseModel, Field


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


class HealthResponse(BaseModel):
    status: str = "UP"
    timestamp: str = Field(default_factory=_utc_now_iso)
