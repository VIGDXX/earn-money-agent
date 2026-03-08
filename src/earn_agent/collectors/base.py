from __future__ import annotations

from abc import ABC, abstractmethod

from earn_agent.models.enums import DataSourceType
from earn_agent.models.raw_data import RawDataPoint


class AbstractCollector(ABC):

    @property
    @abstractmethod
    def source_type(self) -> DataSourceType: ...

    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    async def collect(self) -> list[RawDataPoint]: ...

    @abstractmethod
    def is_configured(self) -> bool: ...
