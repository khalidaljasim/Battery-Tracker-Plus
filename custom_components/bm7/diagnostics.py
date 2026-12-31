"""Whitelisted local diagnostics, without identifiers, raw captures or free text."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from .advanced_toolkit.sync_diagnostics import saved_replies

if TYPE_CHECKING:
    from . import BM7ConfigEntry


async def async_get_config_entry_diagnostics(hass, entry: BM7ConfigEntry) -> dict:
    c = entry.runtime_data.coordinator
    m = c.advanced_manager
    radio = getattr(c, "radio", {})
    recent = list(m.recent_syncs)
    saved = await asyncio.to_thread(
        saved_replies, m.read("version", candidate=True), m.read("version"), m.read("cranking")
    )
    return {
        "link_diagnostics": {
            key: radio.get(key)
            for key in (
                "ble_state",
                "operation",
                "last_failure_stage",
                "last_failure_reason",
                "last_failure_at",
                "poll_errors",
                "scanner_fallback",
                "recovered_at",
                "advertisement_at",
                "advertisement_rssi",
                "next_poll_seconds",
            )
        },
        "last_crank": {
            key: radio.get("crank_" + key)
            for key in ("result", "capture", "frames", "header", "archive", "profile")
        },
        "polling": c.poll_stats.diagnostics(),
        "last_update_success": c.last_update_success,
        "last_exception": type(c.last_exception).__name__ if c.last_exception else None,
        "update_interval_seconds": c.update_interval.total_seconds(),
        "retained_reply_replay": saved,
        "recent_syncs_since_load": recent,
        "tracker_startup": m.startup.observations(),
        "firmware_candidate_present": bool(m.read("version", candidate=True)),
        "firmware_requires_review": m.version_legacy_review is not None,
        "configuration_requires_review": (m.configuration_attempt or {}).get("outcome")
        == "interrupted_state_unknown",
        "profile_requires_review": m.app_profile_legacy_review is not None,
        "history_records": len(m.history_candidate),
        "pending_captures": len(m.pending_history),
        "history_schedule": m.history_schedule_status(),
        "test_records": len(m.test_archive),
        "archive_requires_review": bool(m.test_archive_error),
        "soc_alarms": m.alarm_settings["enabled"],
        "daily_updates": m.notification_settings["daily_enabled"],
        "abnormal_cranking": m.notification_settings["abnormal_enabled"],
        "persistent_alerts": m.persistent_alerts,
        "last_delivery": m.last_alert_delivery,
        "hardware_validated": False,
    }


async def async_get_device_diagnostics(hass, entry: BM7ConfigEntry, device) -> dict:
    return await async_get_config_entry_diagnostics(hass, entry)
