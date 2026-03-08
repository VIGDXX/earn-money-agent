from __future__ import annotations

import os
from datetime import datetime, timezone

import httpx

from earn_agent.collectors.base import AbstractCollector
from earn_agent.models.enums import DataSourceType
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)

_SUBREDDITS = ["SideProject", "startups", "Entrepreneur"]
_TOP_N = 25
_REDDIT_JSON_URL = "https://www.reddit.com/r/{subreddit}/hot.json?limit={limit}"
_HEADERS = {
    "User-Agent": "earn-money-agent/0.1.0 (by /u/earn_agent)",
}


class RedditCollector(AbstractCollector):

    @property
    def source_type(self) -> DataSourceType:
        return DataSourceType.REDDIT

    @property
    def name(self) -> str:
        return "reddit"

    def is_configured(self) -> bool:
        return bool(
            os.environ.get("REDDIT_CLIENT_ID")
            and os.environ.get("REDDIT_CLIENT_SECRET")
        )

    async def collect(self) -> list[RawDataPoint]:
        results: list[RawDataPoint] = []
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            headers=_HEADERS,
            follow_redirects=True,
        ) as client:
            for subreddit in _SUBREDDITS:
                try:
                    url = _REDDIT_JSON_URL.format(subreddit=subreddit, limit=_TOP_N)
                    resp = await client.get(url)
                    resp.raise_for_status()
                    data = resp.json()

                    posts = data.get("data", {}).get("children", [])
                    for post in posts:
                        post_data = post.get("data", {})
                        title = post_data.get("title", "")
                        score = float(post_data.get("score", 0))
                        num_comments = float(post_data.get("num_comments", 0))
                        permalink = post_data.get("permalink", "")
                        post_url = (
                            f"https://www.reddit.com{permalink}"
                            if permalink
                            else ""
                        )

                        if not title:
                            continue

                        results.append(
                            RawDataPoint(
                                source=DataSourceType.REDDIT,
                                title=title,
                                url=post_url,
                                metrics={"score": score, "comments": num_comments},
                                tags=["reddit", subreddit.lower()],
                                collected_at=datetime.now(timezone.utc),
                            )
                        )
                except Exception:
                    _logger.warning("reddit_subreddit_fetch_failed", subreddit=subreddit)

        _logger.info("reddit_collected", count=len(results))
        return results
