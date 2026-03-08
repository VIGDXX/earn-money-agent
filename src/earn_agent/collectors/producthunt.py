from __future__ import annotations

import os
from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup

from earn_agent.collectors.base import AbstractCollector
from earn_agent.models.enums import DataSourceType
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)

_PRODUCTHUNT_URL = "https://www.producthunt.com"
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}


class ProductHuntCollector(AbstractCollector):

    @property
    def source_type(self) -> DataSourceType:
        return DataSourceType.PRODUCTHUNT

    @property
    def name(self) -> str:
        return "producthunt"

    def is_configured(self) -> bool:
        return bool(os.environ.get("PRODUCTHUNT_API_TOKEN"))

    async def collect(self) -> list[RawDataPoint]:
        results: list[RawDataPoint] = []
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(30.0),
                headers=_HEADERS,
                follow_redirects=True,
            ) as client:
                resp = await client.get(_PRODUCTHUNT_URL)
                resp.raise_for_status()

            soup = BeautifulSoup(resp.text, "html.parser")

            items = soup.select("li[data-test='post-item']")
            if not items:
                items = soup.select("[data-test='homepage-section-0'] li")
            if not items:
                items = soup.select("li[class*='item']")

            for item in items:
                try:
                    name_el = item.select_one("a[data-test='post-name']") or item.select_one("h3") or item.select_one("h2")
                    if not name_el:
                        continue

                    title = name_el.get_text(strip=True)
                    if not title:
                        continue

                    link_el = item.select_one("a[href]")
                    href = link_el.get("href", "") if link_el else ""
                    url = f"{_PRODUCTHUNT_URL}{href}" if href.startswith("/") else href

                    tagline_el = item.select_one("[data-test='post-tagline']") or item.select_one("p")
                    description = tagline_el.get_text(strip=True) if tagline_el else ""

                    votes_el = item.select_one("[data-test='vote-button']") or item.select_one("button[class*='vote']")
                    votes = 0.0
                    if votes_el:
                        votes_text = votes_el.get_text(strip=True).replace(",", "")
                        try:
                            votes = float(votes_text)
                        except ValueError:
                            votes = 0.0

                    results.append(
                        RawDataPoint(
                            source=DataSourceType.PRODUCTHUNT,
                            title=title,
                            description=description,
                            url=url,
                            metrics={"votes": votes},
                            tags=["producthunt", "product"],
                            collected_at=datetime.now(timezone.utc),
                        )
                    )
                except Exception:
                    _logger.warning("producthunt_item_parse_error")

        except Exception:
            _logger.exception("producthunt_collect_failed")

        _logger.info("producthunt_collected", count=len(results))
        return results
