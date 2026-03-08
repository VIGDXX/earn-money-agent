from __future__ import annotations

from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup

from earn_agent.collectors.base import AbstractCollector
from earn_agent.models.enums import DataSourceType
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)

_TOPHUB_DOUYIN_URL = "https://tophub.today/n/DpQvNABoNE"


class DouyinCollector(AbstractCollector):

    @property
    def source_type(self) -> DataSourceType:
        return DataSourceType.DOUYIN

    @property
    def name(self) -> str:
        return "douyin"

    def is_configured(self) -> bool:
        return True

    async def collect(self) -> list[RawDataPoint]:
        results: list[RawDataPoint] = []
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(30.0),
                headers={"User-Agent": "earn-money-agent/0.1.0"},
                follow_redirects=True,
            ) as client:
                resp = await client.get(_TOPHUB_DOUYIN_URL)
                resp.raise_for_status()

            soup = BeautifulSoup(resp.text, "html.parser")
            items = soup.select(".cc-cd-cb-l a")

            for rank, item in enumerate(items[:50], start=1):
                try:
                    title = item.get_text(strip=True)
                    if not title:
                        continue
                    url = item.get("href", "")
                    if url and not url.startswith("http"):
                        url = f"https://tophub.today{url}"

                    results.append(
                        RawDataPoint(
                            source=DataSourceType.DOUYIN,
                            title=title,
                            url=url,
                            metrics={"heat": float(50 - rank + 1)},
                            tags=["douyin", "trending", "china"],
                            collected_at=datetime.now(timezone.utc),
                        )
                    )
                except Exception:
                    _logger.warning("douyin_item_parse_error", rank=rank)

        except Exception:
            _logger.warning("douyin_fetch_failed", url=_TOPHUB_DOUYIN_URL)

        _logger.info("douyin_collected", count=len(results))
        return results
