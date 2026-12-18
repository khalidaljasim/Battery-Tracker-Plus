# Configuration Reference

Use [the existing configuration map](../experimental/beta13_consolidated/Battery_Tracker_Plus_APK_Configuration_Map.md) with workflow_register.json. These are inherited claims. Unknown defaults must remain unset until verified.

ID | Item | Values | Default | Source
---|---|---|---|---
D01 | Serial No. | 12 hex characters; scanning/manual entry | Unknown | activity_add_no.xml; AddNoActivity
D02 | Device Name | Optional trimmed text, max 16 characters | MAC fallback | activity_add_battery.xml; AddBatteryActivity.onClick 0x416ae0 0011–0063
D03 | Nominal voltage | [6, 12, 24] | 12 | AddNo2Activity.l 0x4174e8 00cc–01a3; Lbg.l 0x1c6338
D04 | Battery Apply | {'6': [1, 6, 7, 8], '12': [2, 1, 3, 7, 8], '24': [3, 4, 5, 7, 8]} | 2 | BatteryType.<clinit> 0x407d18; AddNo2Activity.l 0x4174e8; f4.onClick 0x19256c 0213–022a
D05 | Battery Type | {'1': 'Lead-Acid Battery', '2': 'Lithium (LIFEPO4) Battery'} | 1 | AddNo3Activity.onClick 0x418a4c 0007–00d6; activity_add_no_3.xml
D06 | Battery subtype | Lead-acid: 1 regular, 2 AGM, 3 custom; LiFePO4: 1 regular, 2 custom | 1 | AddNo3Activity.onClick 0x418a4c; binding j 0x417b84; activity_add_no_3.xml
D07 | Custom Battery calculation method | {'1': 'Intelligent power algorithm', '2': 'Voltage corresponding to power'} | 1 | AddNo3Activity.onClick 0x418a4c; activity_add_no_3.xml
D08 | Power and Voltage Correspondence Table | {'soc_percent': [100, 90, 80, 70, 60, 50, 40, 30, 20, 10, 0], 'step_v': 0.01, 'voltage_limits_v': {'6': [4, 8], '12': [10, 15], '24': [20, 30]}, 'strict_descending': True, 'defaults_v': {'6': [6.35, 6.29, 6.26, 6.22, 6.19, 6.16, 6.13, 6.1, 6.07, 6.03, 6.0], '12': [12.9, 12.8, 12.7, 12.6, 12.5, 12.4, 12.3, 12.2, 12.1, 12.0, 11.9], '24': [25.4, 25.14, 25.02, 24.88, 24.76, 24.64, 24.5, 24.4, 24.26, 24.12, 24.0]}} | APK default list if empty | Lu4.m 0x193cf8; Leg.e 0x1c730c; Lwu1.e 0x2acec0; BatteryInfo.getDefaultList 0x4120bc
D09 | Reset custom curve | Restore voltage-specific default list | N/A | AddNo3Activity.onClick 0169–0183; BatteryInfo.setBatteryVolt 0x4123fc
D10 | Fuel price | Optional decimal, max 8 characters; selected currency | 0.0 if null | activity_add_battery.xml; AddBatteryActivity.onClick 004d–0077; BatteryInfo.getFuelPrice 0x411ff8
D11 | Fuel Consumption | Optional decimal, max 8 characters; L/100KM or MPG | 0.0 if null | activity_add_battery.xml; AddBatteryActivity.onClick 003b–006c; BatteryInfo.getAvgFuel 0x411f78
D12 | Device ordering | Internal list sequence | Unknown | AddBatteryActivity.onClick 002d–0038, 0129–0133; Lrx.h 0x1f7a44
D13 | Device add/edit/delete | Add/edit/remove, delete clears app data | N/A | fragment_device.xml; string/delete_tips; AddBatteryActivity.onClick
N01 | Daily power Notification | boolean | True | Lph1.q 0000–0033; onCheckedChanged 0004–002e
N02 | Daily notification interval | [1, 3, 6, 9, 12, 24] | 9 | Lph1.s 0x289664; Lb4.a 0x191100; resources 0x7f030001/2
N03 | Abnormal cranking Notification | boolean | True | Lph1.q 0036–0065; onCheckedChanged 0030–0057
N04 | Abnormal cranking interval | [1, 3, 6, 9, 12, 24] | 9 | Lph1.r 0x2895d4; Lnq1.a 0x29d558; resources 0x7f030001/2
N05 | Power Alarm | boolean | True | Lph1.q 0068–0092; onCheckedChanged 0059–007f
N06 | Lower power alarm threshold | 0–100% (stored as 0–1 fraction) | 60 | Lph1.q 0095–00df; Llz0.q 0x26445c; Lyh0.k 0x231b5c
N07 | Upper power alarm threshold | 0–100% (stored as 0–1 fraction) | 80 | Lph1.q 00b0–00df; Llz0.q 0x26445c; Lyh0.k 0x231b5c
N08 | GPS Track Service | boolean | True | fragment_setting.xml; Lph1.q 00ed–010b; onCheckedChanged 0082–009b
G01 | Distance | {'0': 'Km, M', '1': 'Mile, Feet'} | 0 | TripLogActivity.l 0x41d440; onClick 0x41d7e8 0004–0022
G02 | Temperature | {'0': '°C', '1': '°F'} | 0 | TripLogActivity.onClick 0024–0040
G03 | Fuel Consumption unit | {'0': 'L/100KM', '1': 'MPG'} | 0 | TripLogActivity.onClick 0042–005e
G04 | Currency | {'0': 'USD', '1': 'CNY', '2': 'CAD', '3': 'AUD', '4': 'GBP', '5': 'EUR', '6': 'JPY', '7': 'VND', '8': 'RUB', '9': 'HKD', '10': 'PLN', '11': 'KRW', '12': 'MYR', '13': 'NZD'} | 0 | activity_trip_log.xml; TripLogActivity.onClick 0060–012f
G05 | Language | ['sys', 'en', 'es', 'fr', 'de', 'ru', 'it', 'ar', 'pl', 'fi', 'pt', 'nb', 'cs', 'ko', 'ja', 'vi', 'zh-cn', 'zh-hk', 'zh-tw'] | sys | LanguageActivity.l 0x41cbfc; arrays 0x7f030009–0x7f03000b
G06 | Map selection | Map selector; branch writes numeric 2 | Unknown | SuperSeekFragment.onClick 0x41b930 00dd–0105
G07 | Map view lock | Lock/unlock visible map area | Unknown | SuperSeekFragment.onClick 0050–00dc; lock_tips_lock / lock_tips_un_lock
G08 | Single/multiple device display | Derived from device list/sequence | Unknown | Lrx.h 0x1f7a44 002b–0054
T01 | Trip type | {'0': 'Unsorted', '1': 'Personal', '2': 'Business'} | 0 | activity_trip_detail.xml; TripDetailActivity.onClick 0x41f544 00b1–00e7
T02 | Trip purpose | ['Office', 'Meeting', 'Airport/Travel', 'Visit customers', 'Other'] | Unknown | array/trip_purpose 0x7f03000e; TripDetailActivity.onClick 00e8–010a
T03 | Parking fee | Decimal; max 7 characters | 0.0 hint | activity_trip_detail.xml; TripDetailActivity.onClick 0058
T04 | Toll fee | Decimal; max 7 characters | 0.0 hint | activity_trip_detail.xml; TripDetailActivity.onClick 005d
T05 | Remarks | Free text | Unknown | activity_trip_detail.xml; TripDetailActivity.onClick 0062
T06 | Fuel and total trip cost | Calculated from trip / expense inputs | Unknown | TripDetailActivity.onClick 0065–0083; setTotalFee
U01 | Export Data — date | Date selection | Unknown | activity_share.xml; ShareActivity
U02 | Export Data — device | Device selection | Unknown | activity_share.xml; ShareActivity
U03 | History chart interval | [1, 3, 5] | Unknown | array/days_select 0x7f030007
U04 | Chart series / device selection | Voltage, SoC, temperature; up to four visible device checkbox slots | Unknown | single_select_chart.xml; fragment_battery_much.xml
U05 | Parking timer | Presets or 10–1439 minutes, exact alarm at expiry | No active timer inferred | See U05 correction below
U06 | Firmware Update | Select eligible device and offered firmware | N/A | fragment_setting.xml; UpgradeActivity; UpgradeSingleActivity
U07 | Privacy/location/Bluetooth permissions | User consent and OS controls | N/A | L c80.onClick 0x2123ac; permission_*_tips.xml
U08 | First-use and firmware-prompt flags | App remembers acknowledgements/timing | N/A | AddNoActivity.l; Leg.e; Lwu1.e; Lf4.onClick; Lqe.onClick

## Verified profile encoding

BleService.c 408f8c 0000–00a0 reads BatteryInfo. The first hex digit is 1 for "6", 3 for "24", otherwise 2. BatteryType 407d18 0048–0052 sets StoredEnergy code "7", adding seven to the second digit. Other scenes use the following base digit.

Type | Lead type | SOC type 1 | Other SOC type
---|---|---|---
1 | 1 | 1 | 1
1 | 2 | 2 | 2
1 | other | 3 | 4
other | 1 | 5 | 5
other | other | 6 | 7

BatteryInfo.getDefaultList 4120bc starts float arrays at 0015 (default), 0069 (24 V), 00bd (6 V). All 33 constants match staged apk_parity.py at float32 precision. These are profile inputs. No health formula or applied device configuration follows from them.

BatteryInfo.getList 4122f0 uses getDefaultList for empty or literal [] socVoltages and Gson otherwise. Lyh0.k 231b5c reads abnormal_notify_switch, daily_notify_switch and power_alarm_switch with true fallback. These are call-site fallbacks. HA opt-in defaults intentionally differ. See ALGORITHM_REFERENCE for threshold storage and interval logic.

## Resource and preference evidence

The compiled IntervalTime and NotifyIntervalTimes arrays (7f030001/2) both contain 1, 3, 6, 9, 12, 24 hours. Index 3 means nine hours. Keep the two selectors distinct. The alarm duration grid and clock wheels below have different units. See WORKFLOWS.md fragments 1, 2 and 7 for initial values and validation.

The three language arrays (7f030009/a/b) align at 19 entries across observed configurations. Codes are sys, en, es, fr, de, ru, it, ar, pl, fi, pt, nb, cs, ko, ja, vi, zh-cn, zh-hk, zh-tw. Lqe0.o 223b6c uses simplified Chinese, zh-Hant-HK and traditional Chinese respectively for the final three codes. System and unsupported selections fall through to system resources at 00f9. HA uses its own locale selection.

## D03–D09 control evidence

See WORKFLOWS.md for the voltage and scene selector. 417b84 and 18dd48 bind d to li_battery, o to qian_battery, i/t to their containers, m/f to regular/custom lithium and x/b/q to regular/AGM/custom lead. 411e54 returns 0 on absent firmware, otherwise parses Float without a local catch. 4180d0 compares a widened float to 1.7, so "1.10" is parsed numerically as 1.1. The initial visibility branch alone cannot establish firmware capability. 193964 also changes containers on radio selection.

4180d0 0110–01bc initializes new devices to (type,leadType,socType) = (1,1,1), restoring the three fields and list on edit. 418a4c 0007–00d6 encodes regular lead (1,1,1), AGM (1,2,1), custom lead (1,3,1 or 2), regular lithium (2,1,1) and custom lithium (2,2,1 or 2). Only custom paths serialize adapter contents. The others pass null to setSocVoltages. 40b01c persists the profile. 40b5c8 reads type, lead and SOC, then nominal voltage before curve and scene. See STORAGE.md for migration defaults.

193cc4 initializes adapter time to zero. In 193b08 DOWN schedules a 1000 ms initial delay then repeats at 100 ms. Both UP and CANCEL dispose the interval and can apply a single edit if at least 500 ms have elapsed since the stored timestamp. That timestamp is written in this release path, so the comparison does not measure press duration. 193a9c dispatches repeats. 1c730c and 2acec0 register the disposable, and when first_tip_edit_parameter is false dispose it, invoke the tip and return without editing. 1938e4 acknowledges the tip.

Subsequent edits add or subtract decimal 0.01, converting back to float. Increment at index zero checks the nominal upper bound before arithmetic. Decrement at the last index checks the lower bound. Other increments require strict separation from the previous value and decrements from the next. No general sanitization of arbitrary imported curves follows from these controls. 418a4c 0169–0183 resets the relevant adapter via 417e60. Its constants independently match the default list at 4120bc.

### Visibility after restore

Binary activity_add_no_3 XML places both chemistry buttons directly under type_rg, neither initially checked. The lead container starts visible, lithium hidden. Both custom groups and voltage containers start hidden and both first methods checked. After the firmware-dependent setup, 4180d0 00fd–0104 attaches 193964. Setting d then o at 01bc–01d5 triggers container updates on changed selection, showing lithium for type 2 or lead for type 1. The subtype restore at 01e4–02b5 can also expose custom controls. The change_type post at 0460–046d targets 18d230 0448 onward for scroll positioning. Therefore the initial 1.7 check is not a universal ban on chemistry selection or proof of tracker support.

### Device form

In activity_add_battery the nickname limit is 16, price and consumption use decimal input 0x2002 with length 8. 416ae0 0011–0077 trims all three, substitutes the MAC for blank name, resets sequence >4 to zero and updates each numeric field only if nonempty. A blank edit therefore need not clear a previous value. 411f78 and 411ff8 return string 0.0 only on null. 40b01c writes name, price and consumption, 40b5c8 restores them. Both add and edit paths serialize sequence as a string (0129 and 01ee).

### U05 correction from the alarm call site

The earlier description of a ten-minute advance reminder came from text. 195808 offers the eight presets in WORKFLOWS.md. 195a5c supplies the duration wheels. 195c28 uses selected preset seconds (zero if none) or hours × 3600 plus minutes × 60, then dismisses. 2865c4 rejects durations below 600 seconds. It submits switch 1 and now + seconds × 1000 to uploadParkClock. 28669c submits 0 and timestamp 0 for cancellation.

288164 stores that same timestamp. 288188 returns on unsuccessful response. Success updates the ParkBean. 414034 and 414094 pass the timestamp unchanged. 413e44 requires switch string 1 and strictly future time. Inactive state cancels the alarm and disposes the countdown. Active state uses 288078 and 195ff0 for immediate then one-second countdown ticks, with 196090 completion. 288188 PC 0090 or 00b5 calls setExact type 0 at expiry. From API 31, 1a39b4 checks exact alarm access and denial opens system settings. 406e5c uses alarm_notify and time_up. No ten-minute subtraction occurs on this path.

### Per-device preferences and map controls

1bb030 selector 12 initializes the first address through BatteryInfo.getMac (412018 → 2afff4). Tab callback 1934c0 at 0086–0094 formats the selected address the same way and rebinds 2893a4. 288dd0 writes switches and changes dependent control visibility. 28928c unregisters and disposes. The colon-delimited suffix here differs from compact removal keys in 1e7e68. For a conventional full-length address, those eight removal calls do not target the same preference strings. DAO deletion formats the MAC separately. Do not assume app preferences vanish on re-add.

N01–04 use boolean defaults true and independent index defaults 3. 288f3c opens the selectors. 191100/29d558 store indices and 289664/2895d4 directly index the resource array without a local bounds check. Translate index to hours only once. 231b5c applies strict cooldowns.

N05–07 default on and 0.6/0.8. Compiled fragment_setting view 7f0a033a specifies rsb_min_interval 0.2. Lm81 27217c array d at 006a index 17 resolves 7f0404f9, read at 42958c:0060–0066. 2893a4:00d1–00df configures [0,1] with this gap. 42a490 replaces the first operand with min before taking max with the second, so reversed values initially collapse. For too small a gap it lowers the first if left room exceeds right room, otherwise raises the second. It rejects out-of-range results. 428c04 and 42a490 call 26445c to store two floats. A percentage label does not establish integer storage.

N08 defaults true and posts 44 on change. 408e48 returns true if any address in Lrx.c has GPS enabled. 1c4378:068c and 1c5f70:00c6 gate trip GPS queries by device. This is separate from G07 camera selection and the global gps_lock_tip checkbox. G06 value 2 is directly observed on change, with no default established by that write.

### U06 — Firmware Update and local upgrades

U06 is an Android maintenance action with no HA options default, value range or firmware file to migrate. D15501 reports a device observation. In 19a258:035e–038c the app saves that observation and conditionally emits event 7. In the saved single-device flow 41e82c and 2ac124 use connection and cached version (at least float32 2.2) to check for an offer. The separate selection and transfer path is documented in PROTOCOL_SPECIFICATION.md. The 1.7 staged configuration guard is unrelated to the 2.2 offer threshold.

STORAGE.md identifies two more version-cache writers using upgrade metadata. Never promote an offer to an observed version. Local release scope excludes offer retrieval, file selection, flashing and maintenance traffic. On an HA software upgrade preserve entry identity, options and per-entry history. Keep saved version evidence distinct from settings and require a fresh read before any separately enabled configuration transaction. No migration or firmware transfer was performed. See PROTOCOL_SPECIFICATION.md, U06 file preparation and limits of verification. Device-side verification remains open.

### HA profile implementation

Keep discovery identity, registry labels and monitoring settings independent of Android profile metadata. The scene selector evidence at 4174e8 and 19256c distinguishes an empty scene (first 12 V choice) from an unknown saved selection (no matching selection, no write through null q). Require explicit selection on an unconfigured HA entry. Preserve unsupported legacy combinations under app_profile_legacy_review. D05–07 map the seven numeric tuples to named options. D08–09 restore catalogued defaults or the eleven saved values on the original voltage, validate edits and require an explicit preview confirmation. Do not treat profile previews as device SOC calculations or evidence that a tracker applied a curve. Existing monitoring algorithms remain selected independently. The separate local profile supports 24 V even though legacy calculated ranges cover 6/12 V.

### Provisioning, map selection and trip metadata

The following details supersede the inherited defaults above. Offsets refer to classes.dex. Run configuration_operands.py with the private evidence root to check selected constants and branch operands.

* D10–11. 416648:012e–015a restores consumption and price. 416ae0:003b–0077 skips each trimmed empty edit independently. Getters 411ff8 and 411f78 substitute "0.0" only for null. 40b01c:004b–0063 stores strings, 40b5c8:0053–0077 restores them. Add and edit include both values, and 1b9f0c:00c4–00d4 copies them on matched update. No numeric range check on this save path beyond the existing input restrictions. See ALGORITHM_REFERENCE.md for actual consumers.
* D12. 416ae0:002d–0038 resets only values above four to zero. Sender stringifies the result. 40b01c writes both index_of and seq. 40b5c8:001f–0029 then :00d5–00df restores seq last. 1f7a44:0000–002a admits only 1 through 4 to the address list in input order. The separate is_single test is true for empty input or no sequence above one, even for multiple rows with sequence one. An out-of-range high value can set multi mode despite failing admission. The second pass at :0057–011a reuses connections by address, inserts null for new addresses, disconnects removed entries and prunes their list membership. The map collapses duplicate keys. HA config entries keep stable identity without a sequence filter, slot migration or renumbering.
* G06. 41b930:00dd–0105 stores map=2 and emits event 34. 41bc74:001b–0059 selects the icon and brings the map to front before checking page one. On that page it removes a listener if the map exists, refreshes with 41be60 and requests registration via 21c4e8. See 21cc6c for listener removal. No saved HA map preference to translate. Missing evidence for Android cold-start default or other choices is tracked separately.
* T01–02. TravelBean 414edc leaves integer fields at zero. 1bb030:01e1–020a restores type 1 to j, 2 to i and otherwise k. 41f544:0086–00e7 stops with a message if none selected. The three checks assign k=0, j=1, i=2 in this order. Purpose uses array 0x7f03000e. 41f314:0078–008d builds unchecked tags. On restore 414e20 checks only the index matching purpose. 2a5804:0008–0020 marks only the tapped index. Save scans from zero and takes the first checked index, preserving the prior field if none match. Thus zero is also the first purpose index on model restore.
* T03–05. 1bb030:0181–01d8 fills nonzero fees to one decimal and binds remarks. At 41f544:000f–0062 the two trimmed fees are parsed as floats with zero for empty input. No parse fallback for invalid nonempty text is visible here. Trimmed remarks replace the previous string even if blank. The constructor initializes remarks to empty. Fee and text assignment precedes the radio validation. A rejected submit does not reach the persistence block.
* T06. 414b74 and 414c9c return "0.0" on null. 41f544:0065–0083 recomputes the total. 40e698 and 40ec90 write and reload the fields as type, purpose, parkingRate, roadToll, remarks, fuelFee and totalFee. See api-29 for the local-before-remote edit order. These are trip records, with no new HA option or migration key. Preserve existing history and options without sending GPS, fees or notes.

### Monthly export, charts and parking (U01–05)

* U01. 41ce10 obtains the default Calendar. 41ce34:000a–001e sets day one and hour, minute and second to zero without explicitly clearing milliseconds. 41cff8:000c–0039 seeds Lxx0 from this calendar with both flags false. 259cc0:0016–0031 builds twelve month items. 259b04 moves one year back or forward, suppressing forward when the formatted year matches the current year (220228). 413d10 compares month time to now. 194cec:0284–0294 disables future ordinary items. The year callbacks 2acc54 and 2accbc return immediately. Selection 190e3c:0007–0025 dismisses the dialog and passes time and all flag to 2acc68. The latter uses the time twice, ignores the flag and refreshes the label. No durable export preference is written here.
* U02. 41ce34:0036–005d stops at the first sequence one. Empty list disables export. Adapter tag 28 at 190f08:000f–0042 clears all checks, selects the tapped row, enables export and refreshes. 41cff8:0044–00ac returns on empty or exhausted input. Only unchecked rows loop. The first checked address and calendar go to selector 12 and one subscription before return. See WORKFLOWS.md Month export for four queries and sensitive workbook fields. 28b20c:0007 handles errors through the activity. Success at :0011 checks file existence before sharing. No chooser or file transfer was executed. HA history_calendar explicitly takes an entry and month, and test_history separately accesses recorded events. Neither action replicates the Android workbook or exports phone locations.
* U03. 423ee4:0033 loads 0x7f030007. C starts at integer zero (one day). 425930 ignores unchanged choices, otherwise writes the index and changes the window. See STORAGE.md for 1, 3, 5 day selection, inverted reset and fixed-day risks. HA uses local calendar days and paged samples instead of reproducing this error. There is no saved HA chart index to migrate.
* U04. 424b84:0028–0033 installs the pager at zero with swipe disabled. 4249e0 feeds the three pages. 2bcb90:0052 reads voltage, 28e228:0045 power and 29b5a8:0045 temperature. 4252fc assigns a supplied device to slot zero or uses sequence minus one with visible slots 1–4 checked. 4255fc passes the four checkbox states to each chart. Keep HA series selection explicit and entry-scoped with voltage as default. Use HA native chart composition for multiple devices. No Android display slots are required to obtain local measurements.
* U05. 195808 preselects 1800 seconds. That selection alone creates no timer. See U05 correction for submission, cancellation and expiry. Staged parking.py accepts existing 1440 minute durations and 600 second advances while new timers max out at 1439 minutes and signal at expiry. The production integration does not install the staged timer. Defer a separate user-created HA timer because expiry relies on a user parking session and supplies no battery alert measurement. No migration of saved battery alarm thresholds is indicated.
