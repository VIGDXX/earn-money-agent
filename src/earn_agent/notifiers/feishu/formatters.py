from __future__ import annotations

from typing import Any

from earn_agent.models.opportunity import Opportunity
from earn_agent.models.report import AnalysisReport


def _opportunity_card_element(opp: Opportunity) -> dict[str, Any]:
    steps_text = "\n".join(
        f"{s.step_number}. {s.action} ({s.estimated_time})" for s in opp.action_plan.steps[:5]
    )
    risks_text = "、".join(opp.risks[:3]) if opp.risks else "暂无"

    return {
        "tag": "div",
        "text": {
            "tag": "lark_md",
            "content": (
                f"**{opp.title}** | 评分: {opp.score:.2f} | {opp.urgency.value}\n"
                f"📋 {opp.summary}\n"
                f"💰 预估月收入: {opp.estimated_monthly_revenue}\n"
                f"⚠️ 风险: {risks_text}\n\n"
                f"**行动纲领:**\n{steps_text}\n"
                f"🛠️ 工具: {', '.join(opp.action_plan.tools_needed[:5])}\n"
                f"💵 初始投入: {opp.action_plan.initial_investment} | "
                f"⏰ 首次收入: {opp.action_plan.time_to_first_revenue}"
            ),
        },
    }


def format_report_card(report: AnalysisReport) -> dict[str, Any]:
    elements: list[dict[str, Any]] = [
        {
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": (
                    f"📊 **分析报告** | {report.run_at.strftime('%Y-%m-%d %H:%M')}\n"
                    f"趋势数: {report.total_trends} | 商机数: {report.total_opportunities}\n\n"
                    f"{report.summary}"
                ),
            },
        },
        {"tag": "hr"},
    ]

    for opp in report.opportunities[:5]:
        elements.append(_opportunity_card_element(opp))
        elements.append({"tag": "hr"})

    return {
        "msg_type": "interactive",
        "card": {
            "header": {
                "title": {"tag": "plain_text", "content": "💡 商机发现报告"},
                "template": "blue",
            },
            "elements": elements,
        },
    }


def format_opportunity_bitable_row(
    *, opportunity: Opportunity, run_id: str
) -> dict[str, Any]:
    return {
        "fields": {
            "标题": opportunity.title,
            "类别": opportunity.category.value,
            "紧迫度": opportunity.urgency.value,
            "评分": opportunity.score,
            "摘要": opportunity.summary,
            "预估月收入": opportunity.estimated_monthly_revenue,
            "风险": "、".join(opportunity.risks),
            "行动步骤": "\n".join(
                f"{s.step_number}. {s.action}" for s in opportunity.action_plan.steps
            ),
            "初始投入": opportunity.action_plan.initial_investment,
            "首次收入时间": opportunity.action_plan.time_to_first_revenue,
            "运行ID": run_id,
            "分析时间": opportunity.analyzed_at.strftime("%Y-%m-%d %H:%M"),
        }
    }
