"""Native HA options pages for APK-derived *local* settings.

No page writes the tracker or restarts/reloads Core. Device changes are unavailable. Legacy monitoring options
retain their pre-existing config-entry update behavior.
"""

import voluptuous as vol
from homeassistant.helpers import selector

from .advanced_toolkit.app_catalog import (
    CURRENCIES,
    CURVE_DEFAULTS,
    CURVE_LIMITS,
    PROFILES,
    SCENES,
    SCENES_BY_VOLTAGE,
)
from .advanced_toolkit.notifications import INTERVALS


def _choice(options):
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[
                {"value": str(value), "label": str(label)} for value, label in options
            ],
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


def _required(key, default=None):
    return vol.Required(key) if default is None else vol.Required(key, default=default)


class AppOptionsMixin:
    """Methods used only by the existing BM7 OptionsFlow."""

    def _app_manager(self):
        runtime = getattr(self._config_entry, "runtime_data", None)
        manager = getattr(
            getattr(runtime, "coordinator", None), "advanced_manager", None
        )
        if manager is None or manager._closed:
            raise RuntimeError("BM7 entry is not loaded")
        return manager

    def _local_saved(self):
        # End without writing config_entry.options/data (which would reload
        # the integration). Storage is already durably saved by the manager.
        return self.async_abort(reason="app_local_saved")

    async def async_step_basic_battery(self, user_input=None):
        from copy import deepcopy

        try:
            manager = self._app_manager()
        except RuntimeError:
            return self.async_abort(reason="app_entry_unavailable")
        if user_input is None:
            self._basic_snapshot = deepcopy(
                (manager.app_profile_settings, manager.app_device_settings)
            )
        saved, prefs = self._basic_snapshot
        saved = saved or {}
        errors = {}
        if user_input is not None:
            try:
                await manager.save_basic_battery(
                    user_input["application"], user_input["profile"],
                    user_input.get("device_name", ""), self._basic_snapshot,
                )
                return self._local_saved()
            except (RuntimeError, OSError):
                return self.async_abort(reason="app_settings_changed")
            except (ValueError, KeyError, TypeError):
                errors["base"] = "basic_invalid"
        application = f'{saved["nominal_voltage"]}/{saved["scene"]}' if saved else None
        values = user_input or {}
        choices = [
            (f"{v}/{scene}", f"{SCENES[scene].replace('MotorCycle', 'Motorcycle')} ({v} V)")
            for v, scenes in SCENES_BY_VOLTAGE.items() for scene in scenes
        ]
        profiles = [(key, item["label"].replace("LIFEPO4", "LiFePO₄"))
                    for key, item in PROFILES.items()
                    if not item["custom"] or key == saved.get("profile_id")]
        method = {"by_device": "Device reported", "soc_sod": "SOC/SOD",
                  "cvr_dvr": "CVR/DVR"}.get(self._data.get("state_algorithm"), "Unknown")
        return self.async_show_form(
            step_id="basic_battery", errors=errors,
            description_placeholders={"method": method},
            data_schema=vol.Schema({
                vol.Optional("device_name", default=values.get(
                    "device_name", prefs.get("device_name", ""))): str,
                _required("application", values.get("application", application)):
                    _choice([("choose", "Choose application and voltage"), *choices]),
                _required("profile", values.get("profile", saved.get("profile_id"))):
                    _choice([("choose", "Choose battery type"), *profiles]),
            }),
        )

    async def async_step_app_profile(self, user_input=None):
        try:
            saved = self._app_manager().app_profile_settings or {}
        except RuntimeError:
            return self.async_abort(reason="app_entry_unavailable")
        if user_input is not None:
            self._app_voltage = int(user_input["nominal_voltage"])
            return await self.async_step_app_profile_choice()
        default = str(saved["nominal_voltage"]) if saved else None
        return self.async_show_form(
            step_id="app_profile",
            data_schema=vol.Schema(
                {
                    _required("nominal_voltage", default): _choice(
                        (v, f"{v} V") for v in (6, 12, 24)
                    ),
                }
            ),
        )

    async def async_step_app_profile_choice(self, user_input=None):
        try:
            saved = self._app_manager().app_profile_settings or {}
        except RuntimeError:
            return self.async_abort(reason="app_entry_unavailable")
        same_voltage = saved.get("nominal_voltage") == self._app_voltage
        errors = {}
        if user_input is not None:
            try:
                profile = user_input["profile"]
                scene = int(user_input["scene"])
                self._app_profile_selection = {
                    "nominal_voltage": self._app_voltage,
                    "profile": profile,
                    "scene": scene,
                }
                self._app_preview = await self._app_manager().save_named_profile(
                    **self._app_profile_selection
                )
                if PROFILES[profile]["custom"]:
                    return await self.async_step_app_curve()
                return await self.async_step_app_profile_review()
            except (ValueError, RuntimeError, KeyError, TypeError):
                errors["base"] = "app_invalid_settings"
        return self.async_show_form(
            step_id="app_profile_choice",
            errors=errors,
            data_schema=vol.Schema(
                {
                    _required("profile", saved.get("profile_id")): _choice(
                        (k, v["label"]) for k, v in PROFILES.items()
                    ),
                    _required(
                        "scene", str(saved["scene"]) if same_voltage else None
                    ): _choice(
                        (v, SCENES[v]) for v in SCENES_BY_VOLTAGE[self._app_voltage]
                    ),
                }
            ),
        )

    async def async_step_app_curve(self, user_input=None):
        from .advanced_toolkit.app_catalog import validate_curve

        default = self._app_preview["settings"]["effective_curve_v"]
        errors = {}
        if user_input is not None:
            try:
                reset = user_input["reset_curve"]
                curve = (
                    None
                    if reset
                    else validate_curve(
                        self._app_voltage,
                        [user_input[f"soc_{v}"] for v in range(100, -1, -10)],
                    )
                )
                self._app_profile_selection.update(curve=curve, reset_curve=reset)
                self._app_preview = await self._app_manager().save_named_profile(
                    **self._app_profile_selection
                )
                return await self.async_step_app_profile_review()
            except (ValueError, RuntimeError, TypeError, KeyError):
                errors["base"] = "app_invalid_curve"
        lo, hi = CURVE_LIMITS[self._app_voltage]
        schema = {vol.Required("reset_curve", default=False): bool}
        schema.update(
            {
                vol.Required(f"soc_{soc}", default=value): vol.All(
                    vol.Coerce(float), vol.Range(min=lo, max=hi)
                )
                for soc, value in zip(range(100, -1, -10), default)
            }
        )
        return self.async_show_form(
            step_id="app_curve",
            data_schema=vol.Schema(schema),
            errors=errors,
            description_placeholders={
                "limits": f"{lo}–{hi} V",
                "default_curve": ", ".join(
                    f"{v:.2f}" for v in CURVE_DEFAULTS[self._app_voltage]
                ),
            },
        )

    async def async_step_app_profile_review(self, user_input=None):
        settings = self._app_preview["settings"]
        errors = {}
        if user_input is not None:
            if not user_input["save_local"]:
                return self.async_abort(reason="app_cancelled")
            try:
                await self._app_manager().save_named_profile(
                    **self._app_profile_selection,
                    expected_preview_sha256=settings["local_preview_sha256"],
                    commit=True,
                )
                return self._local_saved()
            except (ValueError, RuntimeError, TypeError):
                return self.async_abort(reason="app_settings_changed")
        return self.async_show_form(
            step_id="app_profile_review",
            errors=errors,
            data_schema=vol.Schema({vol.Required("save_local", default=False): bool}),
            description_placeholders={
                "profile": settings["profile_label"],
                "application": settings["application_label"],
                "voltage": str(settings["nominal_voltage"]),
                "profile_hex": settings["expected_profile_hex"],
                "curve": ", ".join(f"{v:.2f}" for v in settings["effective_curve_v"]),
            },
        )

    async def async_step_app_preferences(self, user_input=None):
        try:
            manager = self._app_manager()
            current = manager.local_preferences()["settings"]
        except RuntimeError:
            return self.async_abort(reason="app_entry_unavailable")
        except (TypeError, ValueError):
            return self.async_abort(reason="app_preferences_invalid")
        errors = {}
        if user_input is not None:
            options = dict(user_input)
            confirmed = options.pop("confirm_cost_basis")
            options["chart_days"] = int(options["chart_days"])
            options["mpg_convention"] = (
                None
                if options["mpg_convention"] == "unset"
                else options["mpg_convention"]
            )
            if options["fuel_unit"] != "MPG":
                options["mpg_convention"] = None
            try:
                basis_changed = any(
                    options[k] != current[k]
                    for k in ("currency", "fuel_unit", "mpg_convention")
                )
                if (
                    basis_changed
                    and not confirmed
                    and any(
                        current[k] is not None
                        for k in ("fuel_price", "fuel_consumption")
                    )
                ):
                    errors["base"] = "app_confirm_cost_basis"
                else:
                    await manager.save_local_preferences(**options, commit=True)
                    return self._local_saved()
            except (ValueError, RuntimeError, TypeError, OSError):
                errors["base"] = "app_invalid_settings"
        values = {**current, **(user_input or {})}
        schema = {
            vol.Required("device_name", default=values["device_name"]): str,
            vol.Required("distance_unit", default=values["distance_unit"]): _choice(
                (x, x) for x in ("km", "mi")
            ),
            vol.Required("fuel_unit", default=values["fuel_unit"]): _choice(
                (x, x) for x in ("L/100KM", "MPG")
            ),
            vol.Required("currency", default=values["currency"]): _choice(
                (x, x) for x in CURRENCIES
            ),
            vol.Required("fuel_price", default=str(values["fuel_price"] or "")): str,
            vol.Required(
                "fuel_consumption", default=str(values["fuel_consumption"] or "")
            ): str,
            vol.Required(
                "mpg_convention", default=values["mpg_convention"] or "unset"
            ): _choice(
                (
                    ("unset", "Not selected"),
                    ("US", "US gallon"),
                    ("Imperial", "Imperial gallon"),
                )
            ),
            vol.Required("gps_preference", default=values["gps_preference"]): bool,
            vol.Required("chart_days", default=str(values["chart_days"])): _choice(
                (v, f"{v} day(s)") for v in (1, 3, 5)
            ),
            vol.Required(
                "chart_series", default=list(values["chart_series"])
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        {"value": "voltage", "label": "Voltage"},
                        {"value": "soc", "label": "State of charge"},
                        {"value": "temperature", "label": "Temperature"},
                    ],
                    multiple=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required("confirm_cost_basis", default=False): bool,
        }
        return self.async_show_form(
            step_id="app_preferences", data_schema=vol.Schema(schema), errors=errors
        )

    async def async_step_app_alerts(self, user_input=None):
        try:
            manager = self._app_manager()
            notify = manager.notification_status()
            alarms = manager.alarm_status()
        except RuntimeError:
            return self.async_abort(reason="app_entry_unavailable")
        errors = {}
        if user_input is not None:
            try:
                data = dict(user_input)
                data["daily_hours"] = int(data["daily_hours"])
                data["abnormal_hours"] = int(data["abnormal_hours"])
                await manager.save_app_alerts(**data)
                return self._local_saved()
            except (ValueError, RuntimeError, TypeError):
                errors["base"] = "app_invalid_settings"
        values = {
            **notify,
            "persistent_alerts": manager.persistent_alerts,
            "alarm_enabled": alarms["enabled"],
            "lower_threshold": alarms["thresholds"][0],
            "upper_threshold": alarms["thresholds"][1],
            **(user_input or {}),
        }
        schema = {
            vol.Required(k, default=values[k]): bool
            for k in (
                "persistent_alerts",
                "daily_enabled",
                "abnormal_enabled",
                "scheduled_crank_enabled",
                "alarm_enabled",
            )
        }
        schema.update(
            {
                vol.Required(k, default=str(values[k])): _choice(
                    (v, f"{v} hours") for v in INTERVALS
                )
                for k in ("daily_hours", "abnormal_hours")
            }
        )
        schema.update(
            {
                vol.Required(k, default=values[k]): vol.All(
                    int, vol.Range(min=0, max=100)
                )
                for k in ("lower_threshold", "upper_threshold")
            }
        )
        return self.async_show_form(
            step_id="app_alerts", data_schema=vol.Schema(schema), errors=errors
        )
