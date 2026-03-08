from __future__ import annotations

import json
import re

from earn_agent.analysis.llm_client import LLMClient
from earn_agent.analysis.prompts import ACTION_PLANNER_SYSTEM, ACTION_PLANNER_USER
from earn_agent.models.opportunity import ActionPlan, ActionStep, Opportunity
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)


def _extract_json(text: str) -> str:
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if match:
        return match.group(1).strip()
    text = text.strip()
    if text.startswith("{") or text.startswith("["):
        return text
    return "{}"


def _parse_action_plan(data: dict) -> ActionPlan:
    steps = []
    for s in data.get("steps", []):
        steps.append(
            ActionStep(
                step_number=s.get("step_number", len(steps) + 1),
                action=s.get("action", ""),
                details=s.get("details", ""),
                estimated_time=s.get("estimated_time", ""),
            )
        )
    return ActionPlan(
        steps=steps or [ActionStep(step_number=1, action="待定", details="", estimated_time="")],
        tools_needed=data.get("tools_needed", []),
        initial_investment=data.get("initial_investment", "未知"),
        time_to_first_revenue=data.get("time_to_first_revenue", "未知"),
        prerequisites=data.get("prerequisites", []),
    )


async def generate_action_plans(
    *,
    opportunities: list[Opportunity],
    llm: LLMClient,
    temperature: float = 0.7,
    max_tokens: int = 4096,
) -> list[Opportunity]:
    updated: list[Opportunity] = []
    for opp in opportunities:
        try:
            user_prompt = ACTION_PLANNER_USER.render(opportunity=opp)
            raw = await llm.chat(
                system_prompt=ACTION_PLANNER_SYSTEM,
                user_prompt=user_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            json_str = _extract_json(raw)
            data = json.loads(json_str)
            opp.action_plan = _parse_action_plan(data)
        except Exception:
            _logger.warning("action_plan_generation_failed", opportunity=opp.title)

        updated.append(opp)

    _logger.info("action_plans_generated", count=len(updated))
    return updated
