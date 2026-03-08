from __future__ import annotations

import re
from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup

from earn_agent.collectors.base import AbstractCollector
from earn_agent.models.enums import DataSourceType
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)

_GITHUB_TRENDING_URL = "https://github.com/trending"
_STARS_PATTERN = re.compile(r"([\d,]+)\s*stars\s*today", re.IGNORECASE)


class GitHubTrendingCollector(AbstractCollector):

    @property
    def source_type(self) -> DataSourceType:
        return DataSourceType.GITHUB_TRENDING

    @property
    def name(self) -> str:
        return "github_trending"

    def is_configured(self) -> bool:
        return True

    async def collect(self) -> list[RawDataPoint]:
        results: list[RawDataPoint] = []
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            headers={"User-Agent": "earn-money-agent/0.1.0"},
            follow_redirects=True,
        ) as client:
            resp = await client.get(_GITHUB_TRENDING_URL)
            resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")
        articles = soup.select("article.Box-row")

        for article in articles[:30]:
            try:
                h2 = article.select_one("h2")
                if not h2:
                    continue
                a_tag = h2.select_one("a")
                if not a_tag:
                    continue

                repo_path = a_tag.get("href", "").strip()
                repo_name = repo_path.lstrip("/")
                url = f"https://github.com{repo_path}"

                description_p = article.select_one("p")
                description = description_p.get_text(strip=True) if description_p else ""

                stars_today = 0.0
                star_span = article.select_one("span.d-inline-block.float-sm-right")
                if star_span:
                    match = _STARS_PATTERN.search(star_span.get_text())
                    if match:
                        stars_today = float(match.group(1).replace(",", ""))

                lang_span = article.select_one("[itemprop='programmingLanguage']")
                language = lang_span.get_text(strip=True) if lang_span else ""
                tags = ["github", "open-source"]
                if language:
                    tags.append(language.lower())

                results.append(
                    RawDataPoint(
                        source=DataSourceType.GITHUB_TRENDING,
                        title=repo_name,
                        description=description,
                        url=url,
                        metrics={"stars_today": stars_today},
                        tags=tags,
                        collected_at=datetime.now(timezone.utc),
                    )
                )
            except Exception:
                _logger.warning("github_trending_parse_error")

        _logger.info("github_trending_collected", count=len(results))
        return results
