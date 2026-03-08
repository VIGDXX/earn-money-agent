from __future__ import annotations

from collections import defaultdict

from earn_agent.models.enums import TrendDirection
from earn_agent.models.trend import AggregatedTrend, TrendSignal
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)


def _merge_tags(signals: list[TrendSignal]) -> list[str]:
    seen: set[str] = set()
    tags: list[str] = []
    for sig in signals:
        for t in sig.tags:
            if t not in seen:
                seen.add(t)
                tags.append(t)
    return tags


def _dominant_direction(signals: list[TrendSignal]) -> TrendDirection:
    if any(s.direction == TrendDirection.EXPLOSIVE for s in signals):
        return TrendDirection.EXPLOSIVE
    directions = [s.direction for s in signals]
    rising = directions.count(TrendDirection.RISING)
    if rising >= len(directions) / 2:
        return TrendDirection.RISING
    stable = directions.count(TrendDirection.STABLE)
    if stable >= len(directions) / 2:
        return TrendDirection.STABLE
    return TrendDirection.DECLINING


def _topic_key(signal: TrendSignal) -> str:
    words = signal.topic.lower().split()
    return " ".join(sorted(set(words)))


def aggregate(signals: list[TrendSignal]) -> list[AggregatedTrend]:
    groups: dict[str, list[TrendSignal]] = defaultdict(list)
    for sig in signals:
        key = _topic_key(sig)
        groups[key].append(sig)

    trends: list[AggregatedTrend] = []
    for _key, sigs in groups.items():
        combined = sum(s.normalized_score for s in sigs) / len(sigs)
        combined = min(combined * (1 + 0.1 * (len(sigs) - 1)), 1.0)

        trends.append(
            AggregatedTrend(
                topic=sigs[0].topic,
                signals=sigs,
                combined_score=round(combined, 4),
                momentum=_dominant_direction(sigs),
                first_seen=min(s.detected_at for s in sigs),
                tags=_merge_tags(sigs),
            )
        )

    trends.sort(key=lambda t: t.combined_score, reverse=True)
    _logger.info("aggregation_complete", groups=len(trends), signals=len(signals))
    return trends
