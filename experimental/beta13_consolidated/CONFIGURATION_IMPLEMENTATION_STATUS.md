# APK 1.4.4 configuration implementation — consolidated local Beta 13

This is a source-level mapping, not test results or a claim of hardware parity. See `Battery_Tracker_Plus_APK_Configuration_Map.md` and `.json` for the original audit, including DEX method addresses and APK-specific defaults. The original map's gap column describes the earlier source, not this consolidated source. The APK was previously audited; the present pass inspected that map and the actual local integration. No app/integration execution, tests, compilation, HA changes, GitHub writes, tracker operations or restart performed.

## Configuration coverage (all 43 audit items)

| ID | Local implementation or explicit boundary |
|---|---|
| D01 Serial No. | Existing BLE discovery and immutable entry identity; no identity write. |
| D02 Device Name | Local 16-character display name in preferences, separate from HA entity/entry names. HA entry rename remains native. |
| D03 Nominal voltage | Native options profile page; 6/12/24 V; explicit choice, no physical inference. |
| D04 Battery Apply | Native voltage-dependent scene choices; saved locally; energy-storage distinction preserved in packet preview. |
| D05 Battery Type | Seven named APK profiles; native menu and action schema. |
| D06 Battery subtype | Represented by the named seven choices; no arbitrary numeric values. |
| D07 Custom calculation method | Separate intelligent/voltage-based named profiles; tracker algorithm distinct from existing local HA SOC calculation. |
| D08 SOC curve | Native 11-field editor with 0.01 V validation, limits, descending order and preview; persistent local data. |
| D09 Curve reset | Explicit reset or nominal-voltage change; uses original voltage-specific default list. No tracker write. |
| D10 Fuel price | Per-entry local preferences and cost basis, optional 8-character decimal. |
| D11 Fuel consumption | Per-entry local preferences and cost basis. MPG convention explicitly chosen as HA adaptation, APK convention unresolved. |
| D12 Device ordering | Native HA registry/dashboard organization; no private parallel device list. |
| D13 Device add/edit/delete | Native config-entry lifecycle; deletion is not tracker erase. No new tracker-memory deletion action. Existing local archive deletion semantics still require validation. |
| N01 Daily power notification | Native options and existing manager; HA event delivery, opt-in preserved. |
| N02 Daily interval | 1/3/6/9/12/24 hours; persisted. |
| N03 Abnormal crank notification | Native options; candidate event from clean positive stored crank; no positive hardware evidence yet. |
| N04 Abnormal interval | Original interval choices; persisted. |
| N05 Power alarm | Native options; persisted and HA-event-only; disabled by default. |
| N06 Lower alarm threshold | Native integer percentage with ascending-pair validation. |
| N07 Upper alarm threshold | Native integer percentage with ascending-pair validation. |
| N08 GPS track service | Stored preference only; no GPS collection. External distance requires explicit source and units. Full phone GPS route parity intentionally not implemented. |
| G01 Distance | km/mi local preference. Each recorded distance carries its explicit unit and source. |
| G02 Temperature | Existing native monitoring options/HA entities; no duplicate global switch. |
| G03 Fuel unit | L/100KM or MPG preference with explicit gallon convention and cost-basis confirmation. |
| G04 Currency | All 14 APK choices. Historical currency/rates remain snapshotted; no implicit currency conversions. BHD not added because not in source. |
| G05 Language | Native HA frontend language; English labels for newly added options, other locales use fallback. No copied phone localization or extra global setting. |
| G06 Map selection | Native HA map functionality remains external; APK map provider enumeration unresolved. No invented provider identifiers. |
| G07 Map view lock | Native frontend responsibility; not a tracker lock command. |
| G08 Single/multiple display | Native HA dashboard layout and device cards. No four-device protocol limit. |
| T01 Trip type | Local candidate journey metadata, Unsorted/Personal/Business. |
| T02 Trip purpose | Five APK choices. Optional purpose can be cleared via action. |
| T03 Parking fee | Optional decimal with currency snapshot. |
| T04 Toll fee | Optional decimal with currency snapshot. |
| T05 Remarks | Local text with explicit HA length limit. |
| T06 Fuel/total cost | Derived from supplied distance and saved unit/rate basis; absent inputs remain unknown. Costs are candidates, not verified APK formula parity. |
| U01 Export dates | Admin action, explicit inclusive local date range, IANA timezone, bounded pages. |
| U02 Export device | Explicit HA entry per call. CSV/JSON response, not APK legacy XLS or automatic file writing. |
| U03 History interval | Native 1/3/5-day preference and generated recorder graph cards. |
| U04 Chart series/device | Native voltage/SOC/temperature selections, exact registry resolution; one selected entry per call. Recorder entity history separate from raw tracker archive. |
| U05 Parking timer | Explicit local timer action, persisted state and 10-minute reminder. 10–1440-minute HA cap is not claimed APK picker maximum. |
| U06 Firmware update | Out of scope until firmware transport/validation and authorization established; no flashing added. |
| U07 Permissions | Native HA authorization; Android permissions not copied. |
| U08 Internal UI flags | Not user configuration; explicit local profile review replaces implicit UI warning state. |

## Native configuration navigation (source intended behavior)

Settings → Devices & services → BM7 → Configure. New menu:
- Existing monitoring and local battery calculation: old configuration path preserved; it may reload the config entry as before.
- Battery profile and custom SOC curve: choose voltage, named profile, compatible application, edit/reset the full curve if custom, review, explicitly confirm local save. A separate local preview digest catches changes affecting the reviewed settings. No physical tracker write or entry update. Actual tracker configuration remains a separately guarded admin action with fresh advertisement and confirmation.
- Device, fuel and history preferences: local display name, units, rates, currency, GPS preference only, chart series and period. Confirm re-denominated rates when changing basis.
- Notifications and SOC alarms: one storage transaction for notification/threshold preferences; restore previous values on storage failure. Does not start a schedule. Existing disabled choices remain disabled unless selected.

Local pages finish via a translated flow termination message after manager persistence instead of rewriting config-entry options. This deliberately avoids an integration reload request for these local-only pages. UI execution and HA version compatibility are unverified because no tests were authorized. Native options pages have English translation labels; no claim of full multilingual parity.

## Other implemented admin actions

`bm7.experimental_app_configuration_catalog`, `bm7.experimental_named_app_profile`, `bm7.experimental_edit_soc_point`, `bm7.experimental_app_profile_status`, `bm7.experimental_apply_saved_profile` (guarded physical write, not invoked), `bm7.experimental_app_preferences_status`, `bm7.experimental_app_preferences`, `bm7.experimental_journey_metadata`, `bm7.experimental_app_export`, `bm7.experimental_parking_timer`, `bm7.experimental_app_history_card` (new recorder graph preview), `bm7.experimental_dashboard_card` (existing registry-resolved diagnostics). See `services.yaml` for precise fields and optional explicit commit. No new writes or schedules enabled by default. No live TG2 editing, entity enabling or sensor registry changes.

## Remaining blockers and scope

Full functional deployment cannot be established without the later test/runtime phase. Remaining hardware evidence: nonzero-offset complete transfer and overlap, confirmed absolute time/order/cadence, genuine positive cranking and start/stop/power-gap records, supervised charging, firmware-specific profile support and long-term BLE stability. APK local curve storage is replicated; the full applied curve cannot be independently read back from device using an established command. Auto nonzero-offset import stays disabled. Phone GPS/cloud/firmware update, exact map-provider selection, original parking picker maximum, exact MPG conversion and APK XLS layout are not implemented or verified as equivalent; use the documented HA adaptations, not a fictitious protocol. No automatic configuration write. No development claim of stable release or full APK parity.
