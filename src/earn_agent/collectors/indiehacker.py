from __future__ import annotations

from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup

from earn_agent.collectors.base import AbstractCollector
from earn_agent.models.enums import DataSourceType
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)

_INDIEHACKERS_POSTS_URL = "https://www.indiehackers.com/posts"
_INDIEHACKERS_PRODUCTS_URL = "https://www.indiehackers.com/products"
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}
_TOP_N = 30


class IndieHackerCollector(AbstractCollector):

    @property
    def source_type(self) -> DataSourceType:
        return DataSourceType.INDIEHACKER

    @property
    def name(self) -> str:
        return "indiehacker"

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
                (_INDIEHACKERS_POSTS_URL, "post"),
                (_INDIEHACKERS_PRODUCTS_URL, "product"),
            ]:
                try:
                    resp = await client.get(url)
                    resp.raise_for_status()
                    page_results = self._parse_page(
                        html=resp.text,
                        base_url=url,
                        tag_label=tag_label,
                    )
                    results.extend(page_results)
                except Exception:
                    _logger.warning("indiehacker_page_fetch_failed", url=url)

        _logger.info("indiehacker_collected", count=len(results))
        return results

    def _parse_page(
        self,
        *,
        html: str,
        base_url: str,
        tag_label: str,
    ) -> list[RawDataPoint]:
        results: list[RawDataPoint] = []
        soup = BeautifulSoup(html, "html.parser")

        items = (
            soup.select("div.feed-item")
            or soup.select("div.post-item")
            or soup.select("div[class*='post']")
            or soup.select("article")
        )

        for item in items[:_TOP_N]:
            try:
                title_el = (
                    item.select_one("a.feed-item__title-link")
                    or item.select_one("h2 a")
                    or item.select_one("h3 a")
                    or item.select_one("a[class*='title']")
                )
                if not title_el:
                    continue

                title = title_el.get_text(strip=True)
                if not title:
                    continue

                href = title_el.get("href", "")
                item_url = (
                    f"https://www.indiehackers.com{href}"
                    if href.startswith("/")
                    else href or base_url
                )

                score = 0.0
                score_el = (
                    item.select_one("span.vote-count")
                    or item.select_one("[class*='vote']")
                    or item.select_one("[class*='upvote']")
                    or item.select_one("[class*='like']")
                )
                if score_el:
                    score_text = score_el.get_text(strip=True).replace(",", "")
                    try:
                        score = float(score_text)
                    except ValueError:
                        score = 0.0

                description_el = item.select_one("p") or item.select_one("[class*='description']")
                description = description_el.get_text(strip=True) if description_el else ""

                results.append(
                    RawDataPoint(
                        source=DataSourceType.INDIEHACKER,
                        title=title,
                        description=description,
                        url=item_url,
                        metrics={"score": score},
                        tags=["indiehacker", tag_label],
                        collected_at=datetime.now(timezone.utc),
                    )
                )
            except Exception:
                _logger.warning("indiehacker_item_parse_error")

        return results
