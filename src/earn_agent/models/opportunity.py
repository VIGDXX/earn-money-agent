import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from earn_agent.models.enums import OpportunityCategory, Urgency
from earn_agent.models.trend import AggregatedTrend


class ActionStep(BaseModel):
    step_number: int
    action: str
    details: str
    estimated_time: str


class ActionPlan(BaseModel):
    steps: list[ActionStep]
    tools_needed: list[str]
    initial_investment: str
    time_to_first_revenue: str
    prerequisites: list[str]


class Opportunity(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    trend: AggregatedTrend
    category: OpportunityCategory
    urgency: Urgency
    score: float
    title: str
    summary: str
    estimated_monthly_revenue: str
    risks: list[str]
    action_plan: ActionPlan
    analyzed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
