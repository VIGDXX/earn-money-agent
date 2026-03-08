from __future__ import annotations

import json
import re

from earn_agent.analysis.llm_client import LLMClient
from earn_agent.analysis.prompts import OPPORTUNITY_SCORER_SYSTEM, OPPORTUNITY_SCORER_USER
from earn_agent.models.enums import OpportunityCategory, Urgency
from earn_agent.models.opportunity import ActionPlan, ActionStep, Opportunity
from earn_agent.models.trend import AggregatedTrend
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)


def _extract_json(text: str) -> str:
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if match:
        return match.group(1).strip()
    text = text.strip()
    if text.startswith("[") or text.startswith("{"):
        return text
    return "[]"


def _safe_category(val: str) -> OpportunityCategory:
    try:
        return OpportunityCategory(val)
    except ValueError:
        return OpportunityCategory.OTHER


def _safe_urgency(val: str) -> Urgency:
    try:
        return Urgency(val)
    except ValueError:
        return Urgency.THIS_MONTH


def _find_trend_by_topic(
    trends: list[AggregatedTrend], topic: str
) -> AggregatedTrend | None:
    topic_lower = topic.lower()
    for t in trends:
        if t.topic.lower() == topic_lower:
            return t
    for t in trends:
        if topic_lower in t.topic.lower() or t.topic.lower() in topic_lower:
            return t
    return None


async def score_opportunities(
    *,
    trends: list[AggregatedTrend],
    llm: LLMClient,
    temperature: float = 0.7,
    max_tokens: int = 4096,
) -> list[Opportunity]:
    if not trends:
        return []

    user_prompt = OPPORTUNITY_SCORER_USER.render(trends=trends)

    raw = await llm.chat(
        system_prompt=OPPORTUNITY_SCORER_SYSTEM,
        user_prompt=user_prompt,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    json_str = _extract_json(raw)
    try:
        items = json.loads(json_str)
    except json.JSONDecodeError:
        _logger.error("opportunity_scorer_json_parse_failed", raw=raw[:500])
        return []

    if not isinstance(items, list):
        items = [items]

    opportunities: list[Opportunity] = []
    for item in items:
        trend_topic = item.get("trend_topic", "")
        trend = _find_trend_by_topic(trends, trend_topic)
        if trend is None:
            trend = trends[0] if trends else None
        if trend is None:
            continue

        empty_plan = ActionPlan(
            steps=[ActionStep(step_number=1, action="待生成", details="", estimated_time="")],
            tools_needed=[],
            initial_investment="待评估",
            time_to_first_revenue="待评估",
            prerequisites=[],
        )

        opp = Opportunity(
            trend=trend,
            category=_safe_category(item.get("category", "other")),
            urgency=_safe_urgency(item.get("urgency", "this_month")),
            score=float(item.get("score", 0.5)),
            title=item.get("title", trend_topic),
            summary=item.get("summary", ""),
            estimated_monthly_revenue=item.get("estimated_monthly_revenue", "未知"),
            risks=item.get("risks", []),
            action_plan=empty_plan,
        )
        opportunities.append(opp)

    opportunities.sort(key=lambda o: o.score, reverse=True)
    _logger.info("opportunities_scored", count=len(opportunities))
    return opportunities
