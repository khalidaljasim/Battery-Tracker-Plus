"""One reviewed startup for a single entry. No lock operations."""

import asyncio
import secrets
import time
from datetime import UTC, datetime

from .app_profile import profile_settings
from .authorization import VendorAuthorization
from .session import connected

RESPONSE_SECONDS = 5
SEGMENT_DELAY = 0.5


def _profile(manager):
    saved = manager.app_profile_settings
    if not saved:
        raise ValueError("Review and save a local battery profile first")
    # Rebuild from validated selections. Never dispatch stored raw packets.
    result = profile_settings(
        **{key: saved[key] for key in ("nominal_voltage", "battery_type",
                                      "lead_type", "soc_type", "scene")},
        curve=saved.get("stored_curve_v"),
    )
    if result["confirmation_sha256"] != saved.get("confirmation_sha256"):
        raise ValueError("Saved battery profile needs review")
    return result


class ReconnectStopped(RuntimeError):
    """A scoped reconnect stopped before the history request."""


class Startup:
    def __init__(self, manager):
        self.manager = manager
        self.last_session = None
        self._provider: VendorAuthorization | None = None
        self._reconnect_digest = None
        self.review = None

    def bind_vendor(self, provider: VendorAuthorization, *, reconnect_profile_sha256=None):
        """Bind only at runtime. A new binding requires a new user review."""
        if self.manager._closed or self._provider is not None:
            raise RuntimeError("Tracker unavailable or already bound")
        if reconnect_profile_sha256 is not None:
            if (self.manager.lock.locked() or self.manager.crank_profile() != "eligible"
                    or _profile(self.manager)["confirmation_sha256"] != reconnect_profile_sha256):
                raise ValueError("Reconnect requires the approved saved profile")
        self.review = None
        self._reconnect_digest = reconnect_profile_sha256
        self._provider = provider

        def remove():
            if self._provider is provider:
                self.unbind_vendor()

        return remove

    def unbind_vendor(self):
        self.review = None
        self._provider = None
        self._reconnect_digest = None

    def observations(self):
        """Report a branch input separately from the most recent session."""
        record = self.manager.read("version", candidate=True) or {}
        decoded = (record.get("report") or {}).get("decoded") or {}
        flag = "unknown"
        try:
            raw = bytes.fromhex(decoded.get("version_response_raw_hex", ""))
            if len(raw) == 16 and raw.startswith(bytes.fromhex("d15501")):
                flag = "zero" if raw[5] == 0 else "nonzero"
        except (TypeError, ValueError):
            pass
        return {"cached_version_byte_5": flag, "last_session": self.last_session,
                "provider_available": self._provider is not None,
                "reconnect_bound": self._reconnect_digest is not None}

    async def reconnect(self, link):
        """Use the current subscription and version for this saved bike only."""
        trace = link.trace
        digest = self._reconnect_digest
        if digest is None:
            trace["startup"] = "read_only"
            return
        provider = self._provider
        m = self.manager
        trace["stage"] = "startup"
        try:
            profile = _profile(m)
        except (KeyError, TypeError, ValueError):
            profile = None
        if not profile or profile["confirmation_sha256"] != digest or m.crank_profile() != "eligible":
            trace["startup"] = "profile_review_required"
            raise ReconnectStopped(trace["startup"])
        self.review = None
        attempt = m.configuration_attempt = {
            "mode": "reconnect", "started_at": datetime.now(UTC).isoformat(),
            "outcome": "in_progress", "configuration_verified": False,
        }
        await m._save()
        outcome = "interrupted_state_unknown"
        try:
            outcome = await self._submit(link, profile, provider)
        finally:
            link.setup_active = False
            trace["startup"] = attempt["outcome"] = outcome
            if "vendor_check" in attempt:
                trace["vendor_check"] = attempt["vendor_check"]
            await m._save()
        if outcome != "profile_response":
            raise ReconnectStopped(outcome)
        if self._provider is not provider or m._closed or not link.is_connected:
            trace["startup"] = "authorization_lost"
            raise ReconnectStopped(trace["startup"])

    async def request(self, owner, action, mode, token=None):
        m = self.manager
        if not owner or m._closed or mode not in ("clock", "profile"):
            raise ValueError("Invalid tracker setup request")
        if m.lock.locked() or m.charging.active:
            raise RuntimeError("Tracker busy")
        profile = _profile(m) if mode == "profile" else None
        provider = self._provider if profile else None
        identity = (owner, mode, profile and profile["confirmation_sha256"], provider)
        if action == "review" and token is None:
            if profile and m.crank_profile() == "ineligible":
                raise ValueError("Profile does not support cranking")
            available = not profile or self._provider is not None
            key = secrets.token_hex(16) if available else None
            self.review = (identity, key, time.monotonic() + 90) if available else None
            return {
                "token": key, "mode": mode, "can_apply": available,
                "observations": self.observations(),
                "profile": profile and {k: profile[k] for k in (
                    "nominal_voltage", "application_label", "profile_label", "effective_curve_v", "custom_curve_payload_branch"
                )},
                "last_attempt": (m.configuration_attempt or {}).get("outcome"),
            }
        if profile and self._provider is None:
            raise ValueError("No supported authorization provider. No tracker changes.")
        if action != "apply" or not self.review:
            raise ValueError("Review this tracker first")
        expected, key, expires = self.review
        if identity != expected or key != token or time.monotonic() >= expires:
            raise ValueError("Setup review changed or expired")
        self.review = None
        # No await between consuming approval and acquiring the entry lock.
        async with m.lock:
            if m._closed:
                raise RuntimeError("Tracker unloading")
            m.configuration_attempt = {
                "outcome": "in_progress", "mode": mode,
                "started_at": datetime.now(UTC).isoformat(),
                "configuration_verified": False,
            }
            await m._save()
            outcome = "interrupted_state_unknown"
            try:
                async with m.radio_session("history_sync", 1100), connected(m) as link:
                    outcome = await self._submit(link, profile, provider)
                    if outcome == "profile_response":
                        _, _, crank = await m._sync_on_link(link, scheduled=False)
                        outcome = "profile_response_sync_finished"
                        m.configuration_attempt["crank_outcome"] = crank["capture"]["outcome"]
                        m.configuration_attempt["archive"] = crank.get("test_archive_outcome")
                        m.configuration_attempt["live_return"] = m.last_live_return
            except Exception as exc:
                outcome = ("sync_incomplete" if outcome == "profile_response"
                           else "setup_interrupted_state_unknown")
                m.configuration_attempt["error"] = type(exc).__name__
            finally:
                m.configuration_attempt = {**m.configuration_attempt, "outcome": outcome}
                await m._save()
                m.notify()
            return dict(m.configuration_attempt)

    async def _submit(self, link, profile, provider):
        # Android Lo7.run 02eb and Llv1.l. No automatic retries of state changes.
        def current():
            return (provider is not None and self._provider is provider
                    and not self.manager._closed and link.is_connected
                    and provider.address.upper() == link.client.address.upper())

        if profile is not None and not current():
            return "authorization_unavailable"
        if link.trace is not None:
            link.trace["stage"] = "clock"
        await link.send(bytes.fromhex("d15509") + int(time.time()).to_bytes(4, "big"))
        if profile is None:
            return "clock_sent_unverified"
        if not current():
            return "authorization_lost"
        try:
            async with asyncio.timeout(RESPONSE_SECONDS):
                if link.trace is not None:
                    link.trace["stage"] = "vendor_check"
                decision = await provider.check_mac(current=current)
        except TimeoutError:
            decision = "unavailable"
        self.manager.configuration_attempt["vendor_check"] = decision
        if decision != "approved":
            return "authorization_denied" if decision == "denied" else "authorization_unavailable"
        if not current() or link.auth_seen in ("nonzero", "mixed"):
            return "authorization_lost"
        try:
            async with asyncio.timeout(RESPONSE_SECONDS):
                # Start the reply window only after the connected check succeeds.
                if link.trace is not None:
                    link.trace["stage"] = "device_authorization"
                link.auth_status = None
                link.auth_ready.clear()
                link.setup_active = True
                if await provider.authorize_device(link.client, link.version_flag) is not True:
                    return "authorization_denied"
                await link.auth_ready.wait()
        except TimeoutError:
            return "authorization_missing"
        except Exception:
            # Adapter exceptions may include private service or device details.
            return "authorization_unavailable"
        if link.auth_status != 0 or not current():
            return "authorization_denied"
        if link.trace is not None:
            link.trace["stage"] = "profile"
        packets = [bytes.fromhex(value) for value in profile["payload_preview_hex"]]
        if len(packets) == 2:
            await link.send(packets[0])
            await asyncio.sleep(SEGMENT_DELAY)
        if link.auth_status != 0 or not current():
            return "authorization_lost"
        # Only a response after the last segment can release preflight.
        link.profile_ready.clear()
        await link.send(packets[-1])
        try:
            await asyncio.wait_for(link.profile_ready.wait(), RESPONSE_SECONDS)
        except TimeoutError:
            return "profile_response_missing"
        link.setup_active = False
        return "profile_response" if current() and link.auth_status == 0 else "authorization_lost"
