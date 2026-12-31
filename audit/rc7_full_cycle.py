"""Offline maximum-size mode 1 fixture. No physical client or HA entry."""
import asyncio
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from test_rc7_sync import Link, POSITIVE, CRANK, NOW, sync


async def check():
    # Only this in-memory Link gets the full-size planning policy.
    link = Link(POSITIVE, CRANK)
    m = link.manager
    link.followup = ("d15505ca80", *("50032140" * 4 for _ in range(12960)), "fffefe")

    async def one_cycle():
        await m._history_tick(NOW, NOW)

    def full_plan(record):
        return sync.after_preflight(record["capture"]["advertised_count_candidate"],
                                    NOW, None, cap=51840)

    with patch.object(m, "_plan_after_preflight", full_plan), patch.object(m, "_history_loop", one_cycle):
        await m.start_history_schedule(enable=True, persist=True, rolling=True)
        await asyncio.wait_for(m._history_task, 100)
    assert link.commands == [10, 51840, "crank"], link.commands
    assert link.trace.count("open") == link.trace.count("close") == 1
    assert not m.lock.locked()
    item, = m.pending_history.values()
    assert item["eligible"] and len(item["capture"]["frames_hex"]) == 12962
    assert not m.history_candidate
    assert len(m.test_archive) == 1
    assert m.latest["cranking"]["test_archive_outcome"] == "archived_candidate"
    print("PASS offline policy override: 10 → 51840 → crank, one simulated connection, one archived candidate")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    asyncio.run(check())
