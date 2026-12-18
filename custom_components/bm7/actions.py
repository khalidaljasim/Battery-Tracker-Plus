"""Explicit local actions for an authenticated administrator and one entry."""

from datetime import datetime
from zoneinfo import ZoneInfoNotFoundError

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN


async def _manager(hass, call):
    user_id = call.context.user_id
    user = await hass.auth.async_get_user(user_id) if user_id else None
    if user is None or not user.is_admin:
        raise HomeAssistantError("Select this action as an administrator")
    entry = hass.config_entries.async_get_entry(call.data["entry_id"])
    if not entry or entry.domain != DOMAIN or entry.state != ConfigEntryState.LOADED:
        raise HomeAssistantError("Select a loaded battery tracker")
    manager = entry.runtime_data.coordinator.advanced_manager
    if manager._closed:
        raise HomeAssistantError("Tracker is unloading")
    return manager


async def _read(manager, options, zone):
    kind = options["kind"]
    if kind == "history":
        count = options.get("records", 10)
    else:
        count = None
    record = await manager.run(kind, enable=True, history_records=count)
    data = record["capture"]
    return {
        "outcome": data["outcome"],
        "received_at": record["received_at"],
        "pending_id": record.get("pending_id"),
        "archive": record.get("test_archive_outcome"),
        "error": record.get("session_error")
        or record.get("decode_error")
        or data.get("transport_error")
        or data.get("notification_cleanup_error"),
        "invalid_frames": data.get("invalid_frames", 0),
        "hardware_validated": False,
    }


async def _pending(manager, options, zone):
    return {
        "pending": [
            {
                "pending_id": key,
                "received_at": row["received_at"],
                "can_anchor": row["eligible"],
                "outcome": row["capture"]["outcome"],
                "advertised_count": row["capture"].get("advertised_count"),
            }
            for key, row in manager.pending_history.items()
        ],
        "progress": dict(manager.history_progress),
        "schedule": manager.history_schedule_status(),
    }


async def _review(manager, options, zone):
    key = options["pending_id"]
    action = options["action"]
    if action == "discard":
        await manager.discard_history_capture(key)
        return {"discarded_pending_id": key}
    if not options.get("anchor") or not options.get("reference_source"):
        raise ValueError(
            "Provide the newest eligible sample time and independent source"
        )
    return await manager.reconcile_history(
        datetime.fromisoformat(options["anchor"]),
        pending_id=key,
        reference_source=options["reference_source"],
        commit=action == "import",
        nominal_voltage=options.get("nominal_voltage"),
        battery_type=options.get("battery_type"),
        profile_source=options.get("profile_source"),
    )


async def _calendar(manager, options, zone):
    return await manager.read_history_view(timezone_name=zone, **options)


async def _events(manager, options, zone):
    result = await manager.read_test_archive(**options)
    if "record" in result:
        result["record"].pop("capture", None)
    return result


async def _schedule(manager, options, zone):
    if options["enabled"]:
        return await manager.start_history_schedule(
            enable=True, persist=True, interval_seconds=options["interval_seconds"]
        )
    return await manager.stop_history_schedule()


async def _charge(manager, options, zone):
    return await manager.import_charge(
        options["encrypted_frame"], options["received_at"]
    )


ACTIONS = {
    "read_tracker": (
        _read,
        {
            vol.Required("kind"): vol.In(("history", "cranking", "version")),
            vol.Optional("records"): vol.All(
                vol.Coerce(int), vol.Range(min=1, max=51840)
            ),
        },
    ),
    "pending_history": (_pending, {}),
    "review_history": (
        _review,
        {
            vol.Required("pending_id"): str,
            vol.Required("action"): vol.In(("preview", "import", "discard")),
            vol.Optional("anchor"): str,
            vol.Optional("reference_source"): str,
            vol.Optional("nominal_voltage"): vol.All(
                vol.Coerce(int), vol.In((6, 12, 24))
            ),
            vol.Optional("battery_type"): vol.All(vol.Coerce(int), vol.In((1, 2))),
            vol.Optional("profile_source"): str,
        },
    ),
    "history_calendar": (
        _calendar,
        {
            vol.Required("month"): str,
            vol.Optional("day"): str,
            vol.Optional("series"): vol.In(("voltage", "temperature", "soc")),
            vol.Optional("before"): str,
        },
    ),
    "test_history": (
        _events,
        {
            vol.Optional("kind"): vol.In(("cranking", "charging_stage_3")),
            vol.Optional("record_id"): str,
            vol.Optional("offset"): vol.All(vol.Coerce(int), vol.Range(min=0, max=256)),
            vol.Optional("revision"): str,
        },
    ),
    "history_schedule": (
        _schedule,
        {
            vol.Required("enabled"): bool,
            vol.Optional("interval_seconds", default=900): vol.All(
                vol.Coerce(int), vol.Range(min=900, max=86400)
            ),
        },
    ),
    "import_charge": (
        _charge,
        {
            vol.Required("encrypted_frame"): vol.All(
                str, vol.Match(r"^[0-9a-fA-F]{32}\Z")
            ),
            vol.Required("received_at"): str,
        },
    ),
}


def register_actions(hass):
    async def handle(call):
        manager = await _manager(hass, call)
        options = dict(call.data)
        options.pop("entry_id")
        try:
            return await ACTIONS[call.service][0](
                manager, options, hass.config.time_zone
            )
        except (ValueError, OverflowError, RuntimeError, ZoneInfoNotFoundError) as exc:
            raise HomeAssistantError(str(exc)) from exc

    for name, (_, fields) in ACTIONS.items():
        schema = vol.Schema({vol.Required("entry_id"): cv.string, **fields})
        hass.services.async_register(
            DOMAIN, name, handle, schema=schema, supports_response=SupportsResponse.ONLY
        )
