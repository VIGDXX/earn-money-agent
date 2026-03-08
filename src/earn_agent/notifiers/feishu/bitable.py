from __future__ import annotations

import httpx

from earn_agent.config.settings import FeishuSettings
from earn_agent.models.report import AnalysisReport
from earn_agent.notifiers.base import AbstractNotifier
from earn_agent.notifiers.feishu.formatters import format_opportunity_bitable_row
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)

_TOKEN_URL = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
_BITABLE_RECORD_URL = (
    "https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records"
)


class FeishuBitableNotifier(AbstractNotifier):
    def __init__(self, settings: FeishuSettings) -> None:
        self._app_id = settings.app_id
        self._app_secret = settings.app_secret
        self._app_token = settings.bitable_app_token
        self._table_id = settings.bitable_table_id

    @property
    def name(self) -> str:
        return "feishu_bitable"

    @property
    def notifier_type(self) -> str:
        return "feishu"

    def is_configured(self) -> bool:
        return bool(self._app_id and self._app_secret and self._app_token and self._table_id)

    async def _get_tenant_token(self, client: httpx.AsyncClient) -> str:
        resp = await client.post(
            _TOKEN_URL,
            json={"app_id": self._app_id, "app_secret": self._app_secret},
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("tenant_access_token", "")

    async def notify(self, report: AnalysisReport) -> None:
        if not report.opportunities:
            _logger.info("feishu_bitable_skip_empty_report")
            return

        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
            token = await self._get_tenant_token(client)
            if not token:
                _logger.error("feishu_bitable_token_failed")
                return

            url = _BITABLE_RECORD_URL.format(
                app_token=self._app_token, table_id=self._table_id
            )
            headers = {"Authorization": f"Bearer {token}"}

            for opp in report.opportunities:
                row = format_opportunity_bitable_row(
                    opportunity=opp, run_id=report.id
                )
                try:
                    resp = await client.post(url, json=row, headers=headers)
                    resp.raise_for_status()
                    _logger.debug("bitable_record_created", title=opp.title)
                except Exception:
                    _logger.warning("bitable_record_failed", title=opp.title)

        _logger.info("feishu_bitable_sent", records=len(report.opportunities))
