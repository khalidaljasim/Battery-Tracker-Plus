"""Interleave two offline managers past the real rolling-inbox limit."""
import asyncio
import json
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from test_rc7_sync import Link, POSITIVE, CRANK, NOW
from advanced_toolkit.manager import MAX_ROLLING


async def run(link, charge, failure_at):
    m = link.manager
    serialized = None

    async def save(snapshot):
        nonlocal serialized
        serialized = json.dumps(snapshot)

    async def ticks():
        for cycle in range(MAX_ROLLING + 4):
            link.fail = "write" if cycle == failure_at else None
            link.followup = POSITIVE + ((charge,) if cycle == 0 else ())
            await m._history_tick(NOW, NOW)
            assert not m.lock.locked()
            if cycle == failure_at:
                assert m.history_schedule_status()["last_scheduled_crank"] == "history_not_clean_skipped"
            await asyncio.sleep(0)

    with patch.object(m, "_history_loop", ticks), patch.object(m.storage, "async_save", save):
        await m.start_history_schedule(enable=True, persist=True, rolling=True)
        await m._history_task
    assert len(m.pending_history) == MAX_ROLLING
    assert link.commands.count("crank") == MAX_ROLLING + 4 - int(failure_at is not None)
    assert link.trace.count("open") == link.trace.count("close") == MAX_ROLLING + 4
    restored = Link(POSITIVE).manager
    restored.storage.async_load.return_value = json.loads(serialized)
    await restored.load()
    assert len(restored.pending_history) == MAX_ROLLING
    assert not restored.history_candidate
    assert restored.test_archive == m.test_archive
    return {row["kind"]: row["decoded"] for row in restored.test_archive.values()}


async def check():
    a, b = await asyncio.gather(
        run(Link(POSITIVE, CRANK), "d155040301056705460003", 73),
        run(Link(POSITIVE), "d15504030205f0062c002a", None),
    )
    assert a["charging_stage_3"]["ripple_mv"] == 3
    assert b["charging_stage_3"]["ripple_mv"] == 42
    assert len(a) == 2 and len(b) == 1 and "cranking" in a
    print("PASS two managers, 100 ticks each, one failed write, independent recovery, 96 snapshots each after JSON restore")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    asyncio.run(check())
