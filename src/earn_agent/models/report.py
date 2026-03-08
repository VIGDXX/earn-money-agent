from datetime import datetime

from pydantic import BaseModel

from earn_agent.models.enums import DataSourceType
from earn_agent.models.opportunity import Opportunity


class CollectorRunStats(BaseModel):
    source: DataSourceType
    success: bool
    items_collected: int
    duration_seconds: float
    error: str | None = None


class AnalysisReport(BaseModel):
    id: str
    run_at: datetime
    collector_stats: list[CollectorRunStats]
    total_trends: int
    total_opportunities: int
    opportunities: list[Opportunity]
    summary: str
