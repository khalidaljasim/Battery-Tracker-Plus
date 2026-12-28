# Activity evidence

Unless specified, offsets are classes.dex code items. BaseActivity.onCreate 4108c4 invokes j for binding then l at 011b and 0133. These findings cover direct Android actions. Connected fragments, adapters, persistence and network completion are distinct scopes.

Index | Evidence | Direct behavior | HA disposition
---|---|---|---
0 | 419f0c,419ffc,41a1a0 | Binds five illustrated help items. Question opens localized help through WebActivity.p, service click records ServiceLine analytics. | Android UI not applicable. Retain user-facing connectivity help in documentation without analytics.
1 | 41cbfc and 190f08 0043–00b8 | Reads language labels, codes and descriptions. Current selection is a no-op. Otherwise clears previous selection, marks new one, persists language_code, applies Lqe0.O, updates notification and reopens Main after finishing activities. | HA owns language selection. Coverage of translations remains separate.
2 | 41986c,4197b4,419b9c,419bd4,419c78 | Scanner requests camera permission. Request 111 type 1 uppercases text and bounds cursor to 12. Manual entry trims, uppercases, requires length 12, formats with Llv1.h 2afff4, matches six colon-separated hex octets, rejects DAO duplicate before checkMac. Resume/pause post 39 true/false. Refresh checks 6000 ms, adapter, location and scan permissions then posts 41. | Partial. config_flow.py 296–320 and 353–388 uses discovered address, case-folded name matching and unique ID rejection. No vendor validation claim.
3 | 4174e8 0000–00bb,01db–02ef | Loads serialized info. New flag and saved scene and voltage affect selection, with 6,12,24 represented separately. | Check saved selection on edit versus new entry and unsupported combination fallback.
4 | 418a4c 0014–0114,418f18,417e60 | Selector q changes visibility and selection for chemistry and custom modes. Next writes type, lead type, SOC type and serialized custom table into BatteryInfo. New device opens AddBattery. Editing returns info via result and finishes. | Stage has profile encoding. Validate edit persistence and reset before migration.
5 | 41ce34,41cff8,41d164 | Initializes day 1 at hour/minute/second zero, preselects the first sequence 1, disables export when no devices. Export skips unchecked rows and dispatches only the first checked address on IO with main-thread results. Dismisses showing dialog on destruction. | Stage needs per-device selection, calendar boundaries, cancellation and export schema verification.
8 | 41c7a4,41c768,41cad4,41ca58 | Submission checks trimmed content and email, handles categories and diagnosis prompt. Result handler takes images. Scan callback checks CONNECT, deduplicates devices and collects name/address/RSSI. Teardown removes callbacks and checks SCAN before stopping. | Vendor feedback not applicable by default. Only user-requested redacted diagnostics.
9 | 41b0e8,41b174,41b1cc | History help binds his_des and white background. Below 600 dp requests orientation 0, otherwise −1. | Android display policy not applicable.
10 | 41a808,41a86c | Inflates activity_charge_des and sets charge test title. No command in either method. | Android help shell not applicable. Evaluate instructions separately from test actions.
11 | 41ae98,41af28 | Binds activity_crank_des and cranking test title. No acquisition in these methods. | Android help shell not applicable.
12 | 41fc10,41fa68,41fb88,41fbf0,41fbb4 | Starts with title and URL extras, loads URL, installs client callbacks and enables JavaScript and DOM storage. New intent reruns l. Removes views and destroys WebView at teardown. | Android WebView not applicable. No embedded browser needed.
13 | 41d440,41d7e8 | Reads four integer preferences defaulting to zero. Writes distance km/miles, temperature C/F and consumption per 100/MPG as 0/1. Currency choices 0–13, then event 23. | HA units need explicit conversions. Preserve travel preferences separately from raw battery measurements.
16 | 41f544 | Parses nonempty parking and toll floats, uses zero for blanks. Stores remarks and formats total including fuel to one decimal. Requires a classification, stores type 0/1/2, handles purpose, replaces local trip and prepares upload. | Local edits and classification need validation. Do not upload location.
18 | 41b2a4 | Three pages, offscreen limit 3, user swiping disabled, reads mac extra. | Sequence belongs to test controls rather than a pager.
19,20 | 41a378,41a9f4 0029–0043 and 41a798,41ae28 | Both device lists skip parsed StoredEnergy and nominal string 6. Event 6 sets selected status for matching MAC when data equals 100. Popup selection via 41a5c0/41ac4c, event unregister via 41a770/41ae00. | Enforce test eligibility independently of telemetry support. Check direct service calls as well as UI.
21 | 41c158,41c248 | Opens privacy, terms, questions or feedback. Three uptime slots and a 1000 ms comparison on copyright expose crash/log file chooser. | Android-specific links and logs not applicable. Keep support output redacted.
22 | 4161bc,4161ec,416258 and classes2.dex 8cab8 | Enables beep and vibration. Uses first scan display value, rejects empty input, requires twelve hexadecimal characters by full Matcher.matches. Stops analysis and returns type 1 and original string via result −1. | Camera not applicable. Test local identity normalization separately.
24 | 410ef0,2123ac,18d230 022a–0239 | Duplicate launcher intent outside task root finishes. Existing privacy flag opens Main. Otherwise shows noncancelable dialog. Decline dismisses and finishes. Accept sets flag, starts Main, launches background identity and analytics init, finishes. | Android consent screen not applicable. HA must remain local.

## Identity boundary

AddNo network callback 1947ac selects tag zero. 1948e4 00a9–00bd passes a Boolean derived from response valid to 419c0c, which either opens AddNo2 with info or shows a toast. 1947fc handles transport failure separately. Neither valid local syntax nor continuation through an error path proves authenticity. Do not implement vendor credentials or remote checks from this evidence.

## Other activity entry points

Index | Evidence | Direct behavior | HA disposition
---|---|---|---
6 | 41e5d8,41e82c,41ed9c,41e7ec | Single upgrade reads mac and saved version, subscribes to version/connection updates. Requires non-null Lnf with d true before calling e. Destroy clears work, calls cancellation and unregisters. | Hardware dependent. No installation requested in tests.
7 | 41dbb0,41e028,41dfb8 | Multi-device upgrade populates slots from battery sequence. Matches version and connection events to addresses and selects among four layouts. Unregisters on destroy. | Maintain per-device version evidence. Android layout not applicable.
14 | 419e80 | Passes serialized info and isDetail true into Lre. | Trace fragment separately. Device detail uses an HA entry.
15 | 41b3c0 | Passes info and lat/lng doubles defaulting to zero to Lug1. | Do not interpret missing coordinates as an actual location.
17 | 41afdc,41b07c,41b0ac | Initializes chart with extrema enabled and supplies BatteryInfo on start. Orientation policy uses 600 dp break like history help. | Preserve extrema and selected-device separation. Android orientation not applicable.
23 | 416648,416ae0 | Reads form and info. Save trims device name, resets sequence above four to zero and applies nonempty fuel fields. New-device branch reverses the curve list before serialization. Add and edit call different vendor methods. | Verify profile round-trip and preserve local names without vendor registration.
25 | 4112b0,411538,41175c | Sets four-page offscreen limit and disables user swiping. Calls Llv1.v directly and registers event subscriber. Resume evaluates Android permissions and manages prompt. | This second activation path means iBeacon is not required for all starts. Use HA entry startup.
26 | 41b478,41b508 | Activity binds content and invokes base display setup. | Review seek fragment separately from shell.

Event 30 extended profile worker Lqa.run 1aa5fc 016a–0193 sends first segment with Lrx.f, then sends second only on true. Keep this manual edit path distinct from timed automatic profile sequencing.

### Resource and callback checks

Activity 0 uses paired five-element title/text arrays 7f030006/5 at 1c7888 PCs 000c and 0019. The 13-element activity_ble_tips has no inline click actions. 419ffc registers the two actions above. See CONFIGURATION_REFERENCE.md for activity 1. Charge, crank and history description layouts each contain two nodes without inline actions.

Activity 2 result 40 forwards result/error, 42 parses JSON addresses and removes colons (419a8c). AddNo2 417af0 sets model and identity flags then posts 38. AddNo3 4180d0 0028–0038 widens a float firmware version for a double comparison against 1.7. Confirm which controls this affects and test adjacent float values.

### Fragment register

Row | DEX evidence | Observed action | Remaining comparison or check
---|---|---|---
0 | 193840,193874,19389c | Lo4 registers on start and unregisters on stop. Event 38 refreshes a non-null adapter. | Trace identity persistence in HA config_flow.py.
1 | 195808 | Two-column grid offers 1800 (selected), 2700, 3600, 7200, 10800, 14400, 21600 and 28800 seconds. | Trace alarm scheduling and cancellation before exposing durations.
2 | 195a5c | Clock wheels use padded hours 00–23 and minutes 00–59 with listeners. | Check next-day rollover and storage.
4 | 1bd660,2af9a4 | Four device slots evaluate individual voltage cutoffs. | Compare custom curves with staged history_view.py per ALGORITHM_REFERENCE.md.
5 | 1f6cd4,1f6ee4 | Collect checked addresses for deletion confirmation or choose add. Refresh clears checks. | Compare HA removal with local and remote deletion scope.
6 | 286fd0 0101–0117,287650 | Active clock requires open switch and future timestamp. GPS lock tip exists. | Trace permission and map fallback.
7 | 2893a4,288dd0,289664,2895d4,42a6b8 | Per-address daily, abnormal, power and GPS switches default on. GPS posts 44. Power defaults 0.6/0.8 within 0–1. Range widget rejects span ≤0 or gap outside [0,span). | Compare actual persisted values, frequency and alert delivery.
8 | 28e228,28e428,407f3c,28dfc4 | Up to four power series. Day windows 1/3/5 use inclusive X slots 0–720/2160/3600 and stride 30/720/720. | Check day boundaries and extrema against staged history.
9 | 293664,1c2734,293394 | With activity, send D1550401 through Lrx.g without waiting. Timer selects page 1. | Verify cancellation and late notifications.
10 | 293968,1c2734,293394 | Send D1550402 under same conditions. Timer selects page 2. | Verify cancellation and late notifications.
11 | 293c38,1c2734,293394 | Send D1550403 under same conditions. Timer finishes activity. | Check persisted result independently of completion.
13 | 297464 | Help or Lnf.d prerequisite to opening StepActivity with address. | Trace disconnected behavior and result.
14 | 2978a4 0003–002f | Crank chart 24 V type 1 spans 19.2–32, others 16–32. Otherwise type 1 spans 9.6–16, others 8–16. | Separate display bounds from classification.
16 | 2984c8,298ba0 | Fewer than 20 trip rows exhaust page. Refresh resets pagination. | Check ordering and duplicate timestamps.
17 | 29b5a8,29b7e4,2b0160,2b0128 | unit_temp zero displays Celsius, otherwise float times 9/5 plus 32 Fahrenheit. | Check HA native units and rounding.
18 | 2a6294,2a6c04 | Location and date popup supply trip time range and address to Lbo1.u. | Trace query limits and timezone.
19 | 2bcb90,2bcdac | Voltage series reads getVolt and uses V. | Check scaling and limits.

### AddNo callback closure

41986c 0068–0074 formats with Llv1.h then calls 40b3f8. A first row from exact mac equality means duplicate. A caught query error returns false. 0090–009d attaches Lz4 constructor 1947ac (selector zero). Raw packed switches at 1948e4 PC 0004 and 1947fc PC 0002 target 00a9 and 0009 respectively. A delivered response proceeds unless valid equals string "0" (constant receiver, inverted result, so a null field also proceeds). On error, after superclass handling returns, s(true) also proceeds. 419c0c true launches AddNo2 with info, false shows a long toast. This is not proof that every HTTP failure reaches the callback. 419a8c uses scan callbacks for 40 and sends the processed list to Lod.q for 42. The final local write at 40b4c4 checks formatted identity and updates or inserts. The unique MAC constraint also applies to writes outside the manual path.

4180d0 0042–0072 shows Ll2.i and hides t for eligible firmware and checked d, reversing these when unchecked. Ineligible or absent info hides i and radio group e, selects m and deselects f. Control labels still require binding resolution. 41279c stores serialized curve then immediately recomputes least voltage via 412504.

### Selection and edit paths

4174e8 01ad–023c splits the catalog into l/m/n by 6/12/remaining voltage. An empty scene stores m[0] in q. A nonempty scene marks entries by both code and voltage, without a direct assignment to q in that loop. 0289–02c0 selects page 0 for 6, 2 for 24 and 1 otherwise. Ln4 1934c0 handles page indices 0/1/2 by calling 417af0 with the first entry of the corresponding list. Do not assume this fires for initial page assignment before registration. 19256c 0209–026d copies voltage and scene only for non-null q. New devices launch AddNo3. Editing returns info with result −1 and finishes. 193420 propagates success from the child.

Lbd.onNext 1b2c08 0009–001a dispatches the response callback before testing isSuccess. For unsuccessful responses it then passes code and info to 1b2c54. Code 401 removes account preferences, calls Lrx.a, invokes deleteAll on battery, charge, crank, GSP, history, upload, real and trip DAOs and posts 12 and 13. Version, daily record and trip point DAOs are absent from that direct list. 1b2bb4 handles transport error separately by logging and invoking the attached view callback when present. This is application response logic, independent of how Retrofit maps a raw HTTP status.

### Initial tab ordering

4174e8 sets the current page at 02c0, attaches the mediator at 02d7 and registers Ln4 at 02eb. 29b048 and 29b0f0 populate tabs and select the current item before this registration. TabLayout.a 531468 only adds an absent listener. It does not replay initial selection. 193454 labels each tab from the voltage array. Thus the immediate registration path does not reset an existing saved scene. No match in a nonempty scene leaves the listed items unselected. The Next handler skips assignment for null q.

### Month export

41cff8 at 0081 uses selector 12. The sparse payload at 1b81a8 PC 0300 maps 12 to 0110, invoking 1b6d34. Calendar milliseconds and address drive four queries (0013–002b). History walks days via 40d43c, 2201f0 yyyy-MM-dd. Tests and trips compare their stored month keys via 40c82c, 40c084, 40f084 and 2200c0 yyyy-MM. In STORAGE.md the test date key is month precision.

The workbook writer reads temperature via Llv1.s, power, voltage and timestamp at 0579–05bd. Cranking uses status, duration in ms, voltage to two decimals and test timestamp (063c–0687). Charging uses status, ripple in mV, loaded and unloaded voltages and test time (06e8–0761). Travel fields include time, duration, trip type, purpose, locations, distance, parking, tolls, fuel, total and remarks (07eb onward). 09d0 emits a path, 09d4 wraps a caught failure. 41cff8 00a9 registers the subscription for disposal. 28b20c checks file existence and sends a stream through the Android chooser. This trace did not execute a share.

## Linked controls and callbacks

Row | Additional code items | Verified behavior | HA comparison
---|---|---|---
12 | 41fa40 21775c 2bd088 2bd0b4 2bd23c 2bd1f4 2bd1c4 2bd0e8 | Updates progress, back availability and title when no original title. Null URL returns false. Double-slash weixin, alipays, mailto, tel and dianping prefixes or play.app.goo.gl substring use VIEW. Otherwise loads in WebView. 41fbf0 reruns setup without explicit setIntent. | Android browser handling inapplicable.
13 | 41d440 41d7e8 193964 | Reads unit_distance, unit_temp, unit_oil and money with zero fallback. Writes G01–G04 in documented order and emits 23. Listener also adjusts scroll. | Staged app_records.py covers distance, fuel and currency. Use HA display units for temperature.
14 | 1b9678 1ba8a8 1b9ebc | Reads isDetail and info. Detail renders supplied battery, hides shared header and shows back image. Dismisses visible dialog and unregisters. | HA device entry supplies identity. No Android header needed.
15 | 2874a8 287c20 28665c 287f54 288330 287d7c 287ba8 | Reads coordinates, disables location button, compass, rotation and my-location layer. Map load selects battery. Parking state uses local battery coordinates and GPS timestamp with optional latest trip image, ID, OS and region. Missing battery takes null path. Releases listeners, dialog and map. | No phone GPS acquisition. Preserve missing location explicitly.
16 | 41f314 2a5804 41f544 41f920 2a5864 1b6c94 41f8c0 | Loads by MAC and start time. Selects one purpose by index, saves first checked purpose or leaves prior value. Both trip ID branches save locally, null GPS data during JSON serialization and restore before request. Map fits route points. Disposes live subscription. | Compare app_records.py costs and metadata. No location upload.
17 | 41b0ac 4252fc 425528 | Requests landscape below 600 dp, unspecified otherwise. Supplied battery checks slot zero. Otherwise positive sequences index slots one lower and mark 1–4 checked. Extrema selection delegated to child chart. | Preserve per-entry isolation. Orientation inapplicable.
18 | 41b2a4 263d1c 263ccc | Creates Lql1, Lrl1 and Lsl1 in order. Adapter uses collection size and indexed access. | Timer progression and acquisition are distinct, see PROTOCOL_SPECIFICATION.md.
19 | 41a5c0 1d10cc 1d1238 41a798 41a770 | Chooser dismisses and switches page on changed object. Binds name, voltage, identity, scene icon and Lnf.d. Only event 6 for matching address ignoring case updates selection, true at 100. Unregisters. | Enforce device eligibility before exposing charge controls.
20 | 41ac4c 1d10cc 1e9794 41ae28 41ae00 | Crank selection uses the same identity, connection and event 6 rules as charge. Unregisters. | Enforce device eligibility before exposing crank controls.
21 | 41c184 186850 41c3ec 1869f0 186a54 | Shows app version and code. Lists chosen directory, handles empty list and toggles selection. Requires selected files, skips missing files and uses SEND_MULTIPLE for usable URIs. | No HA sharing equivalent. Redact local diagnostics.
23 | 416ae0 192e50 192c68 | Local add and edit writes can survive vendor failure. See VENDOR_WORKFLOWS.md and device form in CONFIGURATION_REFERENCE.md. | Keep HA configuration local and retain settings on failure.
26 | 41b478 41b508 4112b0 | Binds the fragment container and calls base setup. Main also instantiates the seek fragment. | Container inapplicable. See map scope below.

### Battery and map selection

1f7a44 002b–0054 stores is_single true for empty input or when no sequence exceeds one. 2968a4 creates Lre and Lve pages, disables swiping and negates is_single (default true) before 2969f8. Multi posts 16 and selects page 1. Single selects page 0. Both post 32 unless detached. Initialization also posts 21. 2969d0 event 12 forces single. 1bd148 0091–00c7 counts non-null slots and requests single for at most one. 296984 unregisters. 2969bc throws null if reached. Verify subscription before assuming it runs.

41b850 adds a MapView. 41be10 initializes it asynchronously. 41b930 lock_status tests gps_lock_tip. Direct toggle inverts selection. 1b89fc persists the prompt checkbox. map_status_fl writes 2 and posts 34. 41bc74 checks active page for 34, updates location visibility for 25 and refreshes for 17, 22, 23 and 27. 41be60 calls 40bc58 which excludes EMGLight, StoredEnergy, 6 V and latitude text '0.0', newest IDs first. Rendering separately skips numeric (0,0), computes distance if location exists and includes markers in bounds. 41bd6c and 41bb68 release listeners and map resources. An actual coordinate on the equator is possible.

### Launcher and Main

410ec4 consumes key events. 212460 checks network availability before opening localized terms or privacy via WebActivity. 411150 dismisses a visible consent dialog. 2123ac persists acceptance before Main and app initialization. On Android these are consent and navigation paths. HA must not import that flag or initialize vendor services.

4112b0 creates battery, seek, trip, device and settings pages. 41175c checks fine location, background permission from SDK 29 and Bluetooth scan permission from SDK 31. 249ecc requests coarse/fine location or SCAN/CONNECT. 249fb4 handles results and follow-up requests. 411a38 checks SCAN on newer systems before displaying its dialog. 2afb50 checks adapter state. At 00f3–0104 Main posts 37 true for no saved battery and false otherwise via 411b2c. 411498 dismisses active dialogs, stops BleService and unregisters.

411538 routes event 14 to dismiss the Bluetooth dialog and 15 to re-evaluate it. 6 clears the busy display when data differs from 100. 19 requires single mode and uses status and current connection to update that display. 31 shows the single-mode progress prompt. Events 21 and 27 require a nonempty saved session, then 1f41c4 reads devices and calls 1f7a44. 1bb030 selector 9 handles that list, including first-pass per-device log checks. 411b64 writes sequence 1 to the selected address ignoring case, 0 to others, replaces the list, posts 18 and refreshes connection state.

Both 2969bc and 2969d0 are annotated Ldn1 in the DEX class annotation directory for Lrn1. The first accepts Lh91, an empty class. No new-instance operand for this type occurs in classes.dex. That does not exclude dynamic delivery. Do not rely on the throwing method as a functional event.

### Choice and device removal

1937a0 installs a grid over Lo4.j. Lle.g 1b688c binds Lje 1b66d8. At 0052–0056 the clicked BatteryEntity enters 417af0, which stores q and sets selection by object identity. Event 38 refreshes the attached adapter (193840), with registration bounded by 193874/19389c. This transient selection differs from persistent address identity.

1f6be0 and events 18/26/36 in 1f6e70 call Lnx.c 1f7430, which returns for an empty user_ssid. Event 23 invalidates the adapter. Resume 1f6ec4 calls 1f6ee4 to clear checks. 1f6cd4 collects checked addresses and asks for confirmation. Li8 1a1548 resets selection, trims the list delimiter and removes colons. Lqq selector 6 at 1e7e68 splits by comma, skips empty items and calls 2afff4 to insert colons between pairs for BatteryInfo removal and DAO calls. This formatter does not validate hex. PCs 0064–00a3 call the ten MAC predicates in removal_probe.py. None targets GPSLocation_Table.mac_list. PCs 00a6–014b remove preferences using the compact suffix for daily and abnormal notify frequency and switch, power_alarm_switch, power_alarm_value1/2 and gps_switch.

At 0152–0194 a surviving sequence 1 ends the search. Otherwise promote the sole sequence >1, or the first survivor when none exceed 1. Multiple values >1 stay unchanged. Replace the list, call Lrx.h and emit true. DAO booleans are ignored, so this does not establish atomic success. Lqf 1c2680 posts event 27 with the string and reloads on true. No direct remote deletion here. Other subscribers remain separate.

### Battery displays

1b9678 installs the single view. Resume 1ba224 checks Bluetooth via 1ba244. 1ba8a8 binds address, name, scene, connection, chart and VersionBean.version (zero fallback at 0078). 1b9f0c event 26 copies edited name, chemistry, custom voltages, scene and fuel fields. Event 7 updates version after address comparison at 0141. 1b989c routes to add, history help, Bluetooth tips, history, crank and charge. Crank and charge attach info when present. 1b9ebc dismisses a showing dialog and unregisters.

1ba2a8 clears a missing reading. Status 0 displays OK, 2 charging, 1 and other nonzero values use the low/bad path. Power is rendered directly, with separate drawable and selection rules in ALGORITHM_REFERENCE.md. Voltage uses two decimals. Raw temperature above 60 clears selected state on both views (0266–027d), independently of conversion by 2b0160 and the daily >100 rule. At 02ab–02cd skip exactly voltage -1 while retaining original indices and times for the remaining points.

Multi-view 1bc6d8 binds listeners and voltage axes. 1bc61c forwards long press to click. 1bca1c changes draw flags 1–4 then schedules 1bc670. 1bcb20 routes add, detail and removal, with confirmation via 1bfb68. 1bd660 dispatches indices 0,1,2,3 in reverse code order, returning for other indices. All four clear temperature selection above 60 (03f4,0810,0c2c,1048). 1bd624 refreshes on resume. 1bd090 dismisses, disposes and unregisters.

### Charging control sequence

297464 opens help or requires a non-null Lnf with d true before passing mac to StepActivity. Failure shows a toast. Event 6 updates connection presentation (29756c,297678). Event 8 matches address ignoring case before rendering 296c1c. On resume 2975e8 schedules IO and returns to main. 297544 unregisters.

### Charging page triggers · Android 1.4.4 build 29

The base APK layouts fragment_step1 through fragment_step3 (7f0d007b–7f0d007d)
each have a Test control 7f0a03f5 with text 7f1202a2. The respective inflation
sites 293564/293868/293b38 look it up at PC 0008. The three setup methods
293614/293918/293be8 bind their own fragment at 001b. DEX class data for
Lql1/Lrl1/Lsl1 identifies the sends below as onClick handlers. Page advance
alone does not send the next command. Each stage has its own user action.

| Default content ID | Condition described to the user | Click handler | Command |
|---|---|---|---|
| 7f12028f | Idle with electrical loads on | 293664 | D1550401 |
| 7f120292 | Loads off, engine at 2500–3000 RPM | 293968 | D1550402 |
| 7f120295 | Idle with loads off for ripple | 293c38 | D1550403 |

These are prompts in the default resources. The click handlers do not measure
RPM or check electrical loads. Do not infer a motorcycle-specific operating
procedure or successful measurement from navigation. A reproduction test
must pause on each new page without a click, verify no next send on timer
expiry and distinguish leaving the last page from saving a stage 03 result.

293664/293968/293c38 require an activity and send D1550401/02/03 with Lrx.g flag false. Each starts interval(0,1,SECONDS).take(7), mapped by 1c2734 to 6 minus tick. 2934dc stores the observer disposable in g. On zero, 293394 advances to page 1, page 2 or finishes. This is independent of packet receipt. Event 6 only changes connection styling via 293754/2937e8, 293a5c or 293d2c. Stops 2937c0/293b10/293de0 unregister. View destruction 29371c/293a24/293cf4 disposes the current live g. No cancellation of a prior overwritten g is implied. Late responses still require the separate service parser in PROTOCOL_SPECIFICATION.md.

### Location callbacks and map lock

287f04/41be10 initialize the two maps asynchronously. 287da4 and 41bdac resume MapView. Provider availability 2afb04 is GPS OR network. Registration 21c4e8 checks fine permission, rejects duplicate listeners, adds before checking providers and only starts updates for the first listener. Both network and GPS must be enabled for the GPS request at 0078 (3000 ms, 0 m, main looper). A provider failure can leave a registered observer without updates. 21cc6c checks permission again before removing an observer and removing updates on last removal. Revocation can therefore bypass cleanup. 287d7c/287ba8 call 286f64 to remove location and sensor listeners. Destruction also disposes a live timer and unregisters events. 41bd6c/41bb68 condition location removal on a non-null map, unlike registration on resume. Event 34 on the active seek page refreshes this subscription. Avoid copying these lifetime hazards into HA.

286750 uses phone accelerometer and magnetic field (types 1 and 2), computes rotation matrix and orientation, converts azimuth to degrees and accepts −180 through 180, absolute change >=3 and elapsed >=200 ms. It updates the user's map marker when present. This is unrelated to tracker motion detection.

2874a8/41b850 initialize selected. 287650 and 41b930 test gps_lock_tip (default false via 3f5ed4). Confirmation 1b89fc stores the checkbox and inverts selection. 286874/298070 update the user marker. With target bounds and selection active they fit the camera with 150/300 padding respectively and invert selection. Without targets the selected branch centers on the phone at zoom 16. 298038 calls 41be60 on load. 297f98 consumes marker taps, opening SeekDetailActivity only with a BatteryInfo tag and attaching phone coordinates when available.

2969bc follow-up — classes2.dex contains no Lh91; descriptor. No secondary typed producer is supported. The throwing subscriber remains a dormant risk for indirect delivery, separate from the active 2969d0 path.
