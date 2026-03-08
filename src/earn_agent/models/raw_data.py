from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field

from earn_agent.models.enums import DataSourceType


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class RawDataPoint(BaseModel):
    source: DataSourceType
    title: str
    description: str = ""
    url: str = ""
    metrics: dict[str, float] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    collected_at: datetime = Field(default_factory=_utcnow)
    extra: dict[str, Any] = Field(default_factory=dict)
