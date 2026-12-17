"""Exercise duration-only legacy rows and complete journeys in the same capture."""

import asyncio
import sys
from copy import deepcopy
from pathlib import Path
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(sys.argv[1]) / "custom_components/bm7"))
from advanced_toolkit.manager import AdvancedManager


async def run():
    connect = AsyncMock()
    store = AsyncMock()
    m = AdvancedManager(asyncio.Lock(), connect, store)
    trips = [
        {"duration_seconds": 120},
        {"duration_seconds": 60, "start": "a"},
        {"duration_seconds": 180, "start": "a", "end": "b"},
    ]
    before = deepcopy(trips)
    m.last_candidate["history"] = {
        "report": {"decoded": {"anchor_source": "caller_supplied", "trips": trips}}
    }
    m.app_trip_metadata = {"a/b": {"purpose": "test"}, None: {"purpose": "wrong"}}
    result = await m.journey_summary()
    assert result["journey_count_candidate"] == 3
    assert result["total_duration_seconds_candidate"] == 360
    for row in result["journeys"][:2]:
        assert row["journey_id"] is None and row["metadata"] is None
    last = result["journeys"][2]
    assert last["journey_id"] == "a/b" and last["metadata"] == {"purpose": "test"}
    assert trips == before
    connect.assert_not_called()
    store.async_save.assert_not_called()
    print("Legacy duration rows and complete journey metadata passed")


asyncio.run(run())
