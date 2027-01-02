# Battery Tracker Plus checkpoint

[Saved-bike callback order](RC7_RECONNECT.md#reconnect-ordering) · Verified both callback inputs and the asynchronous observer handoff in Android 1.4.4. Moving the only synthetic tracker status changed the sync.6 result for both flags. No runtime changes or live evidence.

[RC7 sync.6](RC7_RECONNECT.md) · Backend a93c188 adds reconnect with a scoped provider for scheduled and manual cranking sync. Simulated server decisions and tracker replies only. No bundled client, deployment or hardware evidence. Last reported install sync.4.

[Independent connected check](RC7_VENDOR_CHECK.md) · Standalone diagnostic for both saved bikes. Pinned package preview and simulated responses passed. Next obtain separate consented server observations for Ducati and Honda. Hold installation.

[Connected client dependencies](VENDOR_WORKFLOWS.md#connected-client-dependencies) · The bundled service property and beacon startup gate are verified. No separate login call was found in the scoped connected path. Next evaluate vendor acceptance only against independent evidence. No install.

[Android identity](ACTION_PATHS.md#identity-evidence-for-the-connected-check) · The shared request path reads the locally initialized identifier. No separate manufacturer credential requirement was established. A vendor client is a sync.5 implementation dependency. Hold installation. Future claims must distinguish APK facts, HA decisions, observed hardware and unresolved server behavior.

[RC7 sync.5](RC7_VENDOR_CLIENT.md) · 0e4c3c0 implements the connected check with an external vendor client. No client is bundled. Hold installation. Next obtain manufacturer authorization support for HA. Last reported install is sync.4.

[RC7 saved bikes](RC7_AUTHORIZATION.md#enrollment-and-saved-bikes) · Both enrollment and reconnect can call checkMac. Supplied reports show sync.4 installed and both cached replies replayed. Next inspect the first fresh scheduled cycle following a known start on each bike. Earlier installation holds and saved-replay requests below are historical.

[RC7 paired authorization tests](RC7_AUTHORIZATION.md#paired-authorization-tests) · Offline paired startup tests passed. No release change. Next inspect each fresh post-start sync.4 trace. Firmware enforcement and vendor acceptance remain unknown.

[Standing scope for future HA builds](APK_HA_MATRIX.md#standing-ha-scope) · Exclude GPS tracking and parking location features. Retain non-GPS trip functionality and APK evidence.

[RC7 supported diagnostics](RC7_DIAGNOSTICS.md) · c2dc4ab adds HA entry diagnostics. Direct file access unavailable. Feature-branch publication authorized for Ducati and Honda. No deployment. Validate each entry independently.

[RC7 authorization](RC7_AUTHORIZATION.md) · fcab353 supersedes 710e42e. Next check existing per-entry saved replies. Hold publication.

[RC7 startup](RC7_STARTUP.md) · Candidate 710e42e. Hold publication pending evidence of the authorization reply and independent hardware checks.

[RC7 reconciliation](RC7_RECONCILIATION.md) · Candidate 07b57c3 verifies live data after cranking and labels guided charging receipts. Startup differences remain explicit. Publication held pending controlled validation.

[RC7 mixed history](RC7_EVENTS.md) · 81812b1 corrects the repeated maximum request on validated mixed history. Deployment remains held. See the current evidence and initialization difference below.

[RC7 event correction](RC7_EVENTS.md) · Source 04e8582, web ef0d9d9e617cbb2a. Manual and rolling crank sync use the APK history count and a shared connection. Guided charging sends require three separate actions. Publication held. Next compare per-bike initialization, delivery and timing evidence.

[RC7 local sync.4](RC74.md) · Local 0fedf0e. No push or live change. Next require independent tracker evidence for delivery, timing and calendar anchoring. Offline previews cannot establish these.

[RC7 sync and charging](RC73.md) · Local fba0e54 only. Both package checks and four upgrade rehearsals passed. Hold push and installation. Next obtain independent evidence for charging delivery, actual BLE throughput and per-bike cranking before claiming parity. Active sends remain disabled.

[RC7 offline comparison](RC7_SYNC_COMPARE.md) · Hold parity sign-off. Next exercise a distinct second history transfer offline, including busy, interrupted and suppression branches. No HA changes.

[RC7 automatic synchronization](RC72.md) · Offline sync checks passed on both HA versions (45 each), repository 30, mock live 17, frontend 9 and Chromium. See [paired handoff](RC72_OPENCODE.md). Require successful CI and a verified backup before owner installation. No live action. P10-PAINT remains separate.

[Separate TG2 test views](RC71_TG2.md) · Frontend 9010ec3ea5076c77 passed offline browser and cache checks. Next verify both bikes on TG2 after owner installation. Physical checks remain 0/10. General queue remains P10-PAINT.

[RC7](RC7.md) · Pin 8bbafc9d0829be2e6637605bfb7dc9762fc9f477. [Installation prompt](RC7_INSTALL_PROMPT.md) requires owner execution. Four CI jobs passed. Read opt-in and alert delivery are independent. Retain clean scheduled history, per-entry locks and disabled active charging. Physical checks 0/10. No live change. General audit resumes at P10-PAINT.

[Address and history display](ADDRESS_RENDER.md) · RC6 boundary tests 3/3 passed offline. Same-address replacement is possible. Session necessity remains open. [Scoped RC7 decision](RC7_GATE.md) passed for opt-in and display only. Next general queue P10-PAINT.

[APK-01 through APK-12](EVENT_FOLLOWUP.md) complete offline. No direct erase found. Manual empty result cause unresolved. Resume P10-RENDER at 4232f8 and 422418. RC6 unchanged.

## Local cranking and charging review

[Feature review and evidence limits](EVENT_REVIEW.md) · 37 additional named bodies, DEX parser and failure paths, two-device synthetic SQLite replay. Resume the general APK queue at P10-RENDER 4232f8 and 422418. Do not repeat the event review. Only reopen for new code paths, runtime evidence or a failed check. No implementation, deployment, physical test or new release. Vendor rows remain open.

## Android cranking and charging · phases 3–6

[Evidence and RC6 reconciliation](EVENT_ROUTES.md) · six named bodies, 72 prefix routes and synthetic mixed traffic verified. No HA changes. Tracker retention and session dependency unproved. No active device operations. General next task P10-RENDER, 4232f8 then 422418.

## Android event path clarification

[Charging page triggers](WORKFLOWS.md#charging-page-triggers--android-144-build-29) links the three default prompts to individual Test clicks. Verified against base APK layouts, resources and classes.dex. Bluetooth dependency and action path probes passed. No workflow score change. Keep P10-RENDER as the general queue head.

## RC6 paired candidate

[Stored test visuals](RC6.md) · f1df612 component and frontend trees. Use [RC6 instructions](RC6_OPENCODE.md) with the full approved CI SHA. No live installation here. The Android audit resumes below. No score change for release work.

Report [static checklist v1](STATIC_PROGRESS.md) from python audit/static_progress.py. Initial baseline 49.944/100. [Event follow-up](EVENT_FOLLOWUP.md) advances 50.561 to 50.776/100. Address and rendering checks bring the score to 52.621/100. Other linked bodies 431/4,982. Legacy workflow ratios are separate.

## Active checkpoint · Android named methods

[Named application methods](NAMED_METHODS.md) · 705 bodies reviewed, 292 citation-only matches and 397 open. The local sync merge accepts equal timestamps. Semantic and relevance remain 155/176.

**Next APK task** P10-PAINT · inspect 42283c and 4227c8 for paint and measurement.

## Previous checkpoint · Android static review

[Static review](PHASE_3.md) found no packaged implementation of the 37 abstract service methods. [Crank chart axes](ALGORITHM_REFERENCE.md) verified. Vendor binding evidence gates apply only to the affected workflows. Semantic and relevance remain 155/176.

**Next APK task** P10-PAINT · inspect 42283c and 4227c8 for paint and measurement.

## Previous checkpoint · Android binding review

[P9 evidence stop](PHASE_3.md) closed the linked lifecycle and proxy alias checks. None bound a pending API. Semantic and relevance remain 155/176.

**Next APK task** P10-PAINT · inspect 42283c and 4227c8 for paint and measurement.

## RC5 TG2 mobile hotfix

Reported live backend b5d7720 remains installed. TG2 returned to RC4 URLs. Frontend build cab77d4bff3de4cf awaits guarded three-URL promotion only. Use a fresh isolated directory. Do not repeat backend installation. Physical groups remain 0/10.

## Previous checkpoint · Android field writers

[Reflection writer discovery](REFLECTION_BOUNDARY.md) progressed from 1/49 to 49/49 fields covering 62/62 field-fed calls. No additional vendor workflow bound. Semantic and relevance remain 155/176.

**Next APK task** P10-PAINT · inspect 42283c and 4227c8 for paint and measurement.

## Previous checkpoint · Android event dispatch

[Bus dispatch and reflection wrappers](REFLECTION_BOUNDARY.md) checked two callback arms and five forwarding sites without identifying an API selection. Semantic and relevance remain 155/176.

**Next APK task** P10-PAINT · inspect 42283c and 4227c8 for paint and measurement.

## Previous checkpoint · Android reflection boundary

[Reflection review](REFLECTION_BOUNDARY.md) checked 249 additional sites. Three SDK version lookups leave api-13 partial. Semantic and relevance remain 155/176.

**Next APK task** P10-PAINT · inspect 42283c and 4227c8 for paint and measurement.

## Previous checkpoint · Android ui boundary

[Direct UI references](PHASE_4.md) checked 144 additional resource operands. The scoped set outside the linked methods is now 151/151. Semantic and relevance remain 155/176.

**Next APK task** P10-PAINT · inspect 42283c and 4227c8 for paint and measurement.

## Previous checkpoint · Android replay teardown

[Replay and empty-body handling](UPLOAD_IDENTITY.md) verified under FINAL. No remote retrieval established. Semantic and relevance remain 155/176.

**Next APK task** P10-PAINT · inspect 42283c and 4227c8 for paint and measurement.

## Independent RC5 handoff

[Release evidence](RC5.md) and [installation](RC5_OPENCODE.md).
Owner-controlled RC5 installation using RC5_OPENCODE.md pinned to b5d7720. Observe scheduled recovery independently per entry. No forced tracker operations.

## Previous checkpoint · Android subscribers

[Static evidence](SUBSCRIBER_PATHS.md) and subscriber_probe.py passed against
build 29. All 35 indexed sites lead to 17 known operations. api-22/23/17/18
still need bound retrieval paths. Semantic and relevance remain 155/176.
No integration or hardware changes.

**Next APK task** P10-PAINT · inspect 42283c and 4227c8 for paint and measurement.

## Independent handoff · Phase 8 offline candidate

**Owner-controlled RC4 installation via audit/RC4_OPENCODE.md. First confirm backend, independent backups and entry mappings. Collect existing passive observations for both trackers. No new reads, active charging, writes or automatic deployment.**

[RC4 offline release candidate](PHASE_8.md) resolves EVENT-04 and EVENT-05 in code. GitHub Actions run 51483315872 passed 4/4 jobs at 283b26c. Component 41/41 on both HA versions, Node 7/7, live 12/12, repository 27/27. No live install. Physical acceptance 0/10. Charging acquisition and related controls remain restricted. Semantic and relevance counts remain 155/176.

## Previous checkpoint · Phase 7 hardware boundary review

**Phase 8 — fix EVENT-04 and EVENT-05 in the development worktree. Test the shared backend and TG2 offline. Keep active operations disabled.**

[Ten checks](HARDWARE_VALIDATION.md) defined across two independent entries, 0/10 physically verified. EVENT-04/05 can be corrected offline. No installation, tracker operation or hardware claim.

## Previous checkpoint · Phase 6 reconciliation complete

**Phase 7 — reconcile the ten hardware checks in HARDWARE_VALIDATION.md with Phase 6. Start with backend identity, existing per-entry crank evidence and the distinction between an empty archive and a failed read. No live requests, deployment or tracker writes. RC3 frozen.**

[Phase 6 RC3 comparison](PHASE_6.md) maps 110/110 adaptation rows to 13/13 local areas. EVENT-04 reproduced through restored state. EVENT-05 adds a missing eligibility guard. No semantic or implementation credit for the comparison. Semantic and relevance counts each remain 155/176. 20 partial, FINAL pending. Historical implementation count 11/13, open defects 1 → 2, hardware 0/10. Release held.

## Previous checkpoint · Phase 5 relevance complete for verified rows

**Phase 6 — reconcile protocol-2, database-0, G14-01 and fragments-14 against RC3 capture, coordinator, restored state and TG2 display. Start with EVENT-04 in EVENT_DEPENDENCIES.md. Record acceptance cases without implementation. RC3 frozen.**

[Phase 5 relevance](PHASE_5.md) covers 155/176 rows, up from 80. The 110 adaptations, 44 deferrals and one evidence-only decision leave 20 vendor contracts unresolved and FINAL pending. Semantic verification remains 155/176. No permanent exclusions. Implementation 11/13, hardware 0/10, release held. The Phase 5 ledger check and offline event characterization passed. EVENT-04 remains reproducible.

## Previous checkpoint · Phase 4 accounting

**Phase 5 — assess START, INIT, BLE, TX and HIST together using the existing startup, recovery and event traces. Record HA value, dependencies and unresolved edges per row. RC3 frozen.**

[Phase 4 accounting](PHASE_4.md) reconciles linked methods, resource exceptions, reflection, native boundaries and delayed event acknowledgements. 155/176 verified, 20 partial, FINAL pending. EVENT-04 and hardware checks remain open.

## Previous checkpoint · Phase 4 upload identity

**Phase 4 — account for method, resource, dynamic and native references using the saved indexes. Resolve the ninth native class at ordinal 6066. RC3 frozen.**

[Phase 4 upload identity](UPLOAD_IDENTITY.md) traces captured-bean replacement and missing-owner cleanup. No new remote retrieval binding. 155/176 verified, 20 partial, FINAL pending. EVENT-04 and hardware validation remain open.

## Previous checkpoint · Phase 4 test page reconciliation

**Phase 4 — follow the D15503 positive result from 1c4080 into CrankDao.replace (40ca88) and its upload acknowledgement. Trace duplicate timestamps, failed saves and pending retry ownership against HA event storage. RC3 frozen.** Reuse P2-02 and PATH-PROFILE-GATE. Focus on record identity across retries and replacement. Do not repeat the parser or pager inventory.

[Event pages](EVENT_PAGES.md) resolves index fallback and distinguishes position, MAC and callback timing. Three static groups passed. Reordering and callback races remain runtime questions. 155/176 verified, 20 partial and FINAL pending. EVENT-04 and tracker retention remain open.

## Previous checkpoint · Phase 4 re-enrollment

**Phase 4 — trace test-page reuse across a device switch and activity recreation. Start at 41a9f4/41a378 pager adapters and follow fragment identity, loaded-bean invalidation and late events. RC3 frozen.** Reuse PATH-TEST and P2-01. Check whether saved results can outlive the selected address or deletion. Reconcile only with existing HA entry and archive paths.

[Same-address re-add](REENROLLMENT.md) covers explicit versus application-error cleanup, cache visibility and the profile requirement for event storage. Two static checks and six synthetic cases passed. 155/176 verified, 20 partial, FINAL pending. EVENT-04, tracker retention and hardware validation remain open.

## Previous checkpoint · Phase 4 recovery reconciliation

**Phase 4 — trace same-address re-enrollment after removal. Compare 1e7e68 selector 6 with the 401 delete set and follow retained Record_Table and Version_Table rows through first display and replacement. RC3 frozen.** Reuse STORAGE.md and PATH-CLEAR. Test for stale flags or firmware after re-add using only synthetic SQLite fixtures. Preserve provenance and do not infer runtime retention.

[Recovery](RECOVERY_PATHS.md) traces phone deletion, partial failure, UI and scanner callbacks. No automatic restore or cloud binding established. Four probe groups passed. History checkpoint 880a9f4 remains valid. 155/176 verified, 20 partial, FINAL pending. EVENT-04, native and dynamic coverage, and hardware sign-off remain open.

## Previous checkpoint · Phase 4 history reconciliation

**Phase 4 — trace application-code 401 recovery from 1b2c54 through its UI and lifecycle consumers. Check whether identity or battery rows are restored and reconcile api-1/2/3/4/9/10. RC3 frozen.** Reuse PATH-IDENTITY for cleanup and startup guards. Follow downstream actions only. Keep unbound vendor declarations partial.

[History evidence](HISTORY_PICKER.md) joins date selection, local indicators, export and preflight. Four probe groups and three chart fixtures passed. No new remote bindings. The mode 2 trigger and runtime month ordering remain unconfirmed. 155/176 verified, 20 partial, FINAL pending. EVENT-04 and hardware sign-off remain open.

## Previous checkpoint · Phase 4 action reconciliation

**Phase 4 — follow HistoryActivity from 1b989c:02a8–02fd through date selection, range, export and timestamp handling. Reconcile local and remote data sources against api-16/17/18/21. RC3 frozen.** Reuse established anchors and upload traces. Identify actual consumers before assigning a remote dependency.

[ACTION_PATHS.md](ACTION_PATHS.md) closes the enrollment handoff and traces test navigation, registration and local identity. Four static checks under FINAL. Managed calls reach 35 of 37 native declarations. Two AVIF callers, native bodies, dynamic targets, remaining method/resource accounting and final reconciliation remain open. No new vendor bindings. 155/176 verified, 20 partial, FINAL pending. EVENT-04 and physical validation remain open. No integration changes.

## Previous checkpoint · Phase 4 enrollment

**Phase 4 — trace the AddNo2/AddNo3 profile handoff through save, cancellation and device registration from 4174e8, 418a4c and 417e60. RC3 frozen.** Reuse WORKFLOWS.md rows 3–4 and earlier profile evidence. Focus on unaccounted callback, resource and persistence branches. Keep remaining native wrapper callers, dynamic targets and 20 vendor blockers open.

[Enrollment](ENROLLMENT.md) covers camera input, service cache, Android listing and managed Barhopper calls. Offline checks passed. No runtime selection or hardware sign-off. EVENT-04 remains open.

## Previous checkpoint · Phase 3 evidence review and Phase 4 native bindings

**Phase 4 — trace device setup and barcode inputs to the managed callers of the indexed native wrappers, starting with BarhopperV3 (ordinal 6105). RC3 frozen.** Reuse [native evidence](NATIVE_BINDINGS.md) and the saved method and resource indexes. Account for application methods and resources independently. Keep unbound native exports, dynamic targets and all 20 vendor rows open. No full scan or development.

Phase 3 has no newly supported closures. The six groups and 20 operation IDs match the partial ledger. Revisit individual rows when new receiver or subscriber evidence arrives. EVENT-04 remains open. Counts unchanged.

## Phase 2 event trace complete · prior checkpoint

**Phase 3 — review the 20 partial workflows against PHASE_3.md evidence gates, beginning with api-1. RC3 frozen.** Check for new offline receiver and subscriber evidence before repeating any search. Prioritize shared record paths api-22/23 if new evidence exists. Phone DAO reads do not close vendor rows. Retain exact blockers and proceed to independent accounting if no additional evidence exists.

[Event trace](EVENT_DEPENDENCIES.md) documents four supplementary checks, open EVENT-04 and missing physical evidence. Event and clock probes passed as characterization. RC3 still conflates negative outcomes. APK 155/176, relevance 80/176, component 11/13, hardware 0/10. No deployment.

## Android audit restart point · Phase 1 static trace complete

**Historical Phase 2 scope**. Start at CrankDao.replace (1c4080:00b9), trace phone storage to the displayed event and compare HA capture → archive → query. Follow the separate charging parser at 19a258:052f and synchronization paths. Distinguish skipped, failed, FF, incomplete and stored outcomes before attributing an empty list to the tracker. Use [Phase 1](BLUETOOTH_DEPENDENCIES.md) and existing traces. No scan, writes or live calls.

RC3 frozen. Sequence after Phase 2 is the 20 partial workflows, method/resource/native accounting, relevance, reconciliation, hardware limits, then development in Phase 8. Prior numbered release milestones below are separate. TG2 frontend deployment was reported, installed backend unconfirmed. No deployment task is active.

Phase 1 offline probe and ledger checks passed. Four static checks under FINAL do not increase the 155/176 verified count. Hardware dependencies remain open.

## Historical RC3 · scoped TG2 handoff

**Prior handoff** — Follow RC3_TG2.md for the three isolated TG2 iframe URLs only. Verify in the live browser. Full BLE status, recovery, crank scheduling improvements and simplified settings require a separately authorized shared BM7 backend upgrade. Physical validation remains pending.

RC2 was visible in owner screenshots. The reported stuck request and empty archive do not demonstrate a device fault. RC3 limits browser waits and isolates section controls. It graphs existing crank samples by index. The paired component reports per-entry link state, passive sightings and last crank attempt, bounds reads, backs off after poll failures, handles a brief opt-in crank conflict and saves a simple local profile. No automatic opt-in or new protocol claims.

RC2 → RC3 retained 48 sensor identities on each HA version. Packaged HA 2025.1.4 and 2026.12.2 each passed 40/40, loader, storage and Beta 13 upgrade probes. Protocol 27/27, synthetic live 12/12, Node 6/6, warm cache and mocked Chromium including dropped and delayed replies, stale callbacks, independent controls, waveform gaps and both bike routes passed. No new hardware sign-off.

Run `python -B audit/local_status.py` for counts and `python -B audit/next_task.py` for the separate Android queue. Local reconciliation and component acceptance count the fixed groups in COVERAGE.json independently. Hardware, live HA and RC validation remain open. No physical writes or deployment. Use PYTHONPATH=/tmp/agdeps if needed.

## Separate full APK queue

The selector has no ready full-audit row. 155/176 verified, 20 vendor rows partial, FINAL pending. Relevance 80/176. The local groups remain 13/13 reconciled and 11/13 implemented. Charging, controls, mixed history, independent release checks and hardware acceptance remain open.

**Phase 3 evidence gate** — Start with [the six groups](PHASE_3.md) and the individual blocked_on_evidence requirements. For api-1 obtain an existing sanitized offline trace or matching app code that binds method 25127 to its ApiStores receiver, triggering handler and result/error subscriber. Method IDs, code offsets, receiver identity and control flow are sufficient. Do not collect credentials, token values, real identifiers or request contents. Do not repeat name searches, reconstruct inventories or contact vendor services. Apply the same rule per operation, clearing only the proven blockers. No new local dependency or permanent exclusion was established.

Use the verified private files at /workspace/recovery/files, targeted code-item traces in /workspace/recovery and patched candidate at /workspace/recovery/stage. If the candidate alone is missing, apply experimental/beta14_regressions/01 through 07 in order to a fresh private copy of beta14-gap-work. Never reapply to an already patched tree.

## Completed since 9b21b2c

- [x] api-0 request encoding and callback branches in VENDOR_WORKFLOWS.md (18aa0e2).
- [x] LIFE-01 unload rollback including transient schedules, cancellation and next scheduled tick (de36b43 and follow-up probe).
- [x] Ordinary history selection and timestamp spacing (afeb7db), separate daily flags (7b9ea3c).
- [x] Crank chart and alert endpoints (4db3b0b), alarm edits and profile changes (d48900f).
- [x] Parking expiry with legacy timer preservation (34b5860), legacy journey summaries (e8d4161).
- [x] Fresh replay matched stage. Staged validation 84 passed and all 20 offline probe scripts passed. See ACCEPTANCE_TESTS.md for the original cross-version failures and their resolution.
- [x] After ae085ca, resolved both compatibility fixture conflicts. Recovery checks target 0x21 and scheduled cranking uses explicit opt-out. Legacy review data and omitted preferences survive reload in the offline probe. Targeted 2/2, cross-version 83/83, original 83/83 and staged validation 84/84 passed. No runtime changes or patch replay.

## Queue maintenance

Use local_status.py for current counts and next_task.py for dependency checks. The 01–07 private stage is intact. ../stage08 is a separate copy with 08-version.patch. The HA probe uses PYTHONPATH=. ../ha-test/bin/python audit/ha_component_probe.py. No live access.
