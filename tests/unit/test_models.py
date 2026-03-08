from datetime import datetime, timezone

from earn_agent.models.enums import (
    DataSourceType,
    OpportunityCategory,
    TrendDirection,
    Urgency,
)
from earn_agent.models.opportunity import ActionPlan, ActionStep, Opportunity
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.models.report import AnalysisReport, CollectorRunStats
from earn_agent.models.trend import AggregatedTrend, TrendSignal


def test_raw_data_point_defaults():
    point = RawDataPoint(
        source=DataSourceType.HACKER_NEWS,
        title="Test Post",
    )
    assert point.description == ""
    assert point.url == ""
    assert point.metrics == {}
    assert point.tags == []


def test_trend_signal_creation():
    signal = TrendSignal(
        fingerprint="abc123",
        source=DataSourceType.HACKER_NEWS,
        topic="AI Tools",
        title="New AI Tool",
        normalized_score=0.75,
        direction=TrendDirection.RISING,
        raw_metrics={"score": 150},
        tags=["ai"],
        detected_at=datetime.now(timezone.utc),
    )
    assert signal.normalized_score == 0.75
    assert signal.direction == TrendDirection.RISING


def test_aggregated_trend_source_count():
    signals = [
        TrendSignal(
            fingerprint=f"fp{i}",
            source=DataSourceType.HACKER_NEWS,
            topic="AI",
            title=f"Post {i}",
            normalized_score=0.5,
            direction=TrendDirection.RISING,
            raw_metrics={},
            tags=[],
            detected_at=datetime.now(timezone.utc),
        )
        for i in range(3)
    ]
    trend = AggregatedTrend(
        topic="AI",
        signals=signals,
        combined_score=0.5,
        momentum=TrendDirection.RISING,
        first_seen=datetime.now(timezone.utc),
        tags=["ai"],
    )
    assert trend.source_count == 3


def test_opportunity_has_uuid():
    signal = TrendSignal(
        fingerprint="fp1",
        source=DataSourceType.HACKER_NEWS,
        topic="AI",
        title="Test",
        normalized_score=0.5,
        direction=TrendDirection.RISING,
        raw_metrics={},
        tags=[],
        detected_at=datetime.now(timezone.utc),
    )
    trend = AggregatedTrend(
        topic="AI",
        signals=[signal],
        combined_score=0.5,
        momentum=TrendDirection.RISING,
        first_seen=datetime.now(timezone.utc),
        tags=[],
    )
    opp = Opportunity(
        trend=trend,
        category=OpportunityCategory.AI_APPLICATION,
        urgency=Urgency.THIS_WEEK,
        score=0.85,
        title="Test Opportunity",
        summary="Summary",
        estimated_monthly_revenue="$1000",
        risks=["risk1"],
        action_plan=ActionPlan(
            steps=[ActionStep(step_number=1, action="Do it", details="", estimated_time="1h")],
            tools_needed=[],
            initial_investment="$0",
            time_to_first_revenue="1 week",
            prerequisites=[],
        ),
    )
    assert len(opp.id) > 10


def test_collector_run_stats():
    stats = CollectorRunStats(
        source=DataSourceType.HACKER_NEWS,
        success=True,
        items_collected=30,
        duration_seconds=2.5,
    )
    assert stats.error is None


def test_analysis_report():
    report = AnalysisReport(
        id="test-id",
        run_at=datetime.now(timezone.utc),
        collector_stats=[],
        total_trends=5,
        total_opportunities=2,
        opportunities=[],
        summary="Test summary",
    )
    assert report.total_trends == 5
