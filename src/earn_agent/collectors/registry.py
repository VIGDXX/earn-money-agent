from __future__ import annotations

from earn_agent.collectors.base import AbstractCollector
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)


class CollectorRegistry:
    def __init__(self) -> None:
        self._collectors: list[AbstractCollector] = []

    def register(self, collector: AbstractCollector) -> None:
        self._collectors.append(collector)

    def get_configured(self, enabled_list: list[str] | None = None) -> list[AbstractCollector]:
        result: list[AbstractCollector] = []
        for c in self._collectors:
            if not c.is_configured():
                _logger.info("collector_skipped_not_configured", collector=c.name)
                continue
            if enabled_list and c.name not in enabled_list:
                _logger.info("collector_skipped_not_enabled", collector=c.name)
                continue
            result.append(c)
        return result


def build_registry() -> CollectorRegistry:
    from earn_agent.collectors.amazon import AmazonCollector
    from earn_agent.collectors.baidu_index import BaiduIndexCollector
    from earn_agent.collectors.douyin import DouyinCollector
    from earn_agent.collectors.github_trending import GitHubTrendingCollector
    from earn_agent.collectors.google_trends import GoogleTrendsCollector
    from earn_agent.collectors.hacker_news import HackerNewsCollector
    from earn_agent.collectors.indiehacker import IndieHackerCollector
    from earn_agent.collectors.producthunt import ProductHuntCollector
    from earn_agent.collectors.reddit import RedditCollector
    from earn_agent.collectors.taobao_pdd import TaobaoPddCollector
    from earn_agent.collectors.twitter import TwitterCollector
    from earn_agent.collectors.wechat_index import WechatIndexCollector
    from earn_agent.collectors.xiaohongshu import XiaohongshuCollector

    registry = CollectorRegistry()
    registry.register(HackerNewsCollector())
    registry.register(GitHubTrendingCollector())
    registry.register(GoogleTrendsCollector())
    registry.register(RedditCollector())
    registry.register(ProductHuntCollector())
    registry.register(TwitterCollector())
    registry.register(AmazonCollector())
    registry.register(IndieHackerCollector())
    registry.register(DouyinCollector())
    registry.register(BaiduIndexCollector())
    registry.register(WechatIndexCollector())
    registry.register(XiaohongshuCollector())
    registry.register(TaobaoPddCollector())
    return registry
