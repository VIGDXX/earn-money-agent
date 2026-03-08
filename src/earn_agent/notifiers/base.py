from __future__ import annotations

from abc import ABC, abstractmethod

from earn_agent.models.report import AnalysisReport
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)


class AbstractNotifier(ABC):

    @property
    @abstractmethod
    def name(self) -> str: ...

    @property
    @abstractmethod
    def notifier_type(self) -> str: ...

    @abstractmethod
    async def notify(self, report: AnalysisReport) -> None: ...

    @abstractmethod
    def is_configured(self) -> bool: ...


class NotifierRegistry:
    def __init__(self) -> None:
        self._notifiers: list[AbstractNotifier] = []

    def register(self, notifier: AbstractNotifier) -> None:
        self._notifiers.append(notifier)

    def get_configured(self) -> list[AbstractNotifier]:
        result: list[AbstractNotifier] = []
        for n in self._notifiers:
            if n.is_configured():
                result.append(n)
            else:
                _logger.info("notifier_skipped_not_configured", notifier=n.name)
        return result


def build_notifier_registry() -> NotifierRegistry:
    from earn_agent.config.settings import Settings
    from earn_agent.notifiers.feishu.bitable import FeishuBitableNotifier
    from earn_agent.notifiers.feishu.bot import FeishuBotNotifier

    settings = Settings.load()
    registry = NotifierRegistry()
    registry.register(FeishuBotNotifier(settings=settings.feishu))
    registry.register(FeishuBitableNotifier(settings=settings.feishu))
    return registry
