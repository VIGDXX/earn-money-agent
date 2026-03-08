from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from earn_agent.models.enums import DataSourceType, TrendDirection
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.models.trend import TrendSignal

_SCORE_CONFIGS: dict[DataSourceType, dict[str, float]] = {
    DataSourceType.HACKER_NEWS: {"key": "score", "max_val": 500.0},
    DataSourceType.GITHUB_TRENDING: {"key": "stars_today", "max_val": 1000.0},
}

_DEFAULT_MAX = 100.0


def _compute_fingerprint(point: RawDataPoint) -> str:
    raw = f"{point.source}:{point.title}:{point.url}".lower()
    return hashlib.sha256(raw.encode()).hexdigest()


def _normalize_score(point: RawDataPoint) -> float:
    cfg = _SCORE_CONFIGS.get(point.source)
    if cfg:
        key = str(cfg["key"])
        max_val = cfg["max_val"]
    else:
        key = next(iter(point.metrics), "")
        max_val = _DEFAULT_MAX

    raw_score = point.metrics.get(key, 0.0)
    return min(raw_score / max_val, 1.0)


def _infer_direction(score: float) -> TrendDirection:
    if score >= 0.8:
        return TrendDirection.EXPLOSIVE
    if score >= 0.4:
        return TrendDirection.RISING
    if score >= 0.15:
        return TrendDirection.STABLE
    return TrendDirection.DECLINING


def _extract_topic(point: RawDataPoint) -> str:
    title = point.title.strip()
    for prefix in ("Show HN:", "Ask HN:", "Tell HN:", "Launch HN:"):
        if title.startswith(prefix):
            title = title[len(prefix):].strip()
            break
    return title


def normalize(point: RawDataPoint) -> TrendSignal:
    score = _normalize_score(point)
    return TrendSignal(
        fingerprint=_compute_fingerprint(point),
        source=point.source,
        topic=_extract_topic(point),
        title=point.title,
        url=point.url,
        normalized_score=score,
        direction=_infer_direction(score),
        raw_metrics=point.metrics,
        tags=point.tags,
        detected_at=point.collected_at or datetime.now(timezone.utc),
    )


def normalize_batch(points: list[RawDataPoint]) -> list[TrendSignal]:
    return [normalize(p) for p in points]
