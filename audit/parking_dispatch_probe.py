"""Check expiry delivery and previously persisted advance reminders offline."""

import asyncio
import sys
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(sys.argv[1]) / "custom_components/bm7"))
from advanced_toolkit import manager, parking


async def scenario(lead=0, late=False, sink=True):
    timer = parking.create_timer(10, 1000)
    if lead:
        timer.update(minutes=1440, ends_epoch=87400, reminder_epoch=86800)
    assert parking.restore_timer(timer) == timer
    assert parking.status(timer, 1000)["reminder_lead_seconds"] == lead
    assert (
        parking.restore_timer({**timer, "reminder_epoch": timer["ends_epoch"] - 300})
        is None
    )
    now = timer["ends_epoch"] + 1 if late else timer["reminder_epoch"] - 1
    seen = []
    store = AsyncMock()
    connect = AsyncMock()

    def dispatch(event):
        assert (
            store.async_save.await_args.args[0]["parking_timer"]["reminder_state"]
            == "dispatched"
        )
        seen.append((now, event))

    m = manager.AdvancedManager(
        asyncio.Lock(), connect, store, notification_sink=dispatch if sink else None
    )
    m.parking_timer = dict(timer)

    async def advance(seconds):
        nonlocal now
        assert seconds > 0
        now += seconds + 0.01

    with (
        patch.object(manager, "datetime") as clock,
        patch.object(manager.asyncio, "sleep", advance),
    ):
        clock.now.side_effect = lambda zone: datetime.fromtimestamp(now, UTC)
        m.restore_parking_timer()
        await asyncio.wait_for(m._parking_task, 2)
        m.restore_parking_timer()
        assert m._parking_task is None
    assert m.parking_timer["state"] == "expired"
    if sink and not late:
        assert len(seen) == 1
        stamp, event = seen[0]
        assert 0 <= stamp - timer["reminder_epoch"] < 0.1
        assert event["reminder_lead_seconds"] == lead
        assert m.parking_timer["reminder_state"] == "dispatched"
    else:
        assert not seen and m.parking_timer["reminder_state"] == "missed"
    connect.assert_not_called()


async def run():
    for lead in (0, 600):
        await scenario(lead)
        await scenario(lead, late=True)
        await scenario(lead, sink=False)
    print(
        "Expiry and legacy advance delivery, missed restores and unavailable sinks passed"
    )


asyncio.run(run())
