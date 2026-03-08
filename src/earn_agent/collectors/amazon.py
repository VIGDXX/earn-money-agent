from __future__ import annotations

from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup

from earn_agent.collectors.base import AbstractCollector
from earn_agent.models.enums import DataSourceType
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)

_AMAZON_MOVERS_URL = "https://www.amazon.com/gp/movers-and-shakers/ref=zg_bs_tab"
_AMAZON_BEST_SELLERS_URL = "https://www.amazon.com/bestsellers"
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
}
_TOP_N = 30


class AmazonCollector(AbstractCollector):

    @property
    def source_type(self) -> DataSourceType:
        return DataSourceType.AMAZON

    @property
    def name(self) -> str:
        return "amazon"

    def is_configured(self) -> bool:
        return True

    async def collect(self) -> list[RawDataPoint]:
        results: list[RawDataPoint] = []

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            headers=_HEADERS,
            follow_redirects=True,
        ) as client:
            for url, tag_label in [
                (_AMAZON_MOVERS_URL, "movers-and-shakers"),
                (_AMAZON_BEST_SELLERS_URL, "best-sellers"),
            ]:
                try:
                    resp = await client.get(url)
                    resp.raise_for_status()
                    page_results = self._parse_page(
                        html=resp.text,
                        source_url=url,
                        tag_label=tag_label,
                    )
                    results.extend(page_results)
                    if results:
                        break
                except Exception:
                    _logger.warning("amazon_page_fetch_failed", url=url)

        _logger.info("amazon_collected", count=len(results))
        return results

    def _parse_page(
        self,
        *,
        html: str,
        source_url: str,
        tag_label: str,
    ) -> list[RawDataPoint]:
        results: list[RawDataPoint] = []
        soup = BeautifulSoup(html, "html.parser")

        items = soup.select("div.zg-grid-general-faceout") or soup.select("li.zg-item-immersion")

        for rank, item in enumerate(items[:_TOP_N], start=1):
            try:
                name_el = (
                    item.select_one("._cDEzb_p13n-sc-css-line-clamp-3_g3dy1")
                    or item.select_one("._cDEzb_p13n-sc-css-line-clamp-1_1Fn6R")
                    or item.select_one("span.zg-text-center-align")
                    or item.select_one("div.p13n-sc-truncated")
                    or item.select_one("a.a-link-normal span")
                )
                title = name_el.get_text(strip=True) if name_el else ""
                if not title:
                    continue

                link_el = item.select_one("a.a-link-normal[href]")
                href = link_el.get("href", "") if link_el else ""
                item_url = (
                    f"https://www.amazon.com{href}"
                    if href.startswith("/")
                    else href or source_url
                )

                results.append(
                    RawDataPoint(
                        source=DataSourceType.AMAZON,
                        title=title,
                        url=item_url,
                        metrics={"rank": float(rank)},
                        tags=["amazon", tag_label],
                        collected_at=datetime.now(timezone.utc),
                    )
                )
            except Exception:
                _logger.warning("amazon_item_parse_error", rank=rank)

        return results
