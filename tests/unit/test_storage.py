import pytest

from earn_agent.storage.sqlite_store import (
    MarkSeenParams,
    SaveOpportunityParams,
    SaveRunParams,
)


@pytest.mark.asyncio
async def test_is_duplicate_returns_false_for_new(store):
    assert not await store.is_duplicate("new_fingerprint")


@pytest.mark.asyncio
async def test_mark_seen_then_duplicate(store):
    params = MarkSeenParams(fingerprint="fp1", source="hacker_news", topic="AI")
    await store.mark_seen(params)
    assert await store.is_duplicate("fp1")


@pytest.mark.asyncio
async def test_save_and_get_run(store):
    params = SaveRunParams(
        id="run1",
        started_at="2024-01-01T00:00:00",
        completed_at="2024-01-01T00:01:00",
        total_collected=10,
        total_opportunities=3,
        status="completed",
    )
    await store.save_run(params)


@pytest.mark.asyncio
async def test_save_and_get_opportunity(store):
    await store.save_opportunity(
        SaveOpportunityParams(
            id="opp1",
            run_id="run1",
            title="Test Opportunity",
            category="ai_application",
            urgency="this_week",
            score=0.85,
            summary="A great opportunity",
            action_plan=[{"step": 1, "action": "Do it"}],
            analyzed_at="2024-01-01T00:00:00",
            trend_data={"topic": "AI"},
        )
    )
    results = await store.get_recent_opportunities(limit=10)
    assert len(results) == 1
    assert results[0]["title"] == "Test Opportunity"


@pytest.mark.asyncio
async def test_pending_notifications(store):
    await store.save_opportunity(
        SaveOpportunityParams(
            id="opp2",
            run_id="run1",
            title="Pending",
            category="saas_tool",
            urgency="immediate",
            score=0.9,
            summary="Needs notification",
            action_plan=[],
            analyzed_at="2024-01-01T00:00:00",
            trend_data={},
        )
    )
    pending = await store.get_pending_notifications()
    assert len(pending) == 1

    await store.mark_notified("opp2")
    pending = await store.get_pending_notifications()
    assert len(pending) == 0
