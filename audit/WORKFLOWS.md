# Activity evidence

Unless specified, offsets are classes.dex code items. BaseActivity.onCreate 4108c4 invokes j for binding then l at 011b and 0133. These findings cover direct Android actions. Connected fragments, adapters, persistence and network completion are distinct scopes.

Index | Evidence | Direct behavior | HA disposition
---|---|---|---
0 | 419f0c,419ffc,41a1a0 | Binds five illustrated help items. Question opens localized help through WebActivity.p, service click records ServiceLine analytics. | Android UI not applicable. Retain user-facing connectivity help in documentation without analytics.
1 | 41cbfc and 190f08 0043–00b8 | Reads language labels, codes and descriptions. Current selection is a no-op. Otherwise clears previous selection, marks new one, persists language_code, applies Lqe0.O, updates notification and reopens Main after finishing activities. | HA owns language selection. Coverage of translations remains separate.
2 | 41986c,4197b4,419b9c,419bd4,419c78 | Scanner requests camera permission. Request 111 type 1 uppercases text and bounds cursor to 12. Manual entry trims, uppercases, requires length 12, formats with Llv1.h 2afff4, matches six colon-separated hex octets, rejects DAO duplicate before checkMac. Resume/pause post 39 true/false. Refresh checks 6000 ms, adapter, location and scan permissions then posts 41. | Partial. config_flow.py 296–320 and 353–388 uses discovered address, case-folded name matching and unique ID rejection. No vendor validation claim.
3 | 4174e8 0000–00bb,01db–02ef | Loads serialized info. New flag and saved scene and voltage affect selection, with 6,12,24 represented separately. | Check saved selection on edit versus new entry and unsupported combination fallback.
4 | 418a4c 0014–0114,418f18,417e60 | Selector q changes visibility and selection for chemistry and custom modes. Next writes type, lead type, SOC type and serialized custom table into BatteryInfo. New device opens AddBattery. Editing returns info via result and finishes. | Stage has profile encoding. Validate edit persistence and reset before migration.
5 | 41ce34,41cff8,41d164 | Initializes day 1 at hour/minute/second zero, preselects sequence 1, disables export when no devices. Export iterates checked addresses and dispatches IO observable with main-thread results. Dismisses showing dialog on destruction. | Stage needs per-device selection, calendar boundaries, cancellation and export schema verification.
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
