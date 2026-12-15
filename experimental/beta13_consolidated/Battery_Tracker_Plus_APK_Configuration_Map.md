# Battery Tracker Plus 1.4.4 — configuration map

## Audit provenance and scope

Direct inspection of the original user-supplied split APK (`base.apk`), both DEX files, resource table and binary XML layouts. Method offsets below are DEX code item offsets; instruction positions are 16-bit code units. The source APK is version 1.4.4, version code 29. The APK is not included in the deliverables. This is static analysis, not a live-device or integration test.

- `classes.dex` SHA-256 `06940009468eb2c9c3c984311a2ad1a2e20b2c6a705062349ae7055e7ed01c38`
- `classes2.dex` SHA-256 `82bbdf589e5d2a2e0c384b43d813521b85ca210319391da3892484dc44d238d6`
- `resources.arsc` SHA-256 `e47c3490b6be29fa9e6d9ea29acd9f09c528dc48e072063bcb5b9bfbd915627c`

**Scope:** all identified user-facing configuration fields, related inputs and app-managed state in the app-specific screens and preference/DAO call sites. Third-party SDK internal settings, cloud credentials, and inaccessible server behavior are not asserted as mapped. The JSON is a machine-readable catalog, not a replacement integration.

## 1. Battery configuration — resolved labels and values

The selection screen has seven supported profile choices. `AddNo3Activity.j` binds real layout IDs to fields; `onClick` maps those fields to the three integers; `Lbg.l` and `BleService.c` encode the profile byte. The previous numeric-only interpretation is now resolved at the UI level.

| App label | type | leadType | socType | Normal low nibble | Energy-storage low nibble | Curve packet branch |
|---|---:|---:|---:|---:|---:|---|
| Regular lead-acid battery | 1 | 1 | 1 | 1 | 8 | Single profile packet |
| AGM Battery | 1 | 2 | 1 | 2 | 9 | Single profile packet |
| Lead-Acid / Custom Battery / Intelligent power algorithm | 1 | 3 | 1 | 3 | A | Two curve packets |
| Lead-Acid / Custom Battery / Voltage corresponding to power | 1 | 3 | 2 | 4 | B | Two curve packets |
| Lithium (LIFEPO4) Battery | 2 | 1 | 1 | 5 | C | Single profile packet |
| Lithium / Custom Battery / Intelligent power algorithm | 2 | 2 | 1 | 6 | D | Two curve packets |
| Lithium / Custom Battery / Voltage corresponding to power | 2 | 2 | 2 | 7 | E | Two curve packets |

High nibble: 6 V = 1, 12 V = 2, 24 V = 3. Ordinary application types use low 1–7; Energy storage uses low 8–E. The observed Honda advertisement `0x25` therefore maps to the 12 V standard LiFePO4 profile selection. This is an **advertised configuration candidate**, not independent chemistry identification or proof of curve application.

### Battery Apply (scene) options

| Voltage | Actual choices in the add screen |
|---|---|
| 6 V | MotorCycle (1), Emergency Light (6), Energy storage (7), Others (8) |
| 12 V | Car (2), MotorCycle (1), Van (3), Energy storage (7), Others (8) |
| 24 V | Van (3), Truck (4), Boat (5), Energy storage (7), Others (8) |

Source: `BatteryType.<clinit>` 0x407d18; `AddNo2Activity.l` 0x4174e8 units 00cc–01a3; constructor/register arguments traced. The new-device picker initially selects 12 V Car. The UI offers “All” as a voltage-filter concept, not a fourth configurable nominal voltage. Firmware gate: `AddNo3Activity.l` 0x4180d0 units 0028–0038 compares parsed firmware version with 1.7; advanced subtype layout is gated. Do not infer device capability from version alone.

### Custom SOC curve editor

11 points, displayed at 100%, 90%, …, 0%; increments/decrements of 0.01 V using decimal arithmetic; neighbor comparisons require strict descending order. The upper and lower endpoint limits are enforced by the UI; use the same range across all points in HA rather than the broader encoding range. First modification prompts a warning.

| Nominal voltage | UI range | APK default list, 100% → 0% |
|---|---|---|
| 6 V | 4–8 V | 6.35, 6.29, 6.26, 6.22, 6.19, 6.16, 6.13, 6.10, 6.07, 6.03, 6.00 |
| 12 V | 10–15 V | 12.90, 12.80, 12.70, 12.60, 12.50, 12.40, 12.30, 12.20, 12.10, 12.00, 11.90 |
| 24 V | 20–30 V | 25.40, 25.14, 25.02, 24.88, 24.76, 24.64, 24.50, 24.40, 24.26, 24.12, 24.00 |

Sources: `Lu4.m` 0x193cf8 units 0000–0030; `Leg.e` 0x1c730c and `Lwu1.e` 0x2acec0 units 0022–01eb; `BatteryInfo.getDefaultList` 0x4120bc, `getList` 0x4122f0, `setBatteryVolt` 0x4123fc, `setLeastSocVoltage` 0x412504. Reset buttons invoke the default-list helper. `BatteryInfoDao` stores and reloads `socVoltages`; no full tracker curve-readback command established. Default curves are app defaults, not battery manufacturer data.

### Write protocol boundary

`D15508 + profile` for standard branches. Custom branches transmit profile + packet indicator 01/02 and curve values (six + five, with final zero padding). `Lbg.l` 0x1c6338 units 00c9–017c, `Lqf.accept` 0x1c2680 units 0036–004b. The APK multiplies voltage by 100 using float32 and truncates to integer, then hexadecimal encoding; follow-up delay 500 ms. Submission and profile match do not prove the curve is applied. Do not run writes, erase, clock changes, unlock, or firmware actions from this audit.

## 2. Configuration inventory

| ID | Setting | Scope / stored field | Values / default | Local Beta 13 source gap |
|---|---|---|---|---|
| D01 | Serial No. | device identity; `mac` | 12 hex characters; scanning/manual entry; default: not established | Existing discovery / identity |
| D02 | Device Name | per-device app record; `deviceName` | Optional trimmed text, max 16 characters; default: MAC fallback | HA device name exists; parity UI absent |
| D03 | Nominal voltage | tracker profile + app record; `batteryVolt` | [6, 12, 24]; default: 12 | Numeric preview exists |
| D04 | Battery Apply | tracker profile (energy storage distinction) + app record; `scene` | Voltage-specific options; see scene table; default: 2 | Numeric preview exists; voltage-specific choices missing |
| D05 | Battery Type | tracker profile + app record; `type` | {"1": "Lead-Acid Battery", "2": "Lithium (LIFEPO4) Battery"}; default: 1 | Numeric preview exists; labels missing |
| D06 | Battery subtype | tracker profile + app record; `leadType` | Lead-acid: 1 regular, 2 AGM, 3 custom; LiFePO4: 1 regular, 2 custom; default: 1 | Numeric preview exists; validation missing |
| D07 | Custom Battery calculation method | tracker profile + app record; `socType` | {"1": "Intelligent power algorithm", "2": "Voltage corresponding to power"}; default: 1 | Numeric preview exists; labels missing |
| D08 | Power and Voltage Correspondence Table | tracker write + app record; `socVoltages` | 11 points; see curve table; default: APK default list if empty | Local curve preview and persistence implemented; voltage-specific limits not applied |
| D09 | Reset custom curve | app record then optional guarded tracker configuration; `socVoltages` | Restore voltage-specific default list; default: N/A | Local reset implemented |
| D10 | Fuel price | per-device app record/cloud metadata; `fuelPrice` | Optional decimal, max 8 characters; selected currency; default: 0.0 if null | Not in local app-profile model |
| D11 | Fuel Consumption | per-device app record/cloud metadata; `avgFuel` | Optional decimal, max 8 characters; L/100KM or MPG; default: 0.0 if null | Not in local app-profile model |
| D12 | Device ordering | app record; `seq` | Internal list sequence; default: not established | HA registry/dashboard ordering |
| D13 | Device add/edit/delete | app lifecycle; `BatteryInfo and associated data` | Add/edit/remove, delete clears app data; default: N/A | HA entry lifecycle |
| N01 | Daily power Notification | per-device app preference; `daily_notify_switch + device key` | boolean; default: True | Implemented as opt-in HA event |
| N02 | Daily notification interval | per-device app preference; `daily_notify_frequency + device key` | [1, 3, 6, 9, 12, 24]; default: 9 | Implemented |
| N03 | Abnormal cranking Notification | per-device app preference; `abnormal_notify_switch + device key` | boolean; default: True | Implemented as opt-in candidate event |
| N04 | Abnormal cranking interval | per-device app preference; `abnormal_notify_frequency + device key` | [1, 3, 6, 9, 12, 24]; default: 9 | Implemented |
| N05 | Power Alarm | per-device app preference; `power_alarm_switch + device key` | boolean; default: True | Implemented as opt-in HA event |
| N06 | Lower power alarm threshold | per-device app preference; `power_alarm_value1 + device key` | 0–100% (stored as 0–1 fraction); default: 60 | Implemented; compare boundary behavior |
| N07 | Upper power alarm threshold | per-device app preference; `power_alarm_value2 + device key` | 0–100% (stored as 0–1 fraction); default: 80 | Implemented; compare boundary behavior |
| N08 | GPS Track Service | per-device app preference; `gps_switch + device key` | boolean; default: True | Not implemented; phone GPS is external input |
| G01 | Distance | global app preference; `unit_distance` | {"0": "Km, M", "1": "Mile, Feet"}; default: 0 | HA units partly available; trip formatting absent |
| G02 | Temperature | global app preference; `unit_temp` | {"0": "°C", "1": "°F"}; default: 0 | Existing HA temperature setting |
| G03 | Fuel Consumption unit | global app preference; `unit_oil` | {"0": "L/100KM", "1": "MPG"}; default: 0 | Not implemented in app-profile model |
| G04 | Currency | global app preference; `money` | USD, CNY, CAD, AUD, GBP, EUR, JPY, VND, RUB, HKD, PLN, KRW, MYR, NZD (0–13); default: 0 | Not implemented in app-profile model |
| G05 | Language | global app preference; `language_code` | Follow system + 18 languages; see JSON; default: sys | Use HA frontend language |
| G06 | Map selection | global app preference; `map` | Map selector; branch writes numeric 2; default: not established | HA map integration separate |
| G07 | Map view lock | transient UI state / local tip; `gps_lock_tip` | Lock/unlock visible map area; default: not established | Frontend only |
| G08 | Single/multiple device display | derived app mode; `is_single` | Derived from device list/sequence; default: not established | HA dashboard layouts |
| T01 | Trip type | per-trip metadata; `tripType` | {"0": "Unsorted", "1": "Personal", "2": "Business"}; default: 0 | Not implemented as editable metadata |
| T02 | Trip purpose | per-trip metadata; `purpose` | ["Office", "Meeting", "Airport/Travel", "Visit customers", "Other"]; default: not established | Not implemented |
| T03 | Parking fee | per-trip metadata; `parkingRate` | Decimal; max 7 characters; default: 0.0 hint | Not implemented |
| T04 | Toll fee | per-trip metadata; `roadToll` | Decimal; max 7 characters; default: 0.0 hint | Not implemented |
| T05 | Remarks | per-trip metadata; `remarks` | Free text; default: not established | Not implemented |
| T06 | Fuel and total trip cost | derived per-trip value; `totalFee` | Calculated from trip / expense inputs; default: not established | Derived, not a tracker setting |
| U01 | Export Data — date | operation input; `ShareActivity` | Date selection; default: not established | Not implemented as APK-style XLS export |
| U02 | Export Data — device | operation input; `ShareActivity` | Device selection; default: not established | Not implemented as APK-style XLS export |
| U03 | History chart interval | view input; `days_select` | [1, 3, 5]; default: not established | HA dashboard history views |
| U04 | Chart series / device selection | view input; `single_select_chart` | Voltage, SoC, temperature; up to four visible device checkbox slots; default: not established | HA dashboard graphs |
| U05 | Parking timer | phone operation; `search_alarm_alarm / fragment_alarm2` | Hour/minute picker; minimum 10 min; reminder when 10 min remain; default: N/A | Use HA timer if requested |
| U06 | Firmware Update | device maintenance operation; `UpgradeActivity / UpgradeSingleActivity` | Select eligible device and offered firmware; default: N/A | Out of scope until separately authorized |
| U07 | Privacy/location/Bluetooth permissions | phone authorization; `first_tip_privacy_20240425 / Android permissions` | User consent and OS controls; default: N/A | HA permissions differ |
| U08 | First-use and firmware-prompt flags | internal UI state; `first_add_no, first_tip_edit_parameter, fire_gradle_time_, gps_lock_tip` | App remembers acknowledgements/timing; default: N/A | Not user-facing config |

## 3. Evidence references and caveats

- **D01 Serial No.:** activity_add_no.xml; AddNoActivity. Not an editable tracker configuration; bind identity, not write a MAC.
- **D02 Device Name:** activity_add_battery.xml; AddBatteryActivity.onClick 0x416ae0 0011–0063. 
- **D03 Nominal voltage:** AddNo2Activity.l 0x4174e8 00cc–01a3; Lbg.l 0x1c6338. 12 V Car preselected in add screen; do not overwrite an existing tracker setting.
- **D04 Battery Apply:** BatteryType.<clinit> 0x407d18; AddNo2Activity.l 0x4174e8; f4.onClick 0x19256c 0213–022a. Default Car is add-screen selection, not an asserted physical device setting.
- **D05 Battery Type:** AddNo3Activity.onClick 0x418a4c 0007–00d6; activity_add_no_3.xml. 
- **D06 Battery subtype:** AddNo3Activity.onClick 0x418a4c; binding j 0x417b84; activity_add_no_3.xml. 
- **D07 Custom Battery calculation method:** AddNo3Activity.onClick 0x418a4c; activity_add_no_3.xml. Custom branches only; algorithm executes on tracker; APK displays reported SOC.
- **D08 Power and Voltage Correspondence Table:** Lu4.m 0x193cf8; Leg.e 0x1c730c; Lwu1.e 0x2acec0; BatteryInfo.getDefaultList 0x4120bc. Curve values are not read back from the tracker. Default lists not independent chemistry recommendations.
- **D09 Reset custom curve:** AddNo3Activity.onClick 0169–0183; BatteryInfo.setBatteryVolt 0x4123fc. Changing nominal voltage clears saved curve; no tracker write on local reset in HA.
- **D10 Fuel price:** activity_add_battery.xml; AddBatteryActivity.onClick 004d–0077; BatteryInfo.getFuelPrice 0x411ff8. 
- **D11 Fuel Consumption:** activity_add_battery.xml; AddBatteryActivity.onClick 003b–006c; BatteryInfo.getAvgFuel 0x411f78. 
- **D12 Device ordering:** AddBatteryActivity.onClick 002d–0038, 0129–0133; Lrx.h 0x1f7a44. Derived/managed order, not a device register.
- **D13 Device add/edit/delete:** fragment_device.xml; string/delete_tips; AddBatteryActivity.onClick. Separate from tracker erase; do not implement deletion of device memory as app deletion.
- **N01 Daily power Notification:** Lph1.q 0000–0033; onCheckedChanged 0004–002e. Runtime defaults are APK values; HA must not enable existing disabled alerts or location tracking automatically.
- **N02 Daily notification interval:** Lph1.s 0x289664; Lb4.a 0x191100; resources 0x7f030001/2. Runtime defaults are APK values; HA must not enable existing disabled alerts or location tracking automatically.
- **N03 Abnormal cranking Notification:** Lph1.q 0036–0065; onCheckedChanged 0030–0057. Runtime defaults are APK values; HA must not enable existing disabled alerts or location tracking automatically.
- **N04 Abnormal cranking interval:** Lph1.r 0x2895d4; Lnq1.a 0x29d558; resources 0x7f030001/2. Runtime defaults are APK values; HA must not enable existing disabled alerts or location tracking automatically.
- **N05 Power Alarm:** Lph1.q 0068–0092; onCheckedChanged 0059–007f. Runtime defaults are APK values; HA must not enable existing disabled alerts or location tracking automatically.
- **N06 Lower power alarm threshold:** Lph1.q 0095–00df; Llz0.q 0x26445c; Lyh0.k 0x231b5c. Runtime defaults are APK values; HA must not enable existing disabled alerts or location tracking automatically.
- **N07 Upper power alarm threshold:** Lph1.q 00b0–00df; Llz0.q 0x26445c; Lyh0.k 0x231b5c. Runtime defaults are APK values; HA must not enable existing disabled alerts or location tracking automatically.
- **N08 GPS Track Service:** fragment_setting.xml; Lph1.q 00ed–010b; onCheckedChanged 0082–009b. Runtime defaults are APK values; HA must not enable existing disabled alerts or location tracking automatically.
- **G01 Distance:** TripLogActivity.l 0x41d440; onClick 0x41d7e8 0004–0022. 
- **G02 Temperature:** TripLogActivity.onClick 0024–0040. 
- **G03 Fuel Consumption unit:** TripLogActivity.onClick 0042–005e. MPG gallon convention needs formula-level verification before conversion.
- **G04 Currency:** activity_trip_log.xml; TripLogActivity.onClick 0060–012f. BHD is not an APK choice; adding BHD in HA would be an explicit extension, not parity.
- **G05 Language:** LanguageActivity.l 0x41cbfc; arrays 0x7f030009–0x7f03000b. 18 explicit languages plus follow system.
- **G06 Map selection:** SuperSeekFragment.onClick 0x41b930 00dd–0105. Exact provider/map enumeration not established by this branch alone.
- **G07 Map view lock:** SuperSeekFragment.onClick 0050–00dc; lock_tips_lock / lock_tips_un_lock. This is camera/map framing, not tracker locking.
- **G08 Single/multiple device display:** Lrx.h 0x1f7a44 002b–0054. Not a BLE configuration or independent tracker setting.
- **T01 Trip type:** activity_trip_detail.xml; TripDetailActivity.onClick 0x41f544 00b1–00e7. 
- **T02 Trip purpose:** array/trip_purpose 0x7f03000e; TripDetailActivity.onClick 00e8–010a. Saved selected index; no inferred journey classification.
- **T03 Parking fee:** activity_trip_detail.xml; TripDetailActivity.onClick 0058. 
- **T04 Toll fee:** activity_trip_detail.xml; TripDetailActivity.onClick 005d. 
- **T05 Remarks:** activity_trip_detail.xml; TripDetailActivity.onClick 0062. 
- **T06 Fuel and total trip cost:** TripDetailActivity.onClick 0065–0083; setTotalFee. 
- **U01 Export Data — date:** activity_share.xml; ShareActivity. 
- **U02 Export Data — device:** activity_share.xml; ShareActivity. 
- **U03 History chart interval:** array/days_select 0x7f030007. Resource-defined options; no tracker sampling setting.
- **U04 Chart series / device selection:** single_select_chart.xml; fragment_battery_much.xml. Four UI slots do not establish a four-device protocol limit.
- **U05 Parking timer:** search_alarm_alarm.xml; fragment_alarm2.xml; strings min_time_alarm / alarm_dialog_tips. Not a tracker configuration; exact picker range still to trace.
- **U06 Firmware Update:** fragment_setting.xml; UpgradeActivity; UpgradeSingleActivity. Not a polling/configuration default; no automatic flashing.
- **U07 Privacy/location/Bluetooth permissions:** L c80.onClick 0x2123ac; permission_*_tips.xml. Do not mirror phone/cloud consent state into HA.
- **U08 First-use and firmware-prompt flags:** AddNoActivity.l; Leg.e; Lwu1.e; Lf4.onClick; Lqe.onClick. No need to expose internal flags as switches.

## 4. Development gap conclusions

The latest local `Beta13_APK_Replication` source was inspected (not executed). `advanced_toolkit/app_profile.py` currently accepts the numeric encoder values and stores curves; `apk_parity.profile_byte` accepts broad integers and any scene 1–8, and `app_profile` validates 2.56–40.95 V rather than the app editor limits. These are the highest-priority configuration gaps. Replace arbitrary numeric selectors with the seven verified named choices; validate valid scene/voltage pairs and 0.01 V curve steps, retain original encoding bounds as a second safety check, and use explicit preview/commit for local settings. Never silently reinterpret existing HA calculation profiles as on-device settings.

Notifications: APK preferences are suffixed with a device key and default on; HA implementation intentionally defaults off, retaining explicit user approval. The two thresholds and interval choices already exist. GPS track service is a phone/location-source feature, not a BLE register. Provide HA location only with separately approved sources; do not fabricate location, distance, or fuel cost when data are absent. App-level preferences include unit/currency and language; HA should reuse native settings where appropriate. BHD is not in the APK currency list; any BHD option would be a deliberate HA extension.

Fuel price, fuel consumption, trip metadata, costs, export, and parking timer are gaps in local parity, not additional BLE commands. Map presentation, phone permissions, firmware update and app/cloud lifecycle must remain separate. Do not add hidden unsupported tracker controls merely because corresponding SDK or database fields exist.

## 5. Still unresolved

- Map enum/provider completeness
- Exact parking timer picker maximum and presets
- Fuel consumption conversion convention and behavior when changing units
- Exact firmware branches beyond the UI gate
- Full applied curve readback not established
- Hardware behavior and timestamps not proven by static audit

The app resources and call sites provide a usable named configuration catalog; exact runtime and hardware behavior, firmware-specific combinations, and every conditional UI edge have not been validated. No tests were run, no local integration source was changed in this mapping pass, no GitHub upload, and no HA deployment or restart.
