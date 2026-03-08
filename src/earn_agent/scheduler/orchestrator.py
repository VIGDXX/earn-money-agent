from __future__ import annotations

import asyncio
import time
import uuid
from datetime import datetime, timezone

from earn_agent.analysis.action_planner import generate_action_plans
from earn_agent.analysis.llm_client import LLMClient
from earn_agent.analysis.opportunity_scorer import score_opportunities
from earn_agent.collectors.base import AbstractCollector
from earn_agent.collectors.registry import CollectorRegistry
from earn_agent.config.settings import Settings
from earn_agent.models.enums import DataSourceType
from earn_agent.models.raw_data import RawDataPoint
from earn_agent.models.report import AnalysisReport, CollectorRunStats
from earn_agent.notifiers.base import NotifierRegistry
from earn_agent.pipeline.aggregator import aggregate
from earn_agent.pipeline.deduplicator import deduplicate
from earn_agent.pipeline.normalizer import normalize_batch
from earn_agent.storage.sqlite_store import SaveOpportunityParams, SaveRunParams, SQLiteStore
from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)


async def _run_collector(collector: AbstractCollector, timeout: int) -> tuple[
    list[RawDataPoint], CollectorRunStats
]:
    start = time.monotonic()
    try:
        raw_data = await asyncio.wait_for(collector.collect(), timeout=timeout)
        duration = time.monotonic() - start
        return raw_data, CollectorRunStats(
            source=collector.source_type,
            success=True,
            items_collected=len(raw_data),
            duration_seconds=round(duration, 2),
        )
    except Exception as exc:
        duration = time.monotonic() - start
        _logger.error(
            "collector_failed",
            collector=collector.name,
            error=str(exc),
        )
        return [], CollectorRunStats(
            source=collector.source_type,
            success=False,
            items_collected=0,
            duration_seconds=round(duration, 2),
            error=str(exc),
        )


async def run_pipeline(
    *,
    settings: Settings,
    collector_registry: CollectorRegistry,
    notifier_registry: NotifierRegistry,
    store: SQLiteStore,
    llm: LLMClient,
) -> AnalysisReport:
    run_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc)
    _logger.info("pipeline_start", run_id=run_id)

    # 1. Collect
    collectors = collector_registry.get_configured(
        enabled_list=settings.collectors.enabled or None
    )
    if not collectors:
        _logger.warning("no_collectors_available")

    tasks = [
        _run_collector(c, settings.collectors.default_timeout) for c in collectors
    ]
    results = await asyncio.gather(*tasks, return_exceptions=False)

    all_raw: list[RawDataPoint] = []
    all_stats: list[CollectorRunStats] = []
    for raw_data, stats in results:
        all_raw.extend(raw_data)
        all_stats.append(stats)

    _logger.info("collection_complete", total_items=len(all_raw))

    # 2. Normalize
    signals = normalize_batch(all_raw)

    # 3. Deduplicate
    unique_signals = await deduplicate(signals, store)

    # 4. Aggregate
    trends = aggregate(unique_signals)
    trends = trends[: settings.analysis.max_trends_per_run]

    # 5. LLM Analysis
    opportunities = []
    if trends:
        try:
            opportunities = await score_opportunities(
                trends=trends,
                llm=llm,
                temperature=settings.analysis.temperature,
                max_tokens=settings.analysis.max_tokens,
            )
            opportunities = [
                o for o in opportunities
                if o.score >= settings.pipeline.min_opportunity_score
            ]
            if opportunities:
                opportunities = await generate_action_plans(
                    opportunities=opportunities,
                    llm=llm,
                    temperature=settings.analysis.temperature,
                    max_tokens=settings.analysis.max_tokens,
                )
        except Exception as exc:
            _logger.error("llm_analysis_failed", error=str(exc))

    # 6. Generate summary
    summary = _build_summary(
        stats=all_stats,
        trend_count=len(trends),
        opportunity_count=len(opportunities),
    )

    report = AnalysisReport(
        id=run_id,
        run_at=started_at,
        collector_stats=all_stats,
        total_trends=len(trends),
        total_opportunities=len(opportunities),
        opportunities=opportunities,
        summary=summary,
    )

    # 7. Persist
    completed_at = datetime.now(timezone.utc)
    await store.save_run(
        SaveRunParams(
            id=run_id,
            started_at=started_at.isoformat(),
            completed_at=completed_at.isoformat(),
            total_collected=len(all_raw),
            total_opportunities=len(opportunities),
            status="completed",
        )
    )
    for opp in opportunities:
        await store.save_opportunity(
            SaveOpportunityParams(
                id=opp.id,
                run_id=run_id,
                title=opp.title,
                category=opp.category.value,
                urgency=opp.urgency.value,
                score=opp.score,
                summary=opp.summary,
                action_plan=[s.model_dump() for s in opp.action_plan.steps],
                analyzed_at=opp.analyzed_at.isoformat(),
                trend_data=opp.trend.model_dump(mode="json"),
            )
        )

    # 8. Notify
    notifiers = notifier_registry.get_configured()
    for notifier in notifiers:
        try:
            await notifier.notify(report)
        except Exception as exc:
            _logger.error("notifier_failed", notifier=notifier.name, error=str(exc))

    _logger.info(
        "pipeline_complete",
        run_id=run_id,
        opportunities=len(opportunities),
        duration=round((completed_at - started_at).total_seconds(), 2),
    )
    return report


def _build_summary(
    *,
    stats: list[CollectorRunStats],
    trend_count: int,
    opportunity_count: int,
) -> str:
    successful = [s for s in stats if s.success]
    failed = [s for s in stats if not s.success]
    sources = ", ".join(s.source.value for s in successful)

    parts = [
        f"本次运行采集了 {len(successful)} 个数据源（{sources}）",
        f"发现 {trend_count} 个趋势信号",
        f"识别出 {opportunity_count} 个商机",
    ]
    if failed:
        failed_names = ", ".join(s.source.value for s in failed)
        parts.append(f"（{len(failed)} 个采集器失败: {failed_names}）")
    return "，".join(parts) + "。"
