from datetime import datetime, timezone

from earn_agent.models.enums import DataSourceType, TrendDirection
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.models.trend import TrendSignal
from earn_agent.pipeline.aggregator import aggregate
from earn_agent.pipeline.normalizer import normalize, normalize_batch


def _make_raw_point(
    *,
    title: str = "Test Post",
    source: DataSourceType = DataSourceType.HACKER_NEWS,
    score: float = 100.0,
) -> RawDataPoint:
    return RawDataPoint(
        source=source,
        title=title,
        url=f"https://example.com/{title.replace(' ', '-')}",
        metrics={"score": score},
        tags=["test"],
        collected_at=datetime.now(timezone.utc),
    )


def test_normalize_creates_fingerprint():
    point = _make_raw_point()
    signal = normalize(point)
    assert len(signal.fingerprint) == 64
    assert signal.source == DataSourceType.HACKER_NEWS


def test_normalize_score_capped_at_1():
    point = _make_raw_point(score=9999.0)
    signal = normalize(point)
    assert signal.normalized_score == 1.0


def test_normalize_score_calculation():
    point = _make_raw_point(score=250.0)
    signal = normalize(point)
    assert signal.normalized_score == 0.5


def test_normalize_direction_explosive():
    point = _make_raw_point(score=500.0)
    signal = normalize(point)
    assert signal.direction == TrendDirection.EXPLOSIVE


def test_normalize_direction_rising():
    point = _make_raw_point(score=250.0)
    signal = normalize(point)
    assert signal.direction == TrendDirection.RISING


def test_normalize_strip_show_hn():
    point = _make_raw_point(title="Show HN: My Cool Project")
    signal = normalize(point)
    assert signal.topic == "My Cool Project"


def test_normalize_batch():
    points = [_make_raw_point(title=f"Post {i}") for i in range(5)]
    signals = normalize_batch(points)
    assert len(signals) == 5


def test_aggregate_groups_similar():
    signals = [
        TrendSignal(
            fingerprint=f"fp{i}",
            source=DataSourceType.HACKER_NEWS,
            topic="AI Tools",
            title=f"AI Tools Post {i}",
            normalized_score=0.5,
            direction=TrendDirection.RISING,
            raw_metrics={"score": 100},
            tags=["ai"],
            detected_at=datetime.now(timezone.utc),
        )
        for i in range(3)
    ]
    trends = aggregate(signals)
    assert len(trends) == 1
    assert trends[0].source_count == 3


def test_aggregate_separate_topics():
    s1 = TrendSignal(
        fingerprint="fp1",
        source=DataSourceType.HACKER_NEWS,
        topic="AI",
        title="AI Post",
        normalized_score=0.5,
        direction=TrendDirection.RISING,
        raw_metrics={},
        tags=[],
        detected_at=datetime.now(timezone.utc),
    )
    s2 = TrendSignal(
        fingerprint="fp2",
        source=DataSourceType.GITHUB_TRENDING,
        topic="Blockchain",
        title="Blockchain Post",
        normalized_score=0.3,
        direction=TrendDirection.STABLE,
        raw_metrics={},
        tags=[],
        detected_at=datetime.now(timezone.utc),
    )
    trends = aggregate([s1, s2])
    assert len(trends) == 2


def test_aggregate_sorted_by_score():
    signals = [
        TrendSignal(
            fingerprint="fp_low",
            source=DataSourceType.HACKER_NEWS,
            topic="Low Score Topic",
            title="Low",
            normalized_score=0.1,
            direction=TrendDirection.STABLE,
            raw_metrics={},
            tags=[],
            detected_at=datetime.now(timezone.utc),
        ),
        TrendSignal(
            fingerprint="fp_high",
            source=DataSourceType.HACKER_NEWS,
            topic="High Score Topic",
            title="High",
            normalized_score=0.9,
            direction=TrendDirection.EXPLOSIVE,
            raw_metrics={},
            tags=[],
            detected_at=datetime.now(timezone.utc),
        ),
    ]
    trends = aggregate(signals)
    assert trends[0].combined_score > trends[1].combined_score
