from __future__ import annotations

from earn_agent.collectors.base import AbstractCollector
from earn_agent.models.enums import DataSourceType
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)


class WechatIndexCollector(AbstractCollector):

    @property
    def source_type(self) -> DataSourceType:
        return DataSourceType.WECHAT_INDEX

    @property
    def name(self) -> str:
        return "wechat_index"

    def is_configured(self) -> bool:
        return False

    async def collect(self) -> list[RawDataPoint]:
        _logger.warning("wechat_index_not_implemented")
        return []
