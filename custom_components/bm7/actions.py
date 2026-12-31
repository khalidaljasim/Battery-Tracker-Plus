"""Explicit local actions for an authenticated administrator and one entry."""

import asyncio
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
    if manager.lock.locked():
        raise HomeAssistantError("Tracker busy. Check status before requesting again.")
    try:
        if options.get("synchronize", kind == "cranking"):
            if kind != "cranking" or "records" in options:
                raise ValueError("Synchronization is for stored cranking results")
            async with asyncio.timeout(1110):
                record = await manager.synchronize_crank()
        else:
            async with asyncio.timeout(115):
                record = await manager.run(kind, enable=True, history_records=count)
    except TimeoutError as exc:
        raise HomeAssistantError("Tracker request timed out. Check stored results.") from exc
    data = record["capture"]
    result = {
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
    if kind == "cranking":
        result["live_return_error"] = record.get("live_return_error")
        result["frames"] = len(data.get("frames_hex", []))
        result["header_seen"] = (data.get("candidate_payload_hex") or "").lower().startswith("d15503")
    return result


async def _pending(manager, options, zone):
    snapshot = list(manager.pending_history.items())
    return {
        "pending": await asyncio.to_thread(
            lambda: [manager.pending_summary(k, row) for k, row in snapshot]
        ),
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
        commit=action in ("import", "import_samples"),
        samples_only=action == "import_samples",
        nominal_voltage=options.get("nominal_voltage"),
        battery_type=options.get("battery_type"),
        profile_source=options.get("profile_source"),
    )


async def _calendar(manager, options, zone):
    return await manager.read_history_view(timezone_name=zone, **options)


async def _events(manager, options, zone):
    from .advanced_toolkit.history_view import historical_context
    from .advanced_toolkit.presentation import assessment, event_display

    context = historical_context(
        options.pop("nominal_voltage", None),
        options.pop("battery_type", None),
        options.pop("profile_source", None),
    )
    if context and not options.get("record_id"):
        raise ValueError("Select one event for profile review")
    result = await manager.read_test_archive(**options)
    if context:
        row = result["record"]
        if row.get("profile_context") is not None:
            raise ValueError("This event already has a profile snapshot")
        # This comparison belongs to the response only. Preserve the original
        # event and never attribute the current tracker profile retroactively.
        row["review_context"] = context
        field = "crank" if row["kind"] == "cranking" else "charging"
        row["assessment"] = assessment(
            context["nominal_voltage"],
            context["battery_type"],
            **{field: row["decoded"]},
        )
    if "record" in result:
        result["record"].pop("capture", None)
        result["record"]["display"] = event_display(result["record"])
    else:
        if options.get("kind") == "cranking":
            result["schedule"] = manager.history_schedule_status()
        for row in result["records"]:
            row["display"] = event_display(row)
    return result


async def _schedule(manager, options, zone):
    if options["enabled"]:
        return await manager.start_history_schedule(
            enable=True, persist=True, interval_seconds=options["interval_seconds"],
            rolling=options.get("automatic_sync", False),
        )
    return await manager.stop_history_schedule()


async def _charge(manager, options, zone):
    return await manager.import_charge(
        options["encrypted_frame"], options["received_at"]
    )


def _choice(*values):
    """Allow HA selector strings and exact integer values without truncation."""

    def validate(value):
        if type(value) is str and value in {str(v) for v in values}:
            return int(value)
        if type(value) is int and value in values:
            return value
        raise vol.Invalid("Choose a listed value")

    return validate


async def _guided(manager, options, zone):
    return await manager.charging.request(
        options["_owner"], options["action"], options.get("token")
    )


async def _setup_tracker(manager, options, zone):
    return await manager.startup.request(
        options["_owner"], options["action"], options["mode"], options.get("token")
    )


ACTIONS = {
    "tracker_setup": (
        _setup_tracker,
        {
            vol.Required("action"): vol.In(("review", "apply")),
            vol.Required("mode"): vol.In(("clock", "profile")),
            vol.Optional("token"): vol.All(str, vol.Match(r"^[a-f0-9]{32}\Z")),
        },
    ),
    "charging_test": (
        _guided,
        {
            vol.Required("action"): vol.In(("connect", "step_1", "step_2", "step_3", "stop")),
            vol.Optional("token"): vol.All(str, vol.Match(r"^[a-f0-9]{32}\Z")),
        },
    ),
    "read_tracker": (
        _read,
        {
            vol.Required("kind"): vol.In(("history", "cranking", "version")),
            vol.Optional("synchronize"): bool,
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
            vol.Required("action"): vol.In(
                ("preview", "import", "import_samples", "discard")
            ),
            vol.Optional("anchor"): str,
            vol.Optional("reference_source"): str,
            vol.Optional("nominal_voltage"): _choice(6, 12, 24),
            vol.Optional("battery_type"): _choice(1, 2),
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
            vol.Optional("start"): str,
            vol.Optional("end"): str,
            vol.Optional("limit"): vol.All(vol.Coerce(int), vol.Range(min=1, max=50)),
            vol.Optional("nominal_voltage"): _choice(12, 24),
            vol.Optional("battery_type"): _choice(1, 2),
            vol.Optional("profile_source"): str,
            vol.Optional("offset"): vol.All(vol.Coerce(int), vol.Range(min=0, max=256)),
            vol.Optional("revision"): str,
        },
    ),
    "history_schedule": (
        _schedule,
        {
            vol.Required("enabled"): bool,
            vol.Optional("automatic_sync", default=False): bool,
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
        if call.service in ("charging_test", "tracker_setup"):
            options["_owner"] = call.context.user_id
        try:
            return await ACTIONS[call.service][0](
                manager, options, hass.config.time_zone
            )
        except (ValueError, OverflowError, RuntimeError, OSError, ZoneInfoNotFoundError) as exc:
            raise HomeAssistantError(str(exc)) from exc

    for name, (_, fields) in ACTIONS.items():
        schema = vol.Schema({vol.Required("entry_id"): cv.string, **fields})
        hass.services.async_register(
            DOMAIN, name, handle, schema=schema, supports_response=SupportsResponse.ONLY
        )
