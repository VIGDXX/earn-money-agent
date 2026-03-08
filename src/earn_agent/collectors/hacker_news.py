from __future__ import annotations

from datetime import datetime, timezone

import httpx

from earn_agent.collectors.base import AbstractCollector
from earn_agent.models.enums import DataSourceType
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.utils.logging import get_logger
from earn_agent.utils.retry import default_retry

_logger = get_logger(__name__)

_HN_TOP_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
_HN_ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{item_id}.json"
_TOP_N = 30


class HackerNewsCollector(AbstractCollector):

    @property
    def source_type(self) -> DataSourceType:
        return DataSourceType.HACKER_NEWS

    @property
    def name(self) -> str:
        return "hacker_news"

    def is_configured(self) -> bool:
        return True

    @default_retry
    async def _fetch_json(self, client: httpx.AsyncClient, url: str) -> dict | list:
        resp = await client.get(url)
        resp.raise_for_status()
        return resp.json()

    async def collect(self) -> list[RawDataPoint]:
        results: list[RawDataPoint] = []
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
            top_ids = await self._fetch_json(client, _HN_TOP_URL)
            if not isinstance(top_ids, list):
                return results

            for item_id in top_ids[:_TOP_N]:
                try:
                    item = await self._fetch_json(
                        client, _HN_ITEM_URL.format(item_id=item_id)
                    )
                    if not isinstance(item, dict) or item.get("type") != "story":
                        continue

                    title = item.get("title", "")
                    score = float(item.get("score", 0))
                    comments = float(item.get("descendants", 0))
                    url = item.get("url", f"https://news.ycombinator.com/item?id={item_id}")

                    results.append(
                        RawDataPoint(
                            source=DataSourceType.HACKER_NEWS,
                            title=title,
                            url=url,
                            metrics={"score": score, "comments": comments},
                            tags=["tech", "startup"],
                            collected_at=datetime.now(timezone.utc),
                        )
                    )
                except Exception:
                    _logger.warning("hn_item_fetch_failed", item_id=item_id)

        _logger.info("hacker_news_collected", count=len(results))
        return results
