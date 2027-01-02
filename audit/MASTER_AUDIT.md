# Primary-source audit in progress

[Connected client dependencies](VENDOR_WORKFLOWS.md#connected-client-dependencies) · Two citation-only methods now have body checks. Named 706 → 708 of 1,394, citation-only 291 → 289, static 52.635% → 52.664% (+0.029 named points, unchanged elsewhere). Legacy 155/176 unchanged.

[Android identity](ACTION_PATHS.md#identity-evidence-for-the-connected-check) · INIT and api-0 share local preference provenance. Named bodies 705 → 706 of 1,394, citations 292 → 291. Static 52.621% → 52.635% (+0.014 named-method points, zero in all five other categories). Legacy 155/176 unchanged.

[RC7 sync.5](RC7_VENDOR_CLIENT.md) · Connected application code and enrollment validity remain separate. The HA client update does not change any Android audit score.

[RC7 paired authorization tests](RC7_AUTHORIZATION.md#paired-authorization-tests) · The refusal notice matches the existing api-0 branch. No new Android workflow or static audit credit.

[RC7 saved bikes](RC7_AUTHORIZATION.md#enrollment-and-saved-bikes) · Cross-checked api-0 against protocol-1. Three call sites, two distinct callback decisions. Existing verified rows retain their prior scores.

[RC7 supported diagnostics](RC7_DIAGNOSTICS.md) · Separate saved reply replay and same-attempt sync evidence. No new Android audit credit.

[RC7 authorization](RC7_AUTHORIZATION.md) · Authorization branch checks add no Android audit credit.

[RC7 startup](RC7_STARTUP.md) · Clock and profile branches exercised offline. Vendor authorization remains external. No Android workflow reclassification.

[RC7 reconciliation](RC7_RECONCILIATION.md) · Rechecked the startup predicates and two live-return sites using the existing pinned DEX pair. No inventory or static score changes.

[RC7 mixed history](RC7_EVENTS.md) · Existing DEX evidence now pins HistoryDao.replaceAll and getLatestHisTime. Audit totals unchanged.

[RC7 event correction](RC7_EVENTS.md) · Four of four modeled preflight-to-crank sequences matched offline. Guided stages now reach the mock transport. No new DEX bodies or legacy classifications. Static 52.621% and legacy 155/176 remain unchanged.

[RC7 local sync.4](RC74.md) · Three DEX step transitions and 21 countdown values matched the local preview. No change to the static checklist or legacy workflow totals.

[RC7 sync and charging](RC73.md) · Same evidence and audit scores. Three status codes matched DEX charging parser fields. Three exact command traces and one capped follow-up.

[RC7 offline comparison](RC7_SYNC_COMPARE.md) · Existing DEX evidence reused. One empty path matched through crank dispatch. Three positive paths diverged. Original and static metrics unchanged.

[RC7 automatic synchronization](RC72.md) · Android history and crank continuation reused from EVENT_ROUTES.md. No change to legacy or static APK counts.

[Separate TG2 test views](RC71_TG2.md) · The owner confirmed selection precedes result display. This presentation evidence adds no APK semantic, static or hardware credit.

[RC7](RC7.md) · Pin 8bbafc9d0829be2e6637605bfb7dc9762fc9f477. [Installation prompt](RC7_INSTALL_PROMPT.md) requires owner execution. Four CI jobs passed. Read opt-in and alert delivery are independent. Retain clean scheduled history, per-entry locks and disabled active charging. Physical checks 0/10. No live change. General audit resumes at P10-PAINT.

[Address and history display](ADDRESS_RENDER.md) · RC6 boundary tests 3/3 passed offline. Same-address replacement is possible. Session necessity remains open. [Scoped RC7 decision](RC7_GATE.md) passed for opt-in and display only. Next general queue P10-PAINT.

Report [static checklist v1](STATIC_PROGRESS.md) from python audit/static_progress.py. Initial baseline 49.944/100. [Event follow-up](EVENT_FOLLOWUP.md) advances 50.561 to 50.776/100. Address and rendering checks bring the score to 52.621/100. Other linked bodies 431/4,982. Legacy workflow ratios are separate.

[Named application methods](NAMED_METHODS.md) · 705 bodies reviewed, 292 citation-only matches and 397 open. The local sync merge accepts equal timestamps.

[Static review](PHASE_3.md) found no packaged implementation of the 37 abstract service methods. [Crank chart axes](ALGORITHM_REFERENCE.md) verified. Vendor binding evidence gates apply only to the affected workflows.

[P9 evidence stop](PHASE_3.md) closed the linked lifecycle and proxy alias checks. None bound a pending API.

[Reflection writer discovery](REFLECTION_BOUNDARY.md) progressed from 1/49 to 49/49 fields covering 62/62 field-fed calls. No additional vendor workflow bound.

[Bus dispatch and reflection wrappers](REFLECTION_BOUNDARY.md) checked two callback arms and five forwarding sites without identifying an API selection.

[Reflection review](REFLECTION_BOUNDARY.md) checked 249 additional sites. Three SDK version lookups leave api-13 partial.

[Direct UI references](PHASE_4.md) checked 144 additional resource operands. The scoped set outside the linked methods is now 151/151.

[Replay and empty-body handling](UPLOAD_IDENTITY.md) verified under FINAL. No remote retrieval established.

[Subscriber checks](SUBSCRIBER_PATHS.md) verify three supporting paths under FINAL. No additional workflow closed. Semantic and relevance remain 155/176.

**Phase 8 offline candidate** [RC4 offline release candidate](PHASE_8.md) resolves EVENT-04 and EVENT-05 in code. GitHub Actions run 51483315872 passed 4/4 jobs at 283b26c. Component 41/41 on both HA versions, Node 7/7, live 12/12, repository 27/27. No live install. Physical acceptance 0/10. Charging acquisition and related controls remain restricted. Semantic and relevance counts remain 155/176.

**Phase 7 hardware boundary review** [Ten checks](HARDWARE_VALIDATION.md) defined across two independent entries, 0/10 physically verified. EVENT-04/05 can be corrected offline. No installation, tracker operation or hardware claim.

[Phase 6 RC3 comparison](PHASE_6.md) maps 110/110 adaptation rows to 13/13 local areas. EVENT-04 reproduced through restored state. EVENT-05 adds a missing eligibility guard. No semantic or implementation credit for the comparison. The 44 deferrals remain in the ledger, SOURCE is evidence-only and 20 unbound contracts and FINAL stay open.

[Phase 5 relevance](PHASE_5.md) covers 155/176 rows, up from 80. The 110 adaptations, 44 deferrals and one evidence-only decision leave 20 vendor contracts unresolved and FINAL pending. Semantic verification remains 155/176. No permanent exclusions.

[Phase 4 upload identity](UPLOAD_IDENTITY.md) traces captured-bean replacement and missing-owner cleanup. No new remote retrieval binding.

[Phase 4 accounting](PHASE_4.md) reconciles linked methods, resource exceptions, reflection, native boundaries and delayed event acknowledgements. 155/176 verified, 20 partial, FINAL pending. EVENT-04 and hardware checks remain open.

[Test page reconciliation](EVENT_PAGES.md) adds pager identity and lifecycle checks under FINAL. No new remote invocation or runtime sign-off.

[Re-enrollment](REENROLLMENT.md) verifies deletion scope, cache keys, and the Android profile dependency before saving test results. Two supplementary checks under FINAL. No new vendor bindings.

[Recovery](RECOVERY_PATHS.md) adds two static checks under FINAL, including the eight deletion targets and the distinction between a scan opportunity and database restoration.

[Phase 4 history](HISTORY_PICKER.md) adds three static checks under FINAL. Date selection, monthly indicators and BLE preflight follow distinct paths. No change to the workflow denominator.

[Phase 4 action reconciliation](ACTION_PATHS.md) covers test screens, profile return and save, registration and identity cleanup. [Managed native calls](NATIVE_BINDINGS.md) account for 35/37 declared targets. These are supplementary checks under FINAL. No vendor row advanced.

[Phase 4 enrollment](ENROLLMENT.md) connects the scanner to the serial field, traces the service cache and accounts for the bundled recognition entry points. Supplementary evidence under FINAL, no increase to the workflow denominator.

Phase 3 reviewed all 20 partial rows with no new invocation evidence. [Phase 4 native bindings](NATIVE_BINDINGS.md) matches 37 declarations across eight wrappers. Application accounting remains open.

[Phase 2](EVENT_DEPENDENCIES.md) verified Android local result retrieval and compared HA capture, persistence and query paths. Firmware retention remains open. See FINAL.event_checks.

[Phase 1 Bluetooth dependencies](BLUETOOTH_DEPENDENCIES.md) records readiness, dispatch, conditional history follow-ups and phone persistence at the response boundary. The four static checks belong to FINAL and do not close that gate. See CHECKPOINT.md for the current sequence.

Private AG_Tracker_Plus_Project_Handover.zip (30,594,472 bytes, SHA-256 bed57e334ed4f7d8fd32b0e38fdb5a16d675a3b223dd9bf31c50aa3731a7c97a) reconstructed after verifying sizes and SHA-256 for parts 001 and 002. Whole archive hash verified before extraction. ZIP CRC, 176 internal hashes, nine nested artifact ZIPs, split APK hashes and base/native CRCs passed. Embedded DEX, manifest and resources equal extracted files. Java and Smali trees were not bundled. Targeted DEX decoding uses Androguard 4.1.3 and manual checks of branch opcodes and switch payloads. No full structural rescan.

The preserved methods.tsv has 72,835 definitions including 4,233 without code. All linked records and platform rows resolve to executable owners. Zero parser errors is the saved scan result only. The workflow register matches Git. In addition to the prior two patches, the handover includes calendar_and_journeys.patch and beta14-gap-work matching its patched blob hashes. Use this private snapshot for comparisons, separate from custom_components/bm7 in the repository. No independent evidence of deployment.

Evidence offsets below are classes.dex code items followed by hexadecimal instruction positions in 16-bit code units. Original reports remain historical. ALGORITHM_REFERENCE supersedes APK_HISTORY_VOLTAGE_ELIGIBILITY_CLOSURE.md. No SDK package is excluded wholesale. In particular Liz0 and Lo7 switch by constructor tag. Review reachable cases before classifying merged code.

## Application entry and service activation

- MyApp 406ed8 sets refresh header/footer factories. 406f10 installs Ljz0. 406f38 invokes Lqe0.O before attaching the base context and 406ffc reapplies it on configuration change. 2240cc reads spUtils/language_code with fallback sys and updates locale resources. Ljz0 263c84/263ca8 increments/decrements the started activity count.
- M-classes.dex-24085, 407024 0000–0064 calls super, saves v5 to static f, checks each external directory for non-null and existence. Only Documents sets c and d to Log and Crash subpaths. Pictures path is discarded. Downloads sets e. 0066–0078 initializes Utils, calls Llz0.l (263e34 singleton loads setting.properties), then Lnq1.B/z (29cba8/29d4ec) submits Liz0 with tag zero to ThreadPoolExecutor. Beacon setup does not wait for that worker.
- Liz0 263714 stores tag. 263734 switch 0007 payload 0236 selects 0162. Worker sets adaptation listener, checks file ages against 259200000 ms, sets log directory and three-day retention, conditionally initializes crash handler and installs error handling. UMConfigure.preInit precedes first_tip_privacy_20240425 check at 0214–021e. False skips identity creation and full init here. True calls MyApp.a then analytics init and sets exception capture inverse to debug flag. 4071b0 returns if app_unique already exists, otherwise uses Ltv0.g or time plus random fallback and writes app_unique and user_ssid. An existing app_unique alone does not repair missing user_ssid.
- 407024 007b–00bc clears parsers, installs iBeacon 0215 layout (16-byte identifier, two 2-byte identifiers and power), disables scheduled scan jobs, sets 15000 ms background scan period, monitors and ranges UUID 87F223B8-231F-BBCF-73F8-8794B8B70853 with both secondary identifiers wildcard. Registers monitor then activity callbacks. This does not establish a GATT polling interval.
- Enter 406f7c returns on empty user_ssid. Otherwise calls Llv1.v then stops monitoring the given region. Exit and state callbacks 406fd8/406f58 log only. 2b03d8 posts event 35 if the running service list contains BleService. Otherwise starts it via foreground API from SDK 26 (2675fc), legacy startService below. Start exceptions are logged. HA should use its existing entry lifecycle without copying Android identity, analytics or storage conventions.

## Service lifecycle

- 408e34 returns null on bind. 409370 onCreate calls e, obtains saved battery list, builds exact Battery Tracker+ name filter, scan mode 2 and callback type 1, registers adapter, connectivity and location provider actions, subscribes via Li40 and obtains BluetoothManager. 409f3c e skips foreground promotion below API 26, uses ID 601 with a distinct API 34 path and fallback including stopSelf.
- 408ec4 calls e again. SDK 31+ without scan permission skips queued attempts. Otherwise Lo7 case 9 (19a258 00be–00d4) calls b for each saved string spaced 2000 ms starting at zero. Both branches call f and return the superclass result. 40a000 requires enabled adapter (2afb50), fine location and from SDK 31 scan permission (224810 returns checkPermission). Active disposable prevents duplicate scheduling. Rx interval starts at zero every 12 seconds with doOnNext upstream of a six-second delay. Verify actual callback actions separately.
- 409198 b rejects already connected or pending addresses, adds pending, posts 33, obtains Lnf, calls connectGatt with autoConnect false and LE transport, stores GATT and schedules message 6 after 8000 ms. See PROTOCOL_SPECIFICATION for transitions.
- 40946c unregisters receiver and event subscription, invokes scan cleanup, clears collection, shuts down executors, closes DB, conditionally removes location updates, stops foreground. 40a0f8 disposes active scan subscription before permission check and stopScan. Remaining receiver actions, event routing and exceptional teardown require review.

Event 35 closes the running-service branch. At 40967c 001a–001c and 027c–02b0 the handler iterates Lrx.c, skips entries in Lrx.b() and skips when service h is non-null. Otherwise calls g then f to reset and reschedule scanning. A disposed but non-null h does not pass this test.

Event 6 (40967c 036a–0455) distinguishes 100 and −1. Lrx.c 1f784c counts non-null d-true entries. On success, stop scanning in single mode, at four connected or when count reaches map size. Disconnect clears composite at zero and requests scanning below one in single mode or four otherwise. Handler 1c1024 message 1 removes pending address, clears subscriptions, resets d, cancels callbacks and posts −1. Event 16 also calls f below those mode limits. These are Android process limits, not a reason to poll four devices in HA.

## Scan and receiver callbacks

4090e0 selects Lx7 and Lx4 tag 1. Lcg.accept 1c6988 case 0 clears d then starts filtered scanning. The delayed subscriber stops it. A normal cycle is six seconds scanning in twelve. Lk0.r 188fc4 supplies foreground type 16 on SDK 34+. 409f3c retries with a fresh notification via the two-argument overload before stopSelf.

Lx4.onScanResult 194118 002a–0094 optionally posts event 40, checks CONNECT permission on API 31+, resets observed address list/time at first result of a window, deduplicates list entries, checks BatteryInfoDao.isExist. A known device can still reach b at 017c–018b if present in Lrx.c even when manufacturer data is absent. An empty decrypted string takes an earlier exit. 19401c failure optionally posts event 40. No evidence here of immediate retry on each failure.

Lx7.onReceive 19bd6c 0047–00e0 gates network work on connectivity and nonempty user_ssid. Provider change posts event 25. Adapter state 12 cancels notification 102, calls f and posts 14. State 10 posts notification 102 only with zero started activities, calls g and posts 15. Other adapter states skip those actions. HA should use adapter availability and avoid unsolicited notifications.

## BleService event dispatcher

40967c 0004–003a checks numeric types. In addition to 6,16,35 above, the observed transitions are as follows.

Event | PC | Effect
---|---|---
7 | 030f | Non-null VersionBean and version at least float32 2.2 enter upgrade query using MAC, flag, version and product type. This does not authorize installing firmware.
10 | 02f1 | RealTimeBean only. Calls Lyh0.k with power and status, both crank fields −1.
29 | 0205 | Checks connectivity before vendor checkLog. Do not send logs in HA.
30 | 007f | Reads BatteryInfo, resets coordinates, submits Lo7 case 11 and checks d-ready connection. Clears history trigger p and builds profile. Short mode calls Lrx.g, extended mode starts Lqa. Separate from auto profile path.
32 | 02b1 | Single mode with exactly one connected calls g. Other single counts call f, as does multi mode.
39 | 0271 | Boolean data controls b for reporting scan events.
41 | 024b | Window younger than 120000 ms posts observed address list JSON as event 42. Otherwise calls f.
43 | 005f | Nonempty string posts Lo7 case 10 after 200 ms. At 19a258 00aa transforms via Llv1.h then invokes b.
44 | 003c | If GPS selection predicate d and any connected device, calls Lqd0.k. If d false calls T. No connected device with d true returns.
47 | 0236 | Direct string argument to b.

At disconnect 03fd–0427 the device is removed from Lyh0.b and both power alarm times set to current time. The service upload helpers 40a1b8, 40a360, 40a554, 40a800 and 40a9c0 call uploadCharge, uploadCrank, uploadHistory, uploadSync and uploadTrip respectively. Keep these separate from event 29. Offline persistence and upload success must not be conflated.

## Feedback, uploads and clocks

[VENDOR_WORKFLOWS.md](VENDOR_WORKFLOWS.md) covers delivered feedback, diagnostic collection, account writes and queue callbacks. See ALGORITHM_REFERENCE.md for daily upload flags and CONFIGURATION_REFERENCE.md U05 for the corrected expiry semantics. Direct evidence takes precedence over previous UI labels. The absence of a call in the inherited linked sample does not establish that a declared API is unreachable.

## Execution amendment

The local gate permits verified fixes and documented native adaptations in parallel with continued function-level tracing. All historical exclusion labels describe provisional scheduling decisions. For untraced functions keep the relevance decision pending even when no HA caller exists. Preserve the source reference and evidence for each function within its workflow. Track inputs, transformations, dependencies, consequences and HA value before a disposition. Local status counts only documented complete workflow decisions and never implies a percentage of methods assessed. Full closure still requires function-level accounting.

## Phase 2 development gaps

[Phase 2](PHASE_2.md) completes the nine remaining static comparisons. All 18 G14 rows now have assessments. Implementation and device validation are tracked separately in [development gaps](DEVELOPMENT_GAPS.md) and [hardware validation](HARDWARE_VALIDATION.md). The vendor evidence blockers and final reconciliation remain open.

## Phase 3 — vendor evidence limits

[Contracts, receiver provenance and response consumers](PHASE_3.md) narrow all twenty outstanding vendor rows. The register contains six groups with explicit per-operation evidence blockers. No newly bound workflow, permanent exclusion or change to release readiness. See the checkpoint for the evidence needed to reopen these rows.

### Offline package verification

At 1d12c31 the tracked component packaged at the bm7.zip root passed CRC, 69-file inventory, import origin and manifest/version checks. The isolated interpreter imported the extracted component with disposable configuration. This tests the tracked layout, not the published workflow artifact, HACS installation or a full HA boot. Run ../ha-test/bin/python -B audit/package_probe.py from the clean repository. Packaged HA 33/33 and file-backed upgrade, reload and entry removal passed with simulated Bluetooth. Repository unit 27/27 and simulated live 12/12 passed separately. Previous legacy comparison remains 77/87 with five distinct conflicts. No release or physical validation.
