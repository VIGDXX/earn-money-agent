from __future__ import annotations

import asyncio

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from earn_agent.analysis.llm_client import LLMClient
from earn_agent.collectors.registry import build_registry
from earn_agent.config.settings import Settings
from earn_agent.notifiers.base import NotifierRegistry
from earn_agent.notifiers.feishu.bitable import FeishuBitableNotifier
from earn_agent.notifiers.feishu.bot import FeishuBotNotifier
from earn_agent.scheduler.orchestrator import run_pipeline
from earn_agent.storage.sqlite_store import SQLiteStore
from earn_agent.utils.logging import get_logger, setup_logging

_logger = get_logger(__name__)


def _build_notifier_registry(settings: Settings) -> NotifierRegistry:
    registry = NotifierRegistry()
    registry.register(FeishuBotNotifier(settings=settings.feishu))
    registry.register(FeishuBitableNotifier(settings=settings.feishu))
    return registry


async def run_once() -> None:
    setup_logging(debug=True)
    settings = Settings.load()
    store = SQLiteStore()
    await store.initialize()

    llm = LLMClient(settings.ark)
    collector_registry = build_registry()
    notifier_registry = _build_notifier_registry(settings)

    try:
        report = await run_pipeline(
            settings=settings,
            collector_registry=collector_registry,
            notifier_registry=notifier_registry,
            store=store,
            llm=llm,
        )
        _logger.info(
            "run_once_complete",
            opportunities=report.total_opportunities,
            trends=report.total_trends,
        )
    finally:
        await llm.close()
        await store.close()


async def run_scheduled() -> None:
    setup_logging(debug=False)
    settings = Settings.load()
    store = SQLiteStore()
    await store.initialize()

    llm = LLMClient(settings.ark)
    collector_registry = build_registry()
    notifier_registry = _build_notifier_registry(settings)

    cron_parts = settings.schedule.cron.split()
    trigger = CronTrigger(
        minute=cron_parts[0] if len(cron_parts) > 0 else "*",
        hour=cron_parts[1] if len(cron_parts) > 1 else "*",
        day=cron_parts[2] if len(cron_parts) > 2 else "*",
        month=cron_parts[3] if len(cron_parts) > 3 else "*",
        day_of_week=cron_parts[4] if len(cron_parts) > 4 else "*",
        timezone=settings.schedule.timezone,
    )

    async def job() -> None:
        try:
            await run_pipeline(
                settings=settings,
                collector_registry=collector_registry,
                notifier_registry=notifier_registry,
                store=store,
                llm=llm,
            )
        except Exception as exc:
            _logger.error("scheduled_run_failed", error=str(exc))

    scheduler = AsyncIOScheduler()
    scheduler.add_job(job, trigger)

    _logger.info(
        "scheduler_starting",
        cron=settings.schedule.cron,
        timezone=settings.schedule.timezone,
    )

    scheduler.start()
    try:
        await asyncio.Event().wait()
    except (KeyboardInterrupt, SystemExit):
        _logger.info("scheduler_stopping")
    finally:
        scheduler.shutdown()
        await llm.close()
        await store.close()
