from __future__ import annotations

from earn_agent.models.trend import TrendSignal
from earn_agent.storage.sqlite_store import MarkSeenParams, SQLiteStore
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)


async def deduplicate(
    signals: list[TrendSignal], store: SQLiteStore
) -> list[TrendSignal]:
    unique: list[TrendSignal] = []
    for sig in signals:
        if await store.is_duplicate(sig.fingerprint):
            continue
        await store.mark_seen(
            MarkSeenParams(
                fingerprint=sig.fingerprint,
                source=sig.source.value,
                topic=sig.topic,
            )
        )
        unique.append(sig)

    _logger.info(
        "deduplication_complete",
        input=len(signals),
        unique=len(unique),
        duplicates=len(signals) - len(unique),
    )
    return unique
