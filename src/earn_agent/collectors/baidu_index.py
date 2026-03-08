from __future__ import annotations

from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup

from earn_agent.collectors.base import AbstractCollector
from earn_agent.models.enums import DataSourceType
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)

_BAIDU_HOT_URL = "https://top.baidu.com/board?tab=realtime"


class BaiduIndexCollector(AbstractCollector):

    @property
    def source_type(self) -> DataSourceType:
        return DataSourceType.BAIDU_INDEX

    @property
    def name(self) -> str:
        return "baidu_index"

    def is_configured(self) -> bool:
        return True

    async def collect(self) -> list[RawDataPoint]:
        results: list[RawDataPoint] = []
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(30.0),
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "Accept-Language": "zh-CN,zh;q=0.9",
                },
                follow_redirects=True,
            ) as client:
                resp = await client.get(_BAIDU_HOT_URL)
                resp.raise_for_status()

            soup = BeautifulSoup(resp.text, "html.parser")
            items = soup.select(".item_1LlAA")

            for rank, item in enumerate(items[:50], start=1):
                try:
                    title_el = item.select_one(".c-single-text-ellipsis")
                    if not title_el:
                        title_el = item.select_one(".title_dIF3B")
                    if not title_el:
                        continue
                    title = title_el.get_text(strip=True)
                    if not title:
                        continue

                    heat_el = item.select_one(".hot-index_1Bl1a")
                    heat = 0.0
                    if heat_el:
                        heat_text = heat_el.get_text(strip=True).replace(",", "").replace("万", "0000")
                        try:
                            heat = float(heat_text)
                        except ValueError:
                            heat = float(50 - rank + 1)

                    link_el = item.select_one("a")
                    url = link_el.get("href", "") if link_el else ""

                    results.append(
                        RawDataPoint(
                            source=DataSourceType.BAIDU_INDEX,
                            title=title,
                            url=url,
                            metrics={"heat": heat if heat > 0 else float(50 - rank + 1)},
                            tags=["baidu", "trending", "china", "search"],
                            collected_at=datetime.now(timezone.utc),
                        )
                    )
                except Exception:
                    _logger.warning("baidu_index_item_parse_error", rank=rank)

        except Exception:
            _logger.warning("baidu_index_fetch_failed", url=_BAIDU_HOT_URL)

        _logger.info("baidu_index_collected", count=len(results))
        return results
