from __future__ import annotations

from datetime import datetime, timezone

from earn_agent.collectors.base import AbstractCollector
from earn_agent.models.enums import DataSourceType
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)

_TOP_N = 20


class GoogleTrendsCollector(AbstractCollector):

    @property
    def source_type(self) -> DataSourceType:
        return DataSourceType.GOOGLE_TRENDS

    @property
    def name(self) -> str:
        return "google_trends"

    def is_configured(self) -> bool:
        return True

    async def collect(self) -> list[RawDataPoint]:
        try:
            from pytrends.request import TrendReq
        except ImportError:
            _logger.error("google_trends_pytrends_not_installed")
            return []

        results: list[RawDataPoint] = []
        try:
            pytrends = TrendReq(hl="en-US", tz=0)
            trending_df = pytrends.trending_searches(pn="united_states")

            for rank, row in enumerate(trending_df.itertuples(), start=1):
                if rank > _TOP_N:
                    break
                term = str(row[1])
                results.append(
                    RawDataPoint(
                        source=DataSourceType.GOOGLE_TRENDS,
                        title=term,
                        url=f"https://trends.google.com/trends/explore?q={term.replace(' ', '+')}",
                        metrics={"rank": float(rank)},
                        tags=["trending", "google"],
                        collected_at=datetime.now(timezone.utc),
                    )
                )
        except Exception:
            _logger.exception("google_trends_collect_failed")

        _logger.info("google_trends_collected", count=len(results))
        return results
