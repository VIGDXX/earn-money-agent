from __future__ import annotations

import os
from datetime import datetime, timezone

import httpx

from earn_agent.collectors.base import AbstractCollector
from earn_agent.models.enums import DataSourceType
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)

_TWITTER_TRENDS_URL = "https://api.twitter.com/2/trends/by/woeid/1"
_TWITTER_SEARCH_URL = "https://api.twitter.com/2/tweets/search/recent"
_TRENDING_TOPICS = [
    "AI startup",
    "SaaS",
    "indie hacker",
    "side project",
    "passive income",
]
_TOP_N = 20


class TwitterCollector(AbstractCollector):

    @property
    def source_type(self) -> DataSourceType:
        return DataSourceType.TWITTER

    @property
    def name(self) -> str:
        return "twitter"

    def is_configured(self) -> bool:
        return bool(os.environ.get("TWITTER_BEARER_TOKEN"))

    async def collect(self) -> list[RawDataPoint]:
        bearer_token = os.environ.get("TWITTER_BEARER_TOKEN", "")
        if not bearer_token:
            _logger.warning("twitter_not_configured")
            return []

        results: list[RawDataPoint] = []
        headers = {"Authorization": f"Bearer {bearer_token}"}

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            headers=headers,
            follow_redirects=True,
        ) as client:
            try:
                resp = await client.get(
                    _TWITTER_TRENDS_URL,
                    params={"max_results": _TOP_N},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    trends = data.get("data", [])
                    for rank, trend in enumerate(trends[:_TOP_N], start=1):
                        name = trend.get("name", trend.get("trend_name", ""))
                        if not name:
                            continue
                        tweet_volume = float(trend.get("tweet_count", 0) or 0)
                        results.append(
                            RawDataPoint(
                                source=DataSourceType.TWITTER,
                                title=name,
                                url=f"https://twitter.com/search?q={name.replace(' ', '%20')}",
                                metrics={"tweet_volume": tweet_volume, "rank": float(rank)},
                                tags=["twitter", "trending"],
                                collected_at=datetime.now(timezone.utc),
                            )
                        )
                else:
                    _logger.warning(
                        "twitter_trends_api_error",
                        status_code=resp.status_code,
                    )
            except Exception:
                _logger.exception("twitter_collect_failed")

        if not results:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(30.0),
                headers=headers,
                follow_redirects=True,
            ) as client:
                for topic in _TRENDING_TOPICS:
                    try:
                        resp = await client.get(
                            _TWITTER_SEARCH_URL,
                            params={
                                "query": topic,
                                "max_results": 10,
                                "tweet.fields": "public_metrics",
                            },
                        )
                        if resp.status_code != 200:
                            continue
                        data = resp.json()
                        tweets = data.get("data", [])
                        total_volume = sum(
                            t.get("public_metrics", {}).get("like_count", 0) for t in tweets
                        )
                        results.append(
                            RawDataPoint(
                                source=DataSourceType.TWITTER,
                                title=topic,
                                url=f"https://twitter.com/search?q={topic.replace(' ', '%20')}",
                                metrics={"tweet_volume": float(total_volume)},
                                tags=["twitter", "search"],
                                collected_at=datetime.now(timezone.utc),
                            )
                        )
                    except Exception:
                        _logger.warning("twitter_search_failed", topic=topic)

        _logger.info("twitter_collected", count=len(results))
        return results
