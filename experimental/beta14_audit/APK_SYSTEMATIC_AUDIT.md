# Battery Tracker Plus 1.4.4 — systematic APK inventory and HA gap register

Audit date: 16 December 2026 (Bahrain). Source: original split APK version 1.4.4, version code 29. GitHub comparison baseline: `ad46a03aa578213bca2064c5b0084834ff6b8a02`. Bluetooth reliability expressly excluded; this is static analysis, not a live validation or production release.

## Verdict and scope
The full DEX definition inventory is complete, along with manifest, resource and split-file inventories. Every identified application activity, fragment layout, database table, declared vendor API method and distinct D155 string literal has been assigned a workflow/disposition. This is a systematic **surface and reference inventory**, not proof of complete behavioral reverse engineering. R8 merges unrelated SDK/application methods into some obfuscated classes (for example Lqd0), so class ownership cannot be inferred from names or call proximity alone. The 2,731 unattributed unnamespaced classes remain unclassified by this heuristic; the semantic audit of every obfuscated method and native library is not complete. Do not claim a percentage of entire APK functionality. No new hardware or manufacturer evidence obtained.

## Source verification
- `classes.dex` SHA-256 `06940009468eb2c9c3c984311a2ad1a2e20b2c6a705062349ae7055e7ed01c38`
- `classes2.dex` SHA-256 `82bbdf589e5d2a2e0c384b43d813521b85ca210319391da3892484dc44d238d6`
- `resources.arsc` SHA-256 `e47c3490b6be29fa9e6d9ea29acd9f09c528dc48e072063bcb5b9bfbd915627c`
- `AndroidManifest.xml` SHA-256 `626c584ae4989eddd84c9dabcb764cefc21651a67cb905811946307e5c62505c`
- `Battery-Tracker-Plus_1.4.4_apkcube.apks` SHA-256 `353477dc9286e3e227abf0eb9b5e7cb87befbb3cc839aac4c28d9d5431d05cd2`

## Coverage measurement
| Inventory | Count | Result |
|---|---:|---|
| DEX files | 2 | Both indexed |
| Class definitions | 12,468 | 12,468 indexed |
| Method definitions | 72,835 | 72,835 indexed, including exact parameter/return signatures |
| Methods with code items | 68,602 | Instruction-width/reference scan, zero parser errors |
| Named app namespace classes | 163 | Inventoried |
| Obfuscated classes | 2,982 | 251 application-link candidates; 2,731 unattributed |
| Other namespace classes | 9,323 | 64 linked candidates; 9,259 unattributed (not all independently proven SDK) |
| Manifest app activities | 27 | All assigned to workflows |
| Fragment layouts | 20 | All assigned to workflows, direct layout-reference evidence |
| App broadcast receivers/services | 3/1 | AlarmReceiver, LanguageReceiver, PhoneReceive; BleService |
| App database tables | 11 | All schema literals recovered and mapped |
| ApiStores declared methods | 37 | All classified; 17 distinct methods have direct invoke sites in scan |
| D155 literal strings | 13 | All referenced and dispositioned; not proof of every possible dynamically built opcode |
| Resource entries | 6,093 | Indexed; 537 strings, 201 layouts; heuristic 227 domain-resource candidates, 158 with const references |
| Split APKs | 9 | All members inventoried; no additional DEX outside base.apk |
| Native shared libraries | 6 | Inventory only; no native semantic analysis; filenames indicate barcode, image/graphics, analytics support, not proof of absence of application protocol code |

Third-party framework/SDK behavior is not a HA parity requirement. Android lifecycle, system permissions, native UI mechanics, analytics, vendor cloud/account/registration/feedback and firmware distribution are mapped as boundaries/adaptations, not silently replicated. Do not extract or transmit identifiers, tokens, location or support records to manufacturer endpoints.

## Application activity register (27/27)
| Activity | Workflow | HA disposition |
|---|---|---|
| BleTipsActivity | Connection/permissions help | HA adaptation; Bluetooth reliability excluded |
| LanguageActivity | Language preference | G05; localization incomplete |
| AddNoActivity | Device onboarding, scanned/manual serial, vendor check | D01/D13; vendor authenticity boundary |
| AddNo2Activity | Onboarding/profile selection | D03–D09; saved versus observed context |
| AddNo3Activity | Battery profile and custom curve | D03–D09; guarded writes, full readback unproven |
| ShareActivity | Month/device workbook export | G14-09; four sheets, monthly queries |
| UpgradeSingleActivity | Single-device firmware maintenance | U06; unsupported live update until vendor evidence |
| UpgradeActivity | Device firmware selection | U06; unsupported live update until vendor evidence |
| FeedBackActivity | Feedback, optional diagnostics and photos | G14-17; local support adaptation |
| HistoryDesActivity | History interpretation help | G14-13; help text is not the daily-warning predicate |
| ChargeDesActivity | Charging interpretation help | G14-03; candidate assessments, vehicle-specific cautions |
| CrankDesActivity | Cranking interpretation help | G14-03; candidate assessments |
| WebActivity | Web content, privacy/terms/help | HA documentation and consent; vendor cloud excluded |
| TripLogActivity | Trip units and currency | G01/G03/G04/T06; explicit MPG convention |
| BatteryActivity | Battery detail | Live monitoring and TG2 configuration |
| SeekDetailActivity | Parking location detail | G14-12; source-attributed location |
| TripDetailActivity | Journey details, metadata and location | G14-04/08/12/15; no inferred GPS |
| HistoryActivity | Date/device/series history chart | G14-06/10/13/14 |
| StepActivity | Three guided charging stages | G14-03; distinct idle/high-speed/ripple workflow |
| ChargeActivity | Charging results and tests | G14-01/02/03 |
| CrankActivity | Cranking results and tests | G14-01/02/03 |
| AboutActivity | App information, help and policies | G14-17; local diagnostics/docs, no vendor submission |
| BarcodeScanningActivity | Serial number scan | D01; HA discovery alternative |
| AddBatteryActivity | Edit device parameters | D02–D11; local save and physical write distinction |
| FlashActivity | First launch and consent | U07/U08; HA setup/permissions adaptation |
| MainActivity | Main tabs and selected-device ordering | G08/D12; G14-16 separate visibility |
| SuperSeekActivity | Find vehicle | G14-12; location opt-in |

## Fragment register (20/20)
| Layout | Direct class reference | Workflow |
|---|---|---|
| fragment_add_no2 | Lo4; | Onboarding profile (D03–D09) |
| fragment_alarm1 | Ld5; | Parking presets (U05) |
| fragment_alarm2 | Lf5; | Custom parking duration (U05) |
| fragment_battery | Lre; | Single battery overview |
| fragment_battery_much | Lve; | Multi-device overview / visibility (G08/G14-16) |
| fragment_device | Llx; | Device management (D12/D13/G14-05/16) |
| fragment_seek | Lug1; | Parking location/timer (G14-12) |
| fragment_setting | Lph1; | Preferences / support (43-item register/G14-17) |
| fragment_soc | Ltj1; | SOC history (G14-10) |
| fragment_step1 | Lql1; | Idle charging stage (G14-03) |
| fragment_step2 | Lrl1; | High-speed charging stage (G14-03) |
| fragment_step3 | Lsl1; | Ripple stage (G14-03) |
| fragment_super_battery | Lrn1; | Battery parent navigation |
| fragment_super_charge | Lsn1; | Charging presentation (G14-01–03) |
| fragment_super_crank | Lvn1; | Cranking presentation (G14-01–03) |
| fragment_super_seek | SuperSeekFragment; | Multi-vehicle map (G14-12) |
| fragment_super_trip | Lbo1; | Trip summary (G14-15) |
| fragment_temp | Lxp1; | Temperature chart (G14-10) |
| fragment_trip | Let1; | Trip browsing (G14-07/08/15) |
| fragment_voltage | Lk02; | Voltage chart (G14-10) |

## Database register (11/11)
| Table | HA disposition |
|---|---|
| crank_test_table | G14-01/02/03: persistent positive cranking history and test context |
| charge_test_table | G14-01/02/03: persistent positive charging history and test context |
| real_time_table | Live monitoring; HA state/recorder rather than cloud queue |
| battery_info_table | D01–D13/G14-05/16: local settings, identity, ordering, visibility |
| HistoryUpload | G14-14: local pending evidence, not cloud upload |
| History | G14-06/10/13/14: measurement archive and time provenance |
| trip_table | G14-04/07/08/12/15: journey metadata, map and summary |
| GPSLocation_Table | G14-12: opt-in external location source, no automatic phone attribution |
| Version_Table | U06: firmware candidate/status; no unsafe maintenance |
| Record_Table | G14-13: historical daily warnings |
| Trip_Point_Table | G14-04/08: start/stop and raw motion evidence |

DBHelper.onCreate at 0x40ac14 supplies the schema; full SQL and offsets are in database_schema.json. Upgrade methods from versions 1 through 10 show schema evolution; HA should preserve legacy local stores with explicitly tested migrations rather than copy Android SQLite.

## Cloud interface register (37/37)
All declarations are inventoried by category; direct invoke sites for 17 names are in workflow_register.json. The other 20 are declarations with no direct matching invoke in this scanner, not proof of unused runtime paths. All are vendor service boundaries. No server calls performed.
- **Identity/account/vendor verification:** checkMac, emailLogin, sendLoginAuthCodeMail, signInThird, listDevice, add, edit, remove
- **Device display synchronization:** addShow, getShow, listShow, removeShow
- **Battery/version and firmware:** checkUpgrade, getVersion, uploadMacInfo, uploadSoc
- **History and synchronization:** getAllData, getMoreHistory, getSyncTimestamp, uploadHistory, uploadSync, getBatchStatus
- **Cranking/charging:** getLastCrank, getLastCharge, uploadCrank, uploadCharge
- **Trips:** calTrip, getTrip, getPage, uploadTrip
- **Parking:** getParkByMac, uploadPark, uploadParkClock, uploadParkImg
- **Support and generic upload:** checkLog, feedback, upload

## Protocol literals (13/13)
| Literal | Disposition | Direct bytecode reference |
|---|---|---|
| `D15501` | Version response; local candidate decoder | Lo7; run 0x19a258 +02c8 |
| `D15502` | Vendor authenticity/authorization-write response; no automatic writes | Lo7; run 0x19a258 +043a |
| `D15503` | Stored cranking; FF no-data candidate; positive data pending | Lo7; run 0x19a258 +046f |
| `D1550401` | Charging stage 1 response; explicit supervised action | Lo7; run 0x19a258 +04cb |
| `D1550402` | Charging stage 2 response; explicit supervised action | Lo7; run 0x19a258 +04ed |
| `D1550403` | Charging stage 3/result; positive evidence pending | Lo7; run 0x19a258 +050f |
| `D15505` | History data/range; header used for progress; complete offset body missing | Lo7; run 0x19a258 +01e2 |
| `D15506` | Stop-reading-history response; not an authorized new transmission | Lo7; run 0x19a258 +05ae |
| `D15507` | Real-time data | Lo7; run 0x19a258 +0124 |
| `D15507FF` | Special real-time result/status branch; do not create telemetry from sentinel | Lo7; run 0x19a258 +05cf |
| `D15508` | Battery type/configuration write response; not full curve readback | Lo7; run 0x19a258 +03fe |
| `D15509` | Clock-related follow-up in version branch, uses currentTimeMillis; no automatic clock changes | Lo7; run 0x19a258 +02eb |
| `D1550F` | Maintenance path, effect unverified, disabled | Lw2; run 0x18e5fc +01f5 |

The D15509 version branch calls currentTimeMillis and an integer-byte helper before writing; the clock effect and synchronization reference are not independently established on hardware. D15506 is logged as stop-reading-history response; do not add unvalidated writes merely for parity. D15502 and D1550F remain separate restricted paths. No new clock, authorization, flash, erase, configuration or maintenance commands approved by this audit.

## Newly resolved details and new gaps
### G14-09 workbook closure
The original resource table gives filename pattern (share_file_name) and four named sheet templates: History Report, Cranking Report, Charging Report and Trip Report (0x7f12026f–0272). Lne.a at 0x1b6d34 references all four resource IDs in the workbook-writing workflow. Monthly history is established by HistoryDao.queryByMonth; CrankDao.getAll, ChargeDao.getAll and TripDao.getAll use Lne0.B (yyyy-MM), distinct from Lne0.F (yyyy-MM-dd). This corrects the earlier report's day-based interpretation for these particular methods; day/month calendar browsing remains a separate workflow. Exact legacy formatting is not required for XLSX adaptation. No new backlog item.

### G14-12 map locking
Resource strings lock_tips_lock (0x7f120164) and lock_tips_un_lock (0x7f120165) describe keeping the current position and parking positions of all vehicles inside the map's visible area versus releasing that constraint. SuperSeekFragment.q (0x41be60) calls getFiringBatteryList, getLatitude/getLongitude, GoogleMap.addMarker, CameraUpdateFactory.newLatLngBounds and animateCamera (units 0000–00e4). This confirms marker/fit-bounds behavior; precise camera update cadence and user gesture semantics remain unverified. Implement optional fit-all of explicitly authorized positions; do not claim exact gesture lock or other map provider parity.

### G14-16 non-destructive removal from overview (new)
Resource remove_tips at 0x7f120249 explicitly distinguishes removal from the homepage from delete_tips at 0x7f1200c0 (data cleared). Lve.w (0x1bfb68, 002e) references remove_tips, logs HomeRemoveClick and instantiates Lqd0; Lqd0.b (0x21c820) changes sequence through BatteryInfo.setSeq and BatteryInfoDao.replace, compacts order and calls ApiStores.removeShow (00f2), rather than deleting history. Llx.onClick (0x1f6cd4, 0081) uses delete_tips and separate callback. MainActivity.t (0x411b64) updates seq and replaceAll. This is independent of destructive G14-05. HA native device/entry visibility can substitute where adequate; TG2 should offer an explicit non-destructive display selection/order if needed without deleting entries or archives. Test hide/show/reorder and removal isolation. Never infer deletion permission from a visibility action.

### G14-17 local support/diagnostics workflow (new)
FeedBackActivity.onClick (0x41c7a4, 000f–0063) reads and validates description/email, dispatches Ld70.c; it also shows a separate diagnosis consent dialog (00cd resource diagnosis). Categories in the resource table (0x7f120121–0124) are function advice, connection abnormal, data abnormal and other questions. onActivityResult (0x41c768) references images. Lmf.handleMessage (0x1c1024) includes permission, device, connected-device and nearby BLE diagnostic checks, and a result dialog (0087). Ld70.c (0x211400, 00eb) invokes ApiStores.feedback with report fields/optional multipart photos. Lsr0.d (0x247c48) builds diagnostic header. Native HA diagnostics already exists; do not claim it is absent. Complete a local redacted support-export path and documentation linked from TG2; no cloud submit, live scan/recovery investigation or automatic inclusion of identifiers/credentials/GPS. This is a functional HA adaptation and is lower priority than core parity. Test redaction and deliberate download. No actual feedback sent.

### Onboarding, help, privacy and guided testing
AddNoActivity.onClick (0x41986c, 0050/0090) validates address format and calls checkMac; AddNoActivity.s (0x419c0c, 0016) references the vendor authenticity message. Do not claim a local authenticity decision from an unauthenticated advertisement or reproduce vendor lock/authorization operations. StepActivity.l (0x41b2a4, 000c–004f) creates three stage fragments. Resource step_1/2/3 titles confirm idle, high-speed and diode ripple. Use vehicle-specific instructions rather than copy car accessory/RPM advice to motorcycles without validation. ChargeDesActivity, CrankDesActivity and HistoryDesActivity are help screens; their advice is not the same as historical warning or gauge predicates. Help, About, first-use terms and localization belong in documentation/HA native preferences. These refine existing requirements, not additional tracker commands.

## Consolidated implementation register
43 original configuration items remain the authoritative configuration denominator. The following 17 work packages supplement/refine them; they overlap and must not be counted as 60 distinct APK features. Production implementation has not been changed by this audit.
| ID | Requirement |
|---|---|
| G14-01 | Persistent cranking/charging archive |
| G14-02 | Per-test profile and time provenance |
| G14-03 | Status labels, curve fidelity, guided charging |
| G14-04 | Journey motion fields |
| G14-05 | Entry removal lifecycle |
| G14-06 | History calendar |
| G14-07 | Journey day/month navigation |
| G14-08 | Journey reconciliation and metadata preservation |
| G14-09 | Four-sheet workbook and downloadable exports |
| G14-10 | Tracker-history chart and preferences |
| G14-11 | Opt-in user-visible notification delivery |
| G14-12 | Find vehicle and attributed location |
| G14-13 | Daily historical warnings |
| G14-14 | Pending evidence and retention |
| G14-15 | Trip filters and aggregate statistics |
| G14-16 | Non-destructive device visibility distinct from deletion |
| G14-17 | Redacted local support and diagnosis bundle |

## Remaining genuine blockers
- Semantic attribution of mixed obfuscated code and complete behavior proof for all 68,602 code methods are not achieved by indexing. This is an explicit limitation of the scope, not an invented 100% app behavior claim.
- Hardware: complete nonzero-offset body with corroborated order/cadence/time; positive stored cranking and charging, genuine journey boundaries/discontinuities; physical profile and full curve readback. No fabricated timestamps or data.
- Vendor: compatible firmware, integrity/provenance and recovery, exact manufacturer gallon convention, complete alternate map provider set and server-side behavior. Vendor cloud/account/analytics are intentionally excluded from local HA parity.
- Scope decisions: retain local-first HA adaptations (XLSX, external location opt-in, explicit correct MPG unit conversion, local diagnostics); no Bluetooth reliability changes, no automatic writes, no restart.

## Implementation handoff
Prioritize deliberate local saves and retention/migrations; persistent test archives and context; history/calendar/reconciliation/charts; journey metadata/aggregates; notifications/parking/exports; TG2 controls and verification. Gate every feature that depends on hardware evidence. Preserve existing HA/TG2 settings and styling. Audit completion at inventoried surface level is not a tested Beta 14 candidate. No production edits or regression/hardware tests were executed.

## Reproducible outputs
- methods.tsv: every defined method, signature and code offset, including bundled libraries.
- full_dex_index.json: every class, direct call and app-link signals, API invocation and protocol literal references; zero parser errors. A resource match means const/31i to a selected resource ID, not full dataflow or runtime reachability.
- app_link_method_index.json: named app and directly connected unnamespaced class method/call detail (a narrower subset than full index).
- workflow_register.json: all 27 activities, 20 fragments, 11 tables, 37 API declarations, 13 literals and 43 configuration entries.
- manifest_inventory.json, resource_inventory.json, database_schema.json, split_inventory.json: extracted source inventories.
- SHA256SUMS.txt: hashes of all audit deliverables.
