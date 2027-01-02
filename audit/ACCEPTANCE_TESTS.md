# Offline baseline

[RC7 sync.6](RC7_RECONNECT.md) · 88 repository tests passed, including 28 startup tests. The [single-status timing test](RC7_RECONNECT.md#reconnect-ordering) separates an early-only reply from a reply after submission. The HA action simulation checks an empty response, a positive event and a subsequent refusal without archive loss.

[Independent connected check](RC7_VENDOR_CHECK.md) · Repository 77/77 including six independent check tests. No live server or hardware evidence.

[Connected client dependencies](VENDOR_WORKFLOWS.md#connected-client-dependencies) · Pinned startup and region callbacks, connected caller, client construction and bundled property passed offline. No live acceptance credit.

[Android identity](ACTION_PATHS.md#identity-evidence-for-the-connected-check) · Pinned startup branches, shared storage result, five other direct readers and both network preference reads verified offline. No inference about server decisions or tracker state.

[RC7 sync.5](RC7_VENDOR_CLIENT.md) · 71 repository tests including 17 startup tests, 10 Node tests and nine browser actions passed offline. No vendor or physical checks.

[RC7 paired authorization tests](RC7_AUTHORIZATION.md#paired-authorization-tests) · Repository 66/66 including 12 startup tests. Two concurrent refusal cases and four controlled reply comparisons. The local DEX probe verified the refusal notice separately. Physical 0/10.

[RC7 saved bikes](RC7_AUTHORIZATION.md#enrollment-and-saved-bikes) · `python -B audit/rc7_authorization_probe.py <artifact-root>` passed the three call sites, opposite duplicate branches, restored-device task, version dispatch and response gates. All 10 simulated startup tests passed. No live or vendor test.

[RC7 supported diagnostics](RC7_DIAGNOSTICS.md) · 64/64 repository, 50/50 packaged per HA version, 18/18 polling. Synthetic sync.2 replay passed. Physical 0/10.

[RC7 authorization](RC7_AUTHORIZATION.md) · 61/61 repository, 49/49 packaged per HA version, 18/18 polling and 10/10 Node. Physical 0/10.

[RC7 startup](RC7_STARTUP.md) · Repository 57/57, polling 18/18, HA 48/48 in each environment, Node 10/10 and nine browser actions. Physical 0/10.

[RC7 reconciliation](RC7_RECONCILIATION.md) · 51/51 repository tests, 18/18 simulated polling, 47/47 packaged HA tests per environment. Validate stale and unrelated replies separately from the saved crank outcome.

[RC7 mixed history](RC7_EVENTS.md) · Repository 50/50 and HA component 47/47 in each environment. Synthetic mixed input now requests 51,840 then 10 after reload.

[RC7 event correction](RC7_EVENTS.md) · Repository 43 → 48, HA components 45 → 47 in each environment, simulated polling 18/18, Node 10/10. Eight simulated actions and warm cache passed. Hardware 0/10. See the candidate report for the exact evidence boundary.

[RC7 local sync.4](RC74.md) · Repository 42 → 43, Node 9 → 10, polling 18/18, components 45/45 in both HA environments. Two simulated bikes completed 100 ticks each with independent state and 96 retained snapshots per bike. Hardware 0/10.

[RC7 sync and charging](RC73.md) · Repository 36 → 42 including 12 sync tests. Simulated live 17 → 18. Both packaged component runs 45/45. RC7 and sync.2 upgrade identity checks passed in both environments. Node 9/9, browser interactions and warm cache passed. Full synthetic size test passed. Physical 0/10.

[RC7 offline comparison](RC7_SYNC_COMPARE.md) · Repository 30 → 36 passed. Mock live 17 passed. Four targeted sync tests passed in each HA environment. Three command-order gaps remain.

[RC7 automatic synchronization](RC72.md) · Offline cases include stop persistence, full manual inbox, automatic rollover, shared connection, positive reply and lost link. Physical checks remain 0/10.

[Separate TG2 test views](RC71_TG2.md) · Chromium fixtures passed selection, automatic waveform loading, older and newer results, delayed replies after Back, empty views and warm cache. Live navigation and physical results remain pending.

RC6 · Both HA environments passed 41 component cases each. 32 boundary cases plus unsupported contexts, three default Android labels and stored type verified. Repository 27, mock live 17, Node 8 passed. Isolated Chromium passed event views, simulated actions, responsive layout and warm cache. RC6.md documents remaining limits.

Run python audit/static_progress_test.py for scoring invariants. These offline bookkeeping checks confer no semantic or physical credit.

P10 named_methods_probe.py passed the pinned named queue, including 147 required view guards. For HA require older or equal cached merges never refresh Bluetooth success, same-month events remain distinct and label changes do not change sampling.

P10-ALIGN · gauge_probe.py against the actual component passed five synthetic zero patterns, 39,612 voltage and 65,536 ripple comparisons. This exercises calculation helpers, not live UI.

P10-SERVICE and P10-AXES passed via static_scope_probe.py on both pinned DEX files. Future rendering tests should check fixed axes, the first point, clipping after 6 seconds, missing data and both voltage ranges.

P9-OBSERVER and P9-PROXY passed on pinned DEX, field_writer_probe.py passed after shared control-flow extraction. No runtime or hardware credit.

RC5 badge · Chromium reproduced Reporting wrapping at 320 px before correction. After correction both workspace cards passed single-line containment at 320/360/390/820/1024 in light and dark, seven simulated actions and warm cache passed, Node session 8/8. Live acceptance pending.

P9-FIELD-WRITERS passed on pinned DEX via field_writer_probe.py. Runtime dispatch remains open.

P9-FIELDS passed event_dispatch_probe.py on the original DEX and linked evidence. Registration and caller input at runtime remain unresolved.

P9-REFLECT passed on both pinned DEX files, covering 214 invocation sites in 139 bodies and 35 constructor operands. Runtime dispatch remains open.

P9-UI passed on build 29. The offline UI probe verifies the remaining 144 direct operands and selected downstream consumers.

P9-DISPOSE and P9-EMPTY passed the build 29 replay teardown probe and both synthetic SQLite interleavings. No runtime delivery claim.

RC5 offline checks at b5d7720. GitHub Actions 51728009715 passed 4/4 jobs. Component 41/41 per HA version, repository 27/27, simulated polling 17/17, Node 8/8, Chromium interaction and cache checks passed. Physical validation pending. See [RC5 evidence](RC5.md).

Passed offline against build 29 with `python -B audit/subscriber_probe.py "$SOURCE"`. [Checks](SUBSCRIBER_PATHS.md) cover 33 observer handoffs, two alternate routes, builder defaults, shared logging and diagnostic null rejection. Runtime delivery remains untested.

**Phase 8 offline candidate** [RC4 offline release candidate](PHASE_8.md) resolves EVENT-04 and EVENT-05 in code. GitHub Actions run 51483315872 passed 4/4 jobs at 283b26c. Component 41/41 on both HA versions, Node 7/7, live 12/12, repository 27/27. No live install. Physical acceptance 0/10. Charging acquisition and related controls remain restricted. Semantic and relevance counts remain 155/176.

**Phase 7 hardware boundary review** [Ten checks](HARDWARE_VALIDATION.md) defined across two independent entries, 0/10 physically verified. EVENT-04/05 can be corrected offline. No installation, tracker operation or hardware claim.

## Phase 6 · Characterization against RC3

`python -B audit/phase6_probe.py` exercises isolated action, coordinator and sensor bodies, actual manager, mock BLE and mock storage. Seven request/restore cases, three profile pairs of manual and scheduled reads and three blocked charging stages matched [RC3 behavior](PHASE_6.md). This reproduces EVENT-04 and EVENT-05. The probe checks the restored helper, not HA startup or a browser. Phase 8 must add corrected acceptance expectations separately.

Targeted offline runs passed live_probe 12/12, tg2_session.test.mjs 6/6, mixed history 6 tests with 34 subtests, daily 24 comparisons and six temperature pairs, abnormal alerts 36 comparisons, profile 288 tuples and 33 constants, curve transitions, lifecycle rollback, version restore and result clock checks. Daily status and low warning differ by design in 18 cases. No hardware sign-off.

[Phase 5 relevance](PHASE_5.md). `python -B audit/phase5_relevance.py` checks row coverage, links, decision totals, exact unresolved groups and open gates. The baseline comparison preserved every previous decision and all semantic fields. Offline event_dependency_probe.py passed Android storage checks, seven synthetic crank outcomes, charge import, peer isolation and restoration. This reproduces EVENT-04 and does not certify a fix or hardware.

Phase 4 upload identity. `python -B audit/upload_identity_probe.py "$SOURCE"` passed crank and charge DEX and SQLite cases including delayed success, failed replacement and peer isolation. No hardware replay.

[Phase 4](PHASE_4.md) passed `python -B audit/phase4_accounting.py "$SOURCE"` for the method, resource, reflection, split, native and 20 partial contract checks. No device or HA test claimed.

Phase 4 event pages. `python -B audit/event_page_probe.py "$SOURCE"` passed three static groups for selection, position-based restoration and callbacks. Reorder, empty list and late delivery scenarios in EVENT_PAGES.md remain runtime checks.

Phase 4 re-enrollment. `python -B audit/reenrollment_probe.py "$SOURCE"` passed two DEX groups and six in-memory SQLite cases. Explicit removal, 401 cleanup and four injected single-table failures checked stale results, exact keys, replacement and peer isolation. No Android lifecycle, Java deserialization or device execution.

Run `python -B audit/recovery_path_probe.py "$SOURCE"` offline. Four groups passed covering cleanup instructions, two-address SQLite success, injected crank deletion failure and event/session routes. Synthetic database only. HA acceptance remains that failure for one entry leaves both saved archives intact.

Phase 4 history from repository root with the private evidence directory as SOURCE. `python -B audit/history_picker_probe.py "$SOURCE"` passed four static groups. `python -B audit/chart_probe.py "$SOURCE" .` passed inclusive SQL bounds, inversion, extrema and all synthetic RC3 pages for 690, 750 and 720 points per series. No hardware clock, late Android callback or live export validation.

Run `python -B audit/action_path_probe.py /path/to/recovery/files` against the pinned private evidence. Four offline groups passed for test navigation and readiness, profile and registration callbacks, identity and error cleanup, and managed native targets. Two AVIF callers remain unresolved. This does not test hardware, BLE retention, Android runtime or iOS.

Phase 4 enrollment static probe passed with `python -B audit/enrollment_probe.py HANDOVER_ROOT`. Verified 37 resource IDs, three packaged model assets, handoff and timing branches, Binder targets and five JNI call paths. Ruff passed. Actual module choice, scanner behavior on Android and HA hardware discovery were not exercised.

Phase 3/4 offline check passed with `python -B audit/native_binding_probe.py HANDOVER_ROOT`. Checked 20 blocked operation identities, 27 direct JNI name matches, 10 registration entries and three unmatched exports. No runtime, device or release sign-off.

Phase 2 passed offline characterization with `PYTHONPATH=/tmp/agdeps python -B audit/event_dependency_probe.py HANDOVER_ROOT` and `PYTHONPATH=/tmp/agdeps python -B audit/result_clock_probe.py HANDOVER_ROOT .` against current RC3. No physical evidence.

EVENT-04 acceptance remains open. Require distinct empty reply, silent timeout, partial timeout and remote disconnect in reported and restored state. Preserve capture and archive outcomes, duplicates, saved results after failed reads and per-entry isolation. Queries and recorded charge import must never initiate Bluetooth.

Phase 1 static audit passed with `python -B audit/bluetooth_dependency_probe.py HANDOVER_ROOT` (directory containing apk-audit), local_status.py and next_task.py. Both pinned hashes, six command fields, 17 call sites, count branch, skip precedence and upload switch checked. Static evidence only. No new HA, browser or device result.

Python 3.12 with pytest 9.2 and pycryptodome 3.21. Run python -m pytest -q tests separately at root (17 passed) and experimental/advanced_candidate (170 passed). Copy beta13_consolidated into a temporary directory, copy beta13_tg2_detail_extension into its tg2 subdirectory and test_gap_corrections.py into tests. Apply both patches there in MASTER_AUDIT order via git apply using absolute patch paths.

Run pytest separately for tests (25 passed) and validation (26 passed). Replace /homeassistant/ in the temporary tg2/validation/test-detail-core.mjs with the absolute temporary tg2 directory plus trailing slash. Node 24 passed 14 checks. No browser or HA runtime certification. Ruff baseline on custom_components and tests reported 55 findings and 13 files requiring formatting.

## Handover checks

From repo root let SOURCE be the extracted private directory and STAGE a disposable copy of its beta14-gap-work. Use Python 3.12 with pycryptodome and cryptography. Run without optimization.

- python audit/verify_source.py "$SOURCE" passed. Checks source hashes, index ownership, history branch and private key equivalence.
- python audit/profile_probe.py "$SOURCE" "$STAGE" passed for 288 synthetic combinations and 33 DEX-derived float constants. The combinations do not establish UI reachability.
- python audit/protocol_probe.py "$SOURCE" "$STAGE" passed for five synthetic AES inputs, joined notifications, six malformed lengths, five history counts, four motion pairs and charge fields. No recorded hardware packets.
- In STAGE, pytest validation/test_history_view.py validation/test_journey_view.py passed 33 tests. One inherited expectation at 3.00 V contradicts primary evidence.
- python audit/history_probe.py "$STAGE" exits 1 as expected until the audit gate permits fixes. Two of five match. Nonzero records encoding 0 and 299 should be excluded. 300 and 301 pass. Mixed 301/299/302 must yield 301 and 302 at offsets 0 and 120 seconds before anchor. Current code inserts all three at 0,120,240.

Outstanding lifecycle tests must simulate no adapter, two independent devices, missed callbacks, disconnect during discovery, failed subscription, timeout, cancellation, entry reload and removal. Assert no pending timers after unload and no cross-entry data. Test deduplication, raw preservation, DST boundaries and configuration migration with existing entity identifiers. Physical validation remains separate.

- python audit/alert_probe.py "$STAGE" compared 36 synthetic combinations. Exactly two mismatches at 6 and 18 V, status 2 and 32401 seconds elapsed. At 32400 seconds both implementations suppress the alert.

Pending synthetic cases for fragment controls
- Simulate ticks 0–6 per step with no reply, late reply and disposal. Assert one matching command per accepted action and no fabricated result from timer completion.
- Exercise every voltage cutoff immediately below, at and above equality with and without positive last curve point. Include All, empty string, serialized empty list and voltage change.
- Verify 721/2161/3601 axis positions separately from stored sample counts. Check Celsius 0 and −40 against Fahrenheit 32 and −40.
- Exercise zero span, negative gap, gap equal to span and default 60/80 percent. Isolate preferences across two synthetic devices.

python audit/storage_probe.py ../recovery/files passed 11 in-memory synthetic conflict and device-isolation cases using original DEX schema statements and one inclusive ±5 crank window with adjacent misses. This exercises SQLite, not Android callback execution. Pending cases include corrected payload at equal time, repeat scan after removal, unknown battery live update, partial bulk failure, one sample exactly at next midnight, two samples in one slot, missing day and trip cursor equality. For onboarding check duplicate, "0", other, null field and error callback separately.

Extended profile_probe.py on the private stage passed all 98 offered and 190 excluded combinations from the finite 288-case selector grid. Matched 33 reset float constants independently at 417e60 and 21 curve checks (default, inclusive endpoints and five invalid inputs per voltage). These synthetic checks do not exercise the Android UI. Pending transition tests include previous custom curve → regular → custom on unchanged voltage, saved scene with no match, first edit before acknowledgement, release at 499/500 ms, CANCEL and service failure with retained HA data.

python audit/curve_transition_probe.py ../recovery/stage fails all three same-voltage custom → standard → custom cases (lead, AGM, lithium). Explicit resets and changes from 12 to 6 V passed for each. This is an offline profile_settings comparison. No writes. For EXPORT-01 require separate synthetic crank and charge records with distinct statuses, duration and ripple units, full-month selection spanning DST, exclusive next-month boundary, empty and multi-page data, and no transfer to another device.

Pending offline firmware simulations only. Check thresholds 200/201 ms and 499/500 ms independently, missing offer, disconnected before submission, failed transfer with unchanged cache, overlapping slots finishing in reverse order, sequences 0/4/5 and duplicate assignment. Never treat UI completion as hardware confirmation.

- python audit/daily_probe.py ../recovery/files ../recovery/stage passed 24 synthetic comparisons of the traced rule and the staged warning, with 18 expected differences. Verified six threshold constants in DEX and staged temperature outcomes at 100 and 101. This is a model comparison, not execution of Android.
- python audit/parking_probe.py ../recovery/stage passed duration, restore, expiry state and invalid bounds. It reports ten reminder timestamps 600 seconds before Android expiry. Require exact-expiry delivery once, cancellation, restart before/after expiry, legacy 1440-minute restore and independent devices. No alarm was scheduled.
- For local equivalents of VENDOR_WORKFLOWS.md, simulate missing connectivity and failed saves. Assert no outbound vendor or clipboard operation and no loss of saved entries, unrelated data or history. Ensure a failed upload cannot count as completed sync. Exercise feedback category, blank content, malformed email and missing permissions only in offline models.

Run direct_sites.py with Androguard 4.1.3 and the recovered root. Verified 35 direct calls, 17 called methods, 20 declarations without direct calls, no direct hasSameTime invocation and one rejected interior operand. Offline cases still needed include sequence lists [], [1,1], [2], [0,4], [5], event 6 with correct and unrelated addresses and status 99/100/101, missing trip and missing versus actual zero coordinates.

For the Main offer model check exactly 432000000 and 432000001 ms since recorded action, unrelated device address, repeated event, cancellation, malformed response, checksum mismatch and disconnect between download and handoff. No physical firmware operations.

### Display, removal and guided control

python -B audit/removal_probe.py ../recovery/files passed ten two-device predicate checks and shared GPS retention in temporary SQLite. This exercises the DEX constants and schema, not Android callbacks. Pending HA checks include reload versus delete, isolation of two entry stores, repeated removal and recorder retention. Check equal display names with different addresses, identical profile values on different objects, 60/61 raw temperature, version 2.19/2.2 and both sides of each selection threshold. A missing voltage between two readings must leave a gap. For charging test missing response, duplicate action, out-of-order stage, expiry, cancellation, late frame and cleanup failure without advancing or replacing a positive result.

python -B audit/gauge_probe.py ../recovery/files ../recovery/stage ran four DEX gauge methods through a restricted arithmetic interpreter with supplied synthetic fields and modeled helper 1cca44. 39,612 comparisons passed for loaded, unloaded and crank at 0–33 V in 0.01 V steps across two type branches and 12/24 V. All 65,536 unsigned ripple inputs matched. The subsequent three-zero check failed as expected from source inspection. Raw [0,10,0,0] yields stored [10,0,0], plotted [10,0], staged display [10]. Keep the red check until G14-03 is addressed. Test the chart separately with zero, one, two and three gaps.

python -B audit/settings_probe.py ../recovery/stage passed 52 hour inputs and both defaults. Three differences across 19 alarm tests. Staged validation accepted (60,79) and (0,1), below the 20-point control gap. Initial SOC 0 produced no event. Test persisted narrow pairs separately from new edits. Check tab changes and removal with two addresses. Check no location collection on setup, missing coordinates, provider loss and stale callbacks after unload. Map camera controls and phone sensors are Android-only.

Run python -B audit/chart_probe.py ../recovery/files ../recovery/stage and python -B audit/trip_page_probe.py ../recovery/files ../recovery/stage. Both passed. In-memory SQLite confirmed ordinary inclusive endpoint indices, two inverted reset ranges, strict stall omissions and separate totals. Synthetic candidate fixtures covered 690/720/750 readings per series in America/New_York, page-independent extrema, tied starts, stale revision, both barrier sides, each missing slot and conflict rollback. They do not demonstrate Android runtime reachability or physical clock alignment. Retain first-tie and all-missing visual cases for G14-10.

Run with PYTHONPATH pointing to the isolated crypto dependencies. python -B audit/result_clock_probe.py ../recovery/files ../recovery/stage passed two same-second receipts and three crank acquisitions including exact duplicate and conflicting payload, comparing SQLite replacement to staged restore. python -B audit/trip_marker_probe.py ../recovery/files ../recovery/stage passed five query fixtures and 16 flag-5 cases across 0/499/500/501, both signs and minute parity. These model stored values, not physical events.

python -B audit/lifecycle_probe.py ../recovery/stage loads the staged unload function in isolation with mock HA objects, real staged manager and memory storage. Entry isolation and fresh restart passed in all four cases. Successful unload stopped the schedule. False return, raised exception and cancellation each lost the active history task after reopen. Three open failures, no connection attempts. Require exactly one restored timer, preserved interval and options, and no immediate capture on rollback.

api-0 offline review passed for all three saved sites, parameter annotations, adapter error routing and the two callback families. Regression requirement for HA discovery and retries is zero vendor requests, zero device lock operations and no configuration loss on transport errors.

Regression patch 01-lifecycle closed the three failures above. All four unload outcomes, four fresh loads and three additional real task cancellations passed, including transient 1800 s, persisted auto-import UTC and inactive saved schedules. No duplicate task on repeated rollback, immediate connection or changed storage. Staged validation 84 passed. Cross-version subset unchanged at 77 passed and six failures (see experimental/beta14_regressions).

02-history passed all seven history_probe.py cases. The three original failures and two new leading-skip cases failed before the fix. Staged tests 84 passed including corrected 3.00 V inclusion, adjacent 2.99 V rejection, temperature and paging. Cross-version subset unchanged (77 passed, six baseline failures).

03-daily passed 24 calendar comparisons including mixed days, six temperature pairs and empty and unknown-context checks after reproducing a missing status field. Chart pages and extrema passed. Staged suite 84 passed. Cross-version 77 passed, six pre-existing failures.

04-crank closed both alert endpoint failures (36/36) and the three-zero chart case. Repeated projections of five packed curves preserve raw and stored lists. All 105,148 voltage/ripple comparisons and 84 staged tests passed. Cross-version 77 passed, six baseline failures.

05-settings closed three alarm mismatches and three curve transitions. All 52 interval, nine threshold and ten initial SOC cases pass. settings_restore_probe.py reproduced a narrow edit before the fix and now preserves old pairs across reload and toggles, rejects edits in both entry points and checks preview isolation. Profile and reset probes passed. Staged 84 passed, cross-version 77 passed with six baseline failures.

06-parking passed all ten previously early reminders and both rejection cases. Six manager simulations checked on-time delivery, late restore, unavailable sink and legacy 1440-minute timers with 600-second lead. Lifecycle passed, staged 84 passed and cross-version 77 passed with six baseline failures.

07-journeys reproduced KeyError start with a duration-only prior capture. Mixed legacy and complete rows now pass journey_summary_probe.py with no invented keys or metadata. Both inherited journey failures passed. Staged 84 passed and cross-version 79 passed, four failures remain.

### Regression replay and compatibility

All seven incremental patches replayed onto a fresh private copy of beta14-gap-work. Compared files matched the tested candidate excluding caches. Staged validation passed 84/84 and all 20 offline audit probes exited successfully. Lifecycle additionally simulated two 1800-second waits around a single mocked tick following refusal. No immediate read. Ruff check and format passed for audit.

At ae085ca the older advanced_candidate subset passed 83/83 on its own modules. With staged toolkit modules overlaid, 79 passed and four failed, down from six failures. test_skipped_history imports the ManagerTests fixture, so each failing case runs twice. The original tests remain intact.

- test_configuration_attempt_persisted_and_interrupted_recovery passes soc_type=0 for a regular lead profile. Staged app_catalog rejects this before observation. compatibility_probe.py verifies rejection and the same interrupted recovery with the catalogued value 1 and a synthetic failed precondition.
- test_scheduled_crank_read_no_advertisement expects a partial update omitting scheduled_crank_enabled to disable it (four calls expected, six observed on the fake client). Staged configure_notifications preserves explicit prior opt-in. compatibility_probe.py checks initial off, retained opt-in, explicit opt-out and disabling the parent alert.

### Compatibility follow-up after ae085ca

Both failures were reproduced in test_manager.py and resolved in the shared fixtures. All existing assertions remain. Runtime behavior and the seven staged patches are unchanged.

- Recovery now uses the catalogued regular lead tuple (1, 1, 1) and asserts the persisted target remains 0x21. BleService.c 408f8c in CONFIGURATION_REFERENCE.md confirms the same encoding for this lead type. The staged manager still rejects a new unsupported SOC selector before observation. compatibility_probe.py additionally reloads a saved legacy tuple and curve after a preferences update and checks that both survive intact for review without activating the profile.
- The cranking test now explicitly disables scheduled reads while leaving abnormal alerts enabled and checks both saved values before asserting no extra connection. The staged service forwards only supplied options. The probe verifies that omission retains a prior opt-in across reload and that it cannot run without an active history schedule.

Targeted 2/2 passed. The four-file compatibility suite passed 83/83 against the staged toolkit and 83/83 against the original toolkit. Staged validation passed 84/84. The offline compatibility probe passed. No hardware, vendor or live HA validation.

### api-1 offline dispatch check

Passed a focused check on saved traces 1b2fac, 1b2bb4, 1b2c08 and 1b2c54 and the four classes2.dex code items in VENDOR_WORKFLOWS.md. Checked both proxy assignments, incoming Method register v4 at 1766d0:0025, service invocation at 0029, metadata-only eager validation and the parse catch-all at 177050:002a. These are shared dispatch checks. Endpoint-specific acceptance remains open until the receiver, selected Method and result/error callbacks can be linked.

### VERSION-01 — one local version read

Run `python -B audit/version_probe.py ../recovery/files ../recovery/stage` from the repository with the existing offline dependencies. This uses the single saved command payload at 4129dc:0058, the production test connector, the staged toolkit and existing in-memory transport and store fixtures. No external connections. Expected local behavior is one version request, no automatic follow-up, and preservation of the last decoded version across a failed read and reload.

- Passed the constant, padding/encryption, production raw-only callback, truncated and joined rejection by the standalone decoder, unrelated notification, clean 2.1 capture and reload checks. With submission mocked, 1.6 and a nondecimal minor failed the staged guard. 1.7 reached the mock.
- **Failing assertion retained.** Two joined copies of the valid encrypted frame yielded ValueError on replay. A prior 2.1 candidate became unavailable both in memory and after reload. Require the failed raw attempt to remain inspectable without replacing the last decoded candidate. Do not mark stale data as fresh. Confirm device isolation and unchanged settings when fixing this in stage.
- Seven existing tests passed against the staged toolkit using the overlay described in experimental/beta14_regressions/README.md. These were test_version_capture, test_version_not_guessed, test_firmware_version_candidate, test_firmware_retains_success_after_failure, test_capture_persistence, test_timeout_retains_previous_candidate and test_late_frames_preserved. Full suites were not run.

### D15507 / D15507FF offline results at ce50fe1

Run `python -B audit/live_probe.py` and `python -B -m pytest -q tests/test_antigravity_protocol.py`. The probe reuses the connector fixture, production coordinator poll method, battery and statistics. HA services, scanner connections and storage are doubles. No BLE adapter or installed HA instance is used.

The existing connector suite passed six tests and four subtests including two recorded packets. Five of eight new test methods passed completely. Three methods produced four failing assertions.

- Valid sign, states 0/1/2, 0% and 100% passed. All 22 isolated invalid notifications failed the poll without advancing last success or changing battery values. Cases covered lengths 0–15, 17 and 32, wrong prefix, sign 2 and percentages 101 and 255. The next valid response recovered.
- Both reset suffixes passed alone, before valid data and after valid data. Independent and concurrent tracker simulations passed. Neither marker fabricated telemetry. Failed polls preserved the other entry and scanner cleanup completed.
- **LIVE-01, two failures.** A 13.30 V subscription-time frame followed only by reset counted as success. After a truncated first attempt a late 12.50 V callback from the first scanner completed the second attempt despite its reset-only response. Keep both tests red until the poll rejects stale callbacks.
- **LIVE-02, two failing subtests.** For (2,7) and (0,65535) the coordinator reported A/B instead of max/min. (7,2) and (8,8) passed. The staged standalone telemetry helper passed all four ordered pairs with raw values preserved and both reset rejections. It is separate from the production connector.

### Approved scope and baseline

Baseline live_probe.py failed four assertions in eight methods. version_probe.py failed cache retention with a joined frame. No hardware used.

### LIVE-01 and LIVE-02

10/10 live_probe.py including cancellation, late delivery, first reply and raw fields. Connector suite 6/6 plus 4 subtests. Synthetic only.

### VERSION-01 and progressive relevance

version_probe.py ../recovery/files ../stage08 passed joined, truncated, reload, isolation and fresh eligibility checks. Earlier live 10/10 and connector 6/6. No physical evidence.

### Production storage, discovery and lifecycle

HA 2025.1.4 modules with simulated HA/store/transport passed 5/5 via PYTHONPATH=. ../ha-test/bin/python audit/ha_component_probe.py. No HA runtime startup. lifecycle_probe.py . passed rollback and next tick. live_probe.py 12/12, connector 6/6 plus 4 subtests and version_probe.py ../recovery/files ../stage08 passed.

### Profile and migration acceptance

HA component 9/9 with new profile save, reload, legacy review, ID and calibration checks. profile_probe.py ../recovery/files . passed 288 combinations, 33 constants, 98 offered, 190 rejected and 21 curve cases. curve_transition_probe.py . and settings_restore_probe.py . passed.

### Ordinary history retention and daily interpretation

HA component probe 11/11 including DST, full inbox, future and naive anchors, duplicates, conflict and persistence rollback. history_probe.py . passed seven boundary cases. daily_probe.py ../recovery/files . passed 24 comparisons and six temperature pairs. chart_probe.py passed 690/750/720 points per series. lifecycle_probe.py . passed.

### Native actions and test archives

13/13 HA component checks, including admin rejection, schedule, preview/import, event deduplication, no-data preservation, context snapshot and offline final charge replay. protocol_probe.py extended for six DEX arrays. result_clock_probe.py passed two charge times and conflicting crank evidence. gauge_probe.py passed 39,612 voltage and 65,536 ripple cases plus zero chart. No hardware.

### Notification and diagnostic integration

17/17 HA component checks. Includes threshold rearm and failed save rollback, alarm delivery, duplicate suppression, two-entry isolation, historical ordering and redaction. Live 12/12, 36 abnormal comparisons, 52 interval values, nine threshold pairs, ten first alerts, settings restoration, 16 flag-5 fixtures and five SQLite cases passed. Ruff F/E9 clean.

### Device identity, authorization dependencies and crank routing

HA component 20/20 after reproducing duplicate discovery and absent crank report, including three version flag values without follow-up traffic. At the preceding validation gate root 17/17, stage08 84/84 and original and stage08 compatibility 83/83 each. The compatibility runner needs the original overlay directory along with tests. No hardware used.

### History attribution, native controls and Actions recovery

GitHub Actions run 50284012506 passed on eca1672 after adding the missing cryptography dependency. Clean Python 3.13 repository 17/17 and live 12/12. HA 2025.1.4 component 25/25 using simulated transports and stores. Lifecycle, history, daily, protocol and targeted stop-field probes passed. No device activity.

### Event controls, display units and upload recovery

HA 26/26 with no live HA instance. Event type mismatch and missing duration unit reproduced before correction. All registered action selectors, both entry isolates, chart, event clock, protocol, 39,612 voltage and 65,536 ripple comparisons passed. GitHub run 50284692950 passed on aebe537.

### Firmware evidence migration and device slot reconciliation

Python 3.13 clean suite 17/17 and live probe 12/12. Offline HA 2025.1.4 component 27/27 including the reproduced cached 99.9 versus decoded 2.1 mismatch. All 13 component probes passed (lifecycle, settings_restore, curve_transition, alert, settings, history, protocol, profile, daily, chart, gauge, result_clock, trip_marker). Dependency check passed for 98 packages. Ruff passed for changed Python modules in these batches. GitHub run 50285392044 passed on ffd194a. Added a separate offline component job.

### Firmware offers and local release verification

GitHub run 50285867073 passed both protocol and component jobs on 61f21e0. Clean Python 3.13 HA 2025.1.4 ran 27 component tests. Repo 17 and live 12 also passed. The new targeted DEX dispatch probe passed. Unchanged staged and cross-version suites retain their separately labelled results.

### Synchronization boundaries and out-of-order crank results

GitHub run 50286540645 passed both jobs on e1766b9. Reproduced late 9.01 V overriding 9.12 V. HA component 28/28 after fixing selection, including unknown event times, conflicts, reload and recovery. Daily, event clock and dispatch probes passed.

### Journey and diagnostic paths, isolated upgrade rehearsal

GitHub run 50287104797 passed on caa04d7. Expanded dispatch operands passed. Isolated HA storage rehearsal 1/1 passed against a clean component export. Real file-backed Store and service registry preserved firmware evidence and charge history across reload and removed only the selected entry. Mocked authentication and platform forwarding, no startup or radio. Added this check to CI.

### Post-upgrade command dispatch

GitHub run 50288215692 passed both jobs including the new storage rehearsal. Offline dispatch and protocol probes passed against the private DEX and current component including six-byte text padding and wait/retry bypass. No device effects tested.

### Device identity and trip field persistence

Private DEX configuration operand checks passed. Current component passed five SQLite cases and 16 marker fixtures. The journey summary probe requires the staged manager, which passed legacy and complete rows. The production manager lacks that staged method, so no production journey-summary pass is claimed. Stable identity and file-backed entry isolation passed in GitHub run 50288215692.

### Export isolation, calendar and timer semantics

Both GitHub jobs passed on 10105d5 (50289116906). Configuration operands passed. Current chart probe passed three SQLite ranges, both reversed resets and all series, pages and extrema on 690, 720 and 750 sample days. Staged parking tests passed 10 durations, two invalid bounds and expiry and restore simulations. No production timer claimed.

### Firmware client verification boundary

GitHub run 50338118291 passed both jobs on 7e0fedd. Expanded offline dispatch checks passed against the verified private DEX for file limits, addressing, both transfer checks and polling interval. No firmware operation or device read.

### Phase 1 configuration closure

phase1_probe.py passed six key reference sets and targeted DEX checks. configuration_operands.py passed. HA subset 7/7 with simulated Bluetooth. Discovery, case handling, options and restricted actions passed before a sandbox timeout. Firmware isolation, setup failure and diagnostics passed in an isolated rerun. These tests overlap the component suite. No physical validation.

### Phase 2A — activity evidence and journey integrity

activity_gap_probe.py passed targeted DEX checks and four synthetic word pairs on root. trip_marker_probe.py against root passed 5 SQLite and 16 flag-5 cases. Stage08 trip_page_probe.py, journey_summary_probe.py and 13 journey-view tests passed. staged_gap_probe.py reproduced a detached annotation after reanchoring and an export duplicate. These are open staged limitations, not release passes.

### Phase 2B — data export and chart assessment

chart_probe.py against root passed three SQLite ranges, two inverted resets, chart operands and all three series on 690/720/750-sample days. Shared HA subset 9/9 includes history, events, permissions, diagnostics, rollback and removal. Stage08 export reproduced a duplicate between mutable pages. These checks are not frontend validation.

### Phase 2C — location, visibility and support

Run support_gap_probe.py and removal_probe.py with the private evidence root. Location, visibility and share operands passed. Ten device deletion predicates isolated the selected entry and retained shared GPS. Shared Phase 2 HA subset 9/9, including diagnostics, rollback and removal, counted once. HTTP authorization, UI and physical behavior remain untested.

### Phase 3A — vendor request and response contracts

vendor_contract_probe.py passed 20 contract checks, distinct route comparisons and ten indexed payload reads in seven methods. No live requests. A matching method selection and concrete consumer are still required for each partial row.

### Phase 3B — receiver provenance and response handling

vendor_dispatch_probe.py passed against both verified DEX files. It checked 55 type/field references, 34 receiver sources matched to 35 call sites, two activity reflection sites, adapter and error paths, ten data casts and two null page inputs. vendor_contract_probe.py passed all 20 contracts. Ledger and scoped Ruff checks passed. These are static results only.

### HIST-MIX — explicit recovery of ordinary readings

The original HA mixed review and trailing notification regressions failed before correction and now pass. Repository 23/23, simulated live 12/12, HA component 30/30, isolated HA storage 1/1. Activity, marker and chart probes passed. A separate temporary legacy overlay comparison used compat08 tests, overlay files and btr_dev with component toolkit modules copied over. Ran test_sync, test_history_bounds, test_reconcile, test_skipped_history and test_manager. Commit 396220d passed 62/87 and current passes 63/87. Both saved vectors now pass in one test. The same 24 failures remain across two manager classes for legacy APIs, automatic or offset attribution, guided test and configuration permissions and journey methods. No existing assertion changed. Earlier staged results describe different artifacts.

### Legacy capture and offset review

Two offline review tests passed. The same 87-case legacy manager comparison improved from 63 to 69 passes. Summary, nonzero offset review and legacy anchor review pass in both classes.

### Legacy compatibility — explicit point review and interrupted configuration

Legacy comparison 63/87 to 77/87 with unchanged tests. Ten failures represent five incompatible legacy contracts run twice. Current repository 27/27, HA component 32/32, simulated live 12/12 and isolated storage rehearsal 1/1 passed. test_interrupted_profile_upgrade reproduced a stale verified flag before correction. Hardware remains 0/10.

### G14-03 — isolated charging archive upgrade

Expanded HA storage rehearsal passed with radio forbidden. Verified distinct 10 and 201 mV fixtures, one-time assessment, candidate status, removal and profile retention. Current unit 27/27, simulated live 12/12 and HA component 32/32 passed on the unchanged component. Legacy overlay 77/87 with five distinct documented conflicts.

### EVENT-03 — receipt conflicts and archive filters

HA component 33/33 passed including offset-equivalent conflicts, recovery and tracker isolation. Offline gauge probe passed 39,612 voltage and 65,536 ripple comparisons. No active test or hardware claim.

### Offline package verification

Run ../ha-test/bin/python -B audit/package_probe.py from the clean repository. Packaged HA 33/33 and file-backed upgrade, reload and entry removal passed with simulated Bluetooth. Repository unit 27/27 and simulated live 12/12 passed separately. Previous legacy comparison remains 77/87 with five distinct conflicts. No release or physical validation.

### Two-entry HA loader rehearsal

Offline package_probe.py passed. HA component 33/33 plus file-backed storage and loader checks. Verified 24 distinct registrations per entry, saved settings, a renamed unavailable voltage entity, user-disabled temperature, reload and isolated unload. Unit 27/27, simulated live 12/12. Prior legacy comparison 77/87 remains separate.

### Phase 5 — offline verification and candidate hold

The 69-file ZIP passed byte comparison, 34/34 HA component checks, file-backed upgrade and two HA starts against the same disposable registries. Both entries retained 24 unique sensor IDs each. Renamed voltage stayed unavailable offline and disabled temperature stayed disabled. Legacy comparison 77/87 reproduced exactly five conflicts twice. All five reviewed in DEVELOPMENT_GAPS.md. Existing unit 27/27 and simulated live 12/12 apply to the unchanged component.

### Phase 5 reopened — Beta 13 upgrade hold

Reproduce with the archived TG2 contracts, detail page and Beta 13 settings. Check installed client calls against the HA service registry, payloads, response keys, admin restrictions and error handling. Verify safe reads and previews, native preferences editing, unrelated fields, entity identities, archive and schedule persistence across two starts. Unsafe operations must remain blocked and visibly unavailable. Prior 34 component passes did not exercise these client contracts.

### PREF-01 — restore native local preferences

test_beta13_preferences failed on missing menu before the fix and passed after it, including reload, two-entry isolation and rollback on failed storage. No physical test.

### ENTITY-01 — registry continuity in the archived Beta 13 fixture

Reproduced 19 orphaned diagnostics with the Beta 13 fixture. After correction 40/40 existing registrations per entry retained IDs and disabled settings. Three new IDs per entry. 35/35 component tests passed.

### Beta 13 handover — TG2-01 remains open

Package at e5b28b9 passed 36/36 component checks, storage, two starts, two-entry reference upgrade and malformed archive isolation. A disposable source-only downgrade reproduced loss of four newer keys after save. Use only matching full backup recovery with separate consent. No physical checks.

### TG2-01 — battery workspace and detail replacement

Chromium simulated HA probe passed for all seven actions, two trackers, mobile and desktop layouts, confirmation cancellation, preview invalidation, access control and response metadata. Node session checks passed 2/2. Prior HA component 36/36 and reference upgrade remain applicable to unchanged component tree. No real frontend or physical test.

### TEST-01 and REL-01 — current Core and candidate metadata

Current Core passed 36 component tests, file storage, two simulated starts, Beta 13 migration and source-only downgrade risk rehearsal with the corrected fixture on the prior payload. AwesomeVersion places the proposed RC above Beta 13 and below 1.0.5. Retest paired files before use.

### Revised Phase 6 preflight — paired 1.0.5-rc.1 candidate

HA 2025.1.4 and 2026.12.2 each passed 36/36 component tests plus storage, loader and Beta 13 upgrade checks. Both reproduced the downgrade hazard on copies. Node 3/3, Chromium sandbox with seven actions, both routes, Back, confirmation names, four layout/theme cases and warm-cache byte/MIME checks passed. No real Safari, live UI or hardware pass.

### TG2 unified motorcycle details

Node 4/4. Synthetic Chromium checked both bikes, seven simulated actions, incomplete chart intervals, navigation and mobile layout. Loopback warm-cache, MIME, byte and package checksum checks passed. Live dashboard, Safari and hardware pending.

### Monitoring HTTP form repair

HA 2025.1.4 and 2026.12.2 each failed four serialization cases before the fix. Packaged component 37/37 on each after, including strict JSON, nonfinite rejection and saved offsets. Storage, loader and Beta 13 upgrade probes passed. Source-only downgrade remains unsafe.

### RC2 backend package

HA 2025.1.4 and 2026.12.2 passed rc2_upgrade_probe.py from c7c70ef to packaged RC2 with all 48 synthetic identities retained, including renamed and disabled sensors. Each package probe passed 37/37 plus storage, loader and Beta 13 upgrade checks. No live or physical validation here.

### RC3 · scoped TG2 handoff

RC2 → RC3 retained 48 sensor identities on each HA version. Packaged HA 2025.1.4 and 2026.12.2 each passed 40/40, loader, storage and Beta 13 upgrade probes. Protocol 27/27, synthetic live 12/12, Node 6/6, warm cache and mocked Chromium including dropped and delayed replies, stale callbacks, independent controls, waveform gaps and both bike routes passed. No new hardware sign-off.

[Event routing](EVENT_ROUTES.md) · 72 DEX dispatch cases, five request encodings, synthetic mixed-frame capture and six named bodies passed. Hardware pending.

## [Local event review](EVENT_REVIEW.md)

Run event_scope_probe.py, event_parser_probe.py and event_sequence_probe.py with the private files root. Passed nine synthetic parser vectors, interruption, two-device lookup, no-result handling, timer cancellation, late final delivery and same-second replacement. No Android runtime or physical radio used.

### Event follow-up

Run event_sender_probe.py (Androguard), named_methods_probe.py (includes
event_lifecycle_probe), event_comparison_probe.py, event_sequence_probe.py,
event_dependency_probe.py, event_routes_probe.py and event_parser_probe.py
with the private files root. Passed 77 reference checks, service/version
checks, four scheduler/manual cases and three active-stage refusals,
plus the previous parser, storage and interruption gates. See
[offline scope](EVENT_FOLLOWUP.md). Physical validation unchanged.

### RC7 dependency review on RC6

Run tests/test_event_boundary.py through unittest discovery. Check closed callbacks, overlapping independent trackers, simulated write failure and recovery, schedule gates and over-limit history. A simulated busy transport does not identify another real client. No active charging or live operations. CI result pending at introduction.

RC6 boundary tests passed 3/3 on the recovered workspace. The four comparison vectors, six scoring invariants and pinned address, scope and rendering checks passed. See [address selection and history display](ADDRESS_RENDER.md). No hardware credit.

RC7 entry gate passed on RC6. rc7_gate_probe.py verified Android order and 110 assignments across 13 areas. P10-AXIS verified two bodies. Hardware unchanged.

### RC7 · 8bbafc9

[CI](https://github.com/khalidaljasim/Battery-Tracker-Plus/actions/runs/52906598596)
passed protocol, both component jobs and paired packaging. Local suites passed
30 repository, 17 mock live, 9 Node, 41 component cases per HA version
(2025.1.4 and 2026.12.2), seven simulated browser actions and warm cache.
Both RC6 upgrade rehearsals preserved 2 × 24 sensor IDs. All pair checksums
passed. Four event comparisons include successful alert-off capture and FF.
No hardware credit. The older Beta 13 downgrade rehearsal still shows
state loss on code-only rollback. Preserve matching stores and configuration.
