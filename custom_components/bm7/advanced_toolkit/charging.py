"""User-driven, entry-scoped charging. Android build 29, audit/WORKFLOWS.md."""

import asyncio
import secrets

from .capture import REQUESTS
from .result_archive import capacity
from .session import connected

STEP_SECONDS = 6
IDLE_SECONDS = 120
FINAL_GRACE = 10


class Charging:
    """Keep one connection across three explicit taps. No automatic stage sends."""

    def __init__(self, manager):
        self.manager = manager
        self.task = None
        self.owner = None
        self.token = None
        self.step = 0
        self.ready_at = 0
        self.deadline = 0
        self.pending = None
        self.command = asyncio.Event()

    @property
    def active(self):
        return self.task is not None and not self.task.done()

    async def close(self):
        if self.active:
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
        self._resolve(error="Charging session closed")

    def _resolve(self, result=None, *, error=None):
        pending, self.pending = self.pending, None
        if pending and not pending.done():
            if error:
                pending.set_exception(RuntimeError(error))
            else:
                pending.set_result(result)

    async def request(self, owner, action, token=None):
        m = self.manager
        loop = asyncio.get_running_loop()
        if not owner or m._closed:
            raise RuntimeError("Tracker unavailable")
        if action == "connect":
            if self.active or m.lock.locked() or token is not None:
                raise RuntimeError("Tracker busy")
            if m.crank_profile() == "ineligible":
                raise ValueError("Battery profile does not support this test")
            if m.test_archive_error or not capacity(m.test_archive)["can_capture"]:
                raise RuntimeError("Review the test archive before starting")
            self.token = secrets.token_hex(16)
            self.owner = owner
            self.step = 0
            self.ready_at = 0
            self.command.clear()
            reply = self.pending = loop.create_future()
            self.task = loop.create_task(self._run())
        else:
            if not self.active or self.owner != owner or token != self.token:
                raise RuntimeError("Charging session expired or belongs to another view")
            if action == "stop":
                await self.close()
                return {"state": "closed"}
            if (self.pending is not None or not 1 <= self.step <= 3
                    or action != f"step_{self.step}" or loop.time() < self.ready_at):
                raise RuntimeError("Wait for the current charging step")
            reply = self.pending = loop.create_future()
            self.command.set()
        try:
            return await reply
        except asyncio.CancelledError:
            await self.close()
            raise

    async def _run(self):
        m = self.manager
        loop = asyncio.get_running_loop()
        outcome = None
        try:
            async with m.lock, m.radio_session("charging", 480), connected(m) as link:
                for step in (1, 2, 3):
                    self.step = step
                    self.deadline = loop.time() + IDLE_SECONDS
                    self._resolve({"state": "ready", "token": self.token, "next_stage": step})
                    async with asyncio.timeout(IDLE_SECONDS):
                        while not self.command.is_set():
                            if not link.is_connected or m._closed:
                                raise ConnectionError
                            try:
                                await asyncio.wait_for(self.command.wait(), 0.5)
                            except TimeoutError:
                                continue
                    self.command.clear()
                    if m._closed:
                        raise ConnectionError
                    if step == 3:
                        # A final seen earlier is independent of this tap.
                        if link.finals:
                            early, link.finals = link.finals, {}
                            await m.receive_charge_locked(early)
                        # Finals arriving while earlier evidence is saved
                        # cannot answer a command that has not been issued.
                        if link.finals:
                            raise RuntimeError("Unexpected final before ripple stage")
                        link.final_ready.clear()
                        link.guided_final = True
                    self.ready_at = loop.time() + STEP_SECONDS
                    await link.send(REQUESTS[f"charging_stage_{step}"])
                self.step = 4
                self.deadline = loop.time() + STEP_SECONDS + FINAL_GRACE
                try:
                    await asyncio.wait_for(link.final_ready.wait(), STEP_SECONDS + FINAL_GRACE)
                except TimeoutError:
                    pass
                await asyncio.sleep(max(0, self.ready_at - loop.time()))
                outcome = link.finals
            self._resolve({"state": m.last_passive_charge if outcome else "no_final",
                           "hardware_validated": False})
        except Exception as exc:
            self._resolve(error=f"Charging session ended ({type(exc).__name__}). Check saved results.")
        finally:
            self._resolve(error="Charging session closed")
            self.deadline = 0
            self.token = self.owner = None
            self.step = 0
