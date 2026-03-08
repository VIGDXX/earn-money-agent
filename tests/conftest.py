from __future__ import annotations

import pytest_asyncio

from earn_agent.storage.sqlite_store import SQLiteStore


@pytest_asyncio.fixture
async def store(tmp_path):
    db_path = str(tmp_path / "test.db")
    s = SQLiteStore(db_path=db_path)
    await s.initialize()
    yield s
    await s.close()
