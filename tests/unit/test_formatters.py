from datetime import datetime, timezone

from earn_agent.models.enums import (
    DataSourceType,
    OpportunityCategory,
    TrendDirection,
    Urgency,
)
from earn_agent.models.opportunity import ActionPlan, ActionStep, Opportunity
from earn_agent.models.report import AnalysisReport
from earn_agent.models.trend import AggregatedTrend, TrendSignal
from earn_agent.notifiers.feishu.formatters import (
    format_opportunity_bitable_row,
    format_report_card,
)


def _make_report() -> AnalysisReport:
    signal = TrendSignal(
        fingerprint="fp1",
        source=DataSourceType.HACKER_NEWS,
        topic="AI Tools",
        title="AI Tool Post",
        normalized_score=0.8,
        direction=TrendDirection.RISING,
        raw_metrics={"score": 200},
        tags=["ai"],
        detected_at=datetime.now(timezone.utc),
    )
    trend = AggregatedTrend(
        topic="AI Tools",
        signals=[signal],
        combined_score=0.8,
        momentum=TrendDirection.RISING,
        first_seen=datetime.now(timezone.utc),
        tags=["ai"],
    )
    opp = Opportunity(
        trend=trend,
        category=OpportunityCategory.AI_APPLICATION,
        urgency=Urgency.THIS_WEEK,
        score=0.85,
        title="AI Tool Builder",
        summary="Build AI tools for developers",
        estimated_monthly_revenue="$2000-$5000",
        risks=["Competition", "Market saturation"],
        action_plan=ActionPlan(
            steps=[
                ActionStep(step_number=1, action="Research market", details="", estimated_time="2h"),
                ActionStep(step_number=2, action="Build MVP", details="", estimated_time="1 week"),
            ],
            tools_needed=["Python", "OpenAI API"],
            initial_investment="$50",
            time_to_first_revenue="2 weeks",
            prerequisites=["Programming skills"],
        ),
    )
    return AnalysisReport(
        id="report-1",
        run_at=datetime.now(timezone.utc),
        collector_stats=[],
        total_trends=5,
        total_opportunities=1,
        opportunities=[opp],
        summary="Test summary",
    )


def test_format_report_card():
    report = _make_report()
    card = format_report_card(report)
    assert card["msg_type"] == "interactive"
    assert "card" in card
    assert "header" in card["card"]
    assert len(card["card"]["elements"]) > 0


def test_format_bitable_row():
    report = _make_report()
    opp = report.opportunities[0]
    row = format_opportunity_bitable_row(opportunity=opp, run_id="run-1")
    assert "fields" in row
    fields = row["fields"]
    assert fields["标题"] == "AI Tool Builder"
    assert fields["评分"] == 0.85
    assert "运行ID" in fields
