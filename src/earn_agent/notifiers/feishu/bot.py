from __future__ import annotations

import hashlib
import hmac
import time
from base64 import b64encode

import httpx

from earn_agent.config.settings import FeishuSettings
from earn_agent.models.report import AnalysisReport
from earn_agent.notifiers.base import AbstractNotifier
from earn_agent.notifiers.feishu.formatters import format_report_card
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)


class FeishuBotNotifier(AbstractNotifier):
    def __init__(self, settings: FeishuSettings) -> None:
        self._webhook_url = settings.bot_webhook_url
        self._secret = settings.bot_webhook_secret

    @property
    def name(self) -> str:
        return "feishu_bot"

    @property
    def notifier_type(self) -> str:
        return "feishu"

    def is_configured(self) -> bool:
        return bool(self._webhook_url)

    def _sign(self) -> dict[str, str]:
        if not self._secret:
            return {}
        timestamp = str(int(time.time()))
        string_to_sign = f"{timestamp}\n{self._secret}"
        hmac_code = hmac.new(
            string_to_sign.encode("utf-8"), digestmod=hashlib.sha256
        ).digest()
        sign = b64encode(hmac_code).decode("utf-8")
        return {"timestamp": timestamp, "sign": sign}

    async def notify(self, report: AnalysisReport) -> None:
        if not report.opportunities:
            _logger.info("feishu_bot_skip_empty_report")
            return

        payload = format_report_card(report)
        sign_data = self._sign()
        if sign_data:
            payload.update(sign_data)

        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
            resp = await client.post(self._webhook_url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            if data.get("code") != 0:
                _logger.error("feishu_bot_send_failed", response=data)
            else:
                _logger.info("feishu_bot_sent", opportunities=len(report.opportunities))
