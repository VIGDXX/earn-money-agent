from datetime import datetime

from pydantic import BaseModel, Field, computed_field

from earn_agent.models.enums import DataSourceType, TrendDirection


class TrendSignal(BaseModel):
    fingerprint: str
    source: DataSourceType
    topic: str
    title: str
    url: str = ""
    normalized_score: float
    direction: TrendDirection
    raw_metrics: dict[str, float]
    tags: list[str]
    detected_at: datetime


class AggregatedTrend(BaseModel):
    topic: str
    signals: list[TrendSignal]
    combined_score: float
    momentum: TrendDirection
    first_seen: datetime
    tags: list[str]

    @computed_field
    @property
    def source_count(self) -> int:
        return len(self.signals)
