from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import aiosqlite


@dataclass
class MarkSeenParams:
    fingerprint: str
    source: str
    topic: str


@dataclass
class SaveRunParams:
    id: str
    started_at: str
    completed_at: str
    total_collected: int
    total_opportunities: int
    status: str


@dataclass
class SaveOpportunityParams:
    id: str
    run_id: str
    title: str
    category: str
    urgency: str
    score: float
    summary: str
    action_plan: list[Any]
    analyzed_at: str
    trend_data: dict[str, Any]


class SQLiteStore:
    def __init__(self, db_path: str = "earn_agent.db") -> None:
        self._db_path = db_path
        self._conn: aiosqlite.Connection | None = None

    async def initialize(self) -> None:
        self._conn = await aiosqlite.connect(self._db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS fingerprints (
                fingerprint TEXT PRIMARY KEY,
                source TEXT,
                topic TEXT,
                first_seen TEXT,
                last_seen TEXT
            )
            """
        )
        await self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS runs (
                id TEXT PRIMARY KEY,
                started_at TEXT,
                completed_at TEXT,
                total_collected INTEGER,
                total_opportunities INTEGER,
                status TEXT
            )
            """
        )
        await self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS opportunities (
                id TEXT PRIMARY KEY,
                run_id TEXT,
                title TEXT,
                category TEXT,
                urgency TEXT,
                score REAL,
                summary TEXT,
                action_plan TEXT,
                analyzed_at TEXT,
                trend_data TEXT,
                notified INTEGER DEFAULT 0
            )
            """
        )
        await self._conn.commit()

    async def is_duplicate(self, fingerprint: str) -> bool:
        assert self._conn is not None
        async with self._conn.execute(
            "SELECT 1 FROM fingerprints WHERE fingerprint = ?", (fingerprint,)
        ) as cursor:
            row = await cursor.fetchone()
            return row is not None

    async def mark_seen(self, params: MarkSeenParams) -> None:
        assert self._conn is not None
        now = datetime.now(timezone.utc).isoformat()
        await self._conn.execute(
            """
            INSERT INTO fingerprints (fingerprint, source, topic, first_seen, last_seen)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(fingerprint) DO UPDATE SET last_seen = excluded.last_seen
            """,
            (params.fingerprint, params.source, params.topic, now, now),
        )
        await self._conn.commit()

    async def save_run(self, params: SaveRunParams) -> None:
        assert self._conn is not None
        await self._conn.execute(
            """
            INSERT OR REPLACE INTO runs
                (id, started_at, completed_at, total_collected, total_opportunities, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                params.id,
                params.started_at,
                params.completed_at,
                params.total_collected,
                params.total_opportunities,
                params.status,
            ),
        )
        await self._conn.commit()

    async def save_opportunity(self, params: SaveOpportunityParams) -> None:
        assert self._conn is not None
        await self._conn.execute(
            """
            INSERT OR REPLACE INTO opportunities
                (id, run_id, title, category, urgency, score, summary,
                 action_plan, analyzed_at, trend_data, notified)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                params.id,
                params.run_id,
                params.title,
                params.category,
                params.urgency,
                params.score,
                params.summary,
                json.dumps(params.action_plan),
                params.analyzed_at,
                json.dumps(params.trend_data),
            ),
        )
        await self._conn.commit()

    async def get_recent_opportunities(self, limit: int = 20) -> list[dict[str, Any]]:
        assert self._conn is not None
        async with self._conn.execute(
            "SELECT * FROM opportunities ORDER BY analyzed_at DESC LIMIT ?", (limit,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_pending_notifications(self) -> list[dict[str, Any]]:
        assert self._conn is not None
        async with self._conn.execute(
            "SELECT * FROM opportunities WHERE notified = 0 ORDER BY analyzed_at DESC"
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def mark_notified(self, opportunity_id: str) -> None:
        assert self._conn is not None
        await self._conn.execute(
            "UPDATE opportunities SET notified = 1 WHERE id = ?", (opportunity_id,)
        )
        await self._conn.commit()

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None
