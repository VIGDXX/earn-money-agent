from __future__ import annotations

from earn_agent.models.report import AnalysisReport
from earn_agent.notifiers.base import AbstractNotifier


class TelegramBotNotifier(AbstractNotifier):

    @property
    def name(self) -> str:
        return "telegram_bot"

    @property
    def notifier_type(self) -> str:
        return "telegram"

    def is_configured(self) -> bool:
        return False

    async def notify(self, report: AnalysisReport) -> None:
        raise NotImplementedError("Telegram notifier not yet implemented")
