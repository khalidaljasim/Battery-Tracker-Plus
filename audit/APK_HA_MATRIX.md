# APK and Home Assistant reconciliation

[Independent connected check](RC7_VENDOR_CHECK.md) · The standalone api-0 diagnostic tests a server response. It leaves the integration and protocol-1 acceptance unchanged.

## Standing HA scope

The owner excludes phone GPS tracking, parked-vehicle finding, parking maps and navigation, and GPS-dependent trip tracking from future HA builds for all trackers. These features serve the phone's parking locator. Leave them out of HA parity gaps and release blockers. Preserve non-GPS trip data and assess its functionality separately. Keep the Android evidence and audit counts independent of this scope decision. Earlier location-related proposals are historical.

## Implementation history

[Connected client dependencies](VENDOR_WORKFLOWS.md#connected-client-dependencies) · Android uses bundled configuration and a local preference on beacon entry. The HA client registration interface is a design choice. No change to Android account row status or hardware acceptance.

[Android identity](ACTION_PATHS.md#identity-evidence-for-the-connected-check) · The official app initializes its identifier locally. RC7 requires an externally bound adapter by design. The server’s requirements for an independent integration remain unknown.

[RC7 sync.6](RC7_RECONNECT.md) · The [callback timing comparison](RC7_RECONNECT.md#reconnect-ordering) distinguishes an early observation from a post-submission reply. api-0 and protocol-1 now run before preflight on both sync paths with explicit provider permission. Existing read-only behavior is unchanged without it. Android identity, refusal actions and offline grants remain separate.

[Earlier RC7 sync.5](RC7_VENDOR_CLIENT.md) · api-0 and protocol-1 have a conditional HA implementation. Authorization on reconnect, early and offline actions and lock commands were outside sync.5. No vendor client is bundled.

[RC7 paired authorization tests](RC7_AUTHORIZATION.md#paired-authorization-tests) · The Android refusal path attempts a lock and prepares an anti-piracy warning. HA simulations isolate provider refusal from tracker status. Live vendor integration remains absent.

[RC7 saved bikes](RC7_AUTHORIZATION.md#enrollment-and-saved-bikes) · HA duplicate prevention covers local enrollment. Reconnecting in Android can separately invoke a vendor decision. HA lacks a supported provider. No need to remove or re-add either HA entry to check scheduled reads.

[RC7 supported diagnostics](RC7_DIAGNOSTICS.md) · Authorization and profile observations are passive. Each sync attempt reports only its own outcomes.

[RC7 authorization](RC7_AUTHORIZATION.md) · Startup is conditional. Neither event handler repeats the vendor decision. Firmware dependencies remain unverified.

[RC7 startup](RC7_STARTUP.md) · D15509 and conditional D15508 have a reviewed HA path. No vendor lock or unlock. No proof that either device emits D15502 independently.

[RC7 reconciliation](RC7_RECONCILIATION.md) · Both D15507 return sites map to the fresh telemetry check. Android clock, authorization and profile submission are outside the local read path. The startup sequences differ.

[RC7 mixed history](RC7_EVENTS.md) · Use an entry-specific mixed-history cursor for recognized start and stop records with valid measurements. Calendar import still requires independent attribution.

[RC7 event correction](RC7_EVENTS.md) · This supersedes the earlier P2-03 and staged charging restrictions for the local candidate. Guided charging and conditional history-to-crank are implemented. Setup writes, app runtime state and hardware evidence remain separate.

[RC7 local sync.4](RC74.md) · Isolate late finals outside the history and crank payloads. Three tap-driven preview stages, zero charging sends. First-sync maximum exercised only with a simulated client.

[RC7 sync and charging](RC73.md) · Positive preflight continues to bounded ordinary history. Independent charging finals can reach the local archive. No verified command for downloading past charges.

[RC7 offline comparison](RC7_SYNC_COMPARE.md) · RC7 rolling sync omits the second transfer and has no chart or trip inputs. No device conclusion follows.

[RC7 automatic synchronization](RC72.md) · Single-session periodic history and conditional D15503 with rolling storage. Android chart, trip and second history transfers differ. Unanchored dates remain excluded.

[Separate TG2 test views](RC71_TG2.md) · The separate Cranking test and Charging test choices open local test_history for the selected bike. The waveform requires saved samples. Device acquisition and active charging remain unchanged.

[RC7](RC7.md) · Pin 8bbafc9d0829be2e6637605bfb7dc9762fc9f477. [Installation prompt](RC7_INSTALL_PROMPT.md) requires owner execution. Four CI jobs passed. Read opt-in and alert delivery are independent. Retain clean scheduled history, per-entry locks and disabled active charging. Physical checks 0/10. No live change. General audit resumes at P10-PAINT.

[Address and history display](ADDRESS_RENDER.md) · RC6 boundary tests 3/3 passed offline. Same-address replacement is possible. Session necessity remains open. [Scoped RC7 decision](RC7_GATE.md) passed for opt-in and display only. Next general queue P10-PAINT.

[Event follow-up](EVENT_FOLLOWUP.md) · RC6 gates automatic crank on alerts and opens a separate session. Manual reads bypass both history and alerts. Active charging stays disabled. Physical FF cause open.

[RC6](RC6.md) · Added archived cranking axes, charging gauges, status labels and temporary comparison without rewriting old records. Physical timestamp and acquisition parity remain open.

[P10 named methods](NAMED_METHODS.md) · Preserve per-entry identity, GATT success time and independent archives. Android list merges and formatted month strings cannot stand in for these. Adapt gauge and history presentation separately. Retain the existing event display gap.

P10-ALIGN · 1c4080:5a–9b takes complete triples of hex digits between markers, divides by 100 and removes the first zero. 412bcc removes another on presentation. RC5 advanced_toolkit/history.py preserves raw slots and the stored candidate separately. The presentation helper matches the two removals. TG2 crankPlot uses raw slots with zero gaps. For [0,1000,0,1100], Android places 10 V and 11 V at 0.01 and 0.02 s. TG2 uses indices 1 and 3 without joining across zero. Preserve raw evidence and distinguish the two coordinate systems. HA also rejects 4095 and nonzero trailing fragments. No hardware timing inference.

P10-AXES · Partial. Android uses fixed seconds and voltage axes. RC5 crankPlot spreads raw indices across the width and scales to valid extrema. Confirm decoder alignment before adapting the Android display. Preserve gaps. Do not infer acquisition or timing from UI animation.

[P9](PHASE_3.md) · Linked banner lifecycle timers need no HA adaptation. All 20 vendor dispositions remain unresolved. See DEVELOPMENT_GAPS.md for the separate test-result display work.

P9-FIELD-WRITERS · [Store evidence](REFLECTION_BOUNDARY.md) distinguishes framework callbacks from endpoint selection. Keep the 20 partial workflows open pending concrete bindings.

[BusUtils dispatch](REFLECTION_BOUNDARY.md) has no verified tracker event tag or response consumer. Preserve the generic dispatch evidence without adding a new HA trigger.

[Firmware reflection](REFLECTION_BOUNDARY.md) separates SDK version strings from serial-specific firmware retrieval. No change to local firmware handling.

[P9-UI](PHASE_4.md) maps label lookup, accessibility and layout selection to native HA presentation. No operation or library excluded on naming alone.

[Replay teardown](UPLOAD_IDENTITY.md) supports independent HA queues and retention across network errors. Keep phone storage, remote acknowledgements and physical capture independent.

[RC5](RC5.md) retains the local polling model. Link-loss wakeup, bounded cleanup and safe failure stages are HA lifecycle safeguards. No additional Android workflow credit or change in command sequence.

[Android response handling](SUBSCRIBER_PATHS.md) supports per-entry error correlation in HA. Keep diagnostic cleanup separate from event storage. No remote retrieval dependency established for api-22/23/17/18.

**Phase 8 offline candidate** [RC4 offline release candidate](PHASE_8.md) resolves EVENT-04 and EVENT-05 in code. GitHub Actions run 51483315872 passed 4/4 jobs at 283b26c. Component 41/41 on both HA versions, Node 7/7, live 12/12, repository 27/27. No live install. Physical acceptance 0/10. Charging acquisition and related controls remain restricted. Semantic and relevance counts remain 155/176.

**Phase 7 hardware boundary review** [Ten checks](HARDWARE_VALIDATION.md) defined across two independent entries, 0/10 physically verified. EVENT-04/05 can be corrected offline. No installation, tracker operation or hardware claim.

## Phase 6 · Frozen RC3 comparison

[Phase 6 RC3 comparison](PHASE_6.md) maps 110/110 adaptation rows to 13/13 local areas. EVENT-04 reproduced through restored state. EVENT-05 adds a missing eligibility guard. No semantic or implementation credit for the comparison. Follow relevance.rc3_comparison for the primary comparison and the existing local groups for shared dependencies. The historical 11/13 implementation count does not certify cranking acceptance. Current RC3 supports reviewed mixed sample recovery and retains marker evidence. Older ordinary-only findings describe prior revisions.

## Phase 5 · Current relevance decisions

[Phase 5 relevance](PHASE_5.md) covers 155/176 rows, up from 80. The 110 adaptations, 44 deferrals and one evidence-only decision leave 20 vendor contracts unresolved and FINAL pending. Semantic verification remains 155/176. No permanent exclusions. Use AUDIT_TASKS.json relevance.value for each HA adaptation. These decisions supersede earlier scheduling labels.

| Workflow | Keep in HA | Boundary |
|---|---|---|
| START, INIT, BLE, TX | Entry-owned discovery, request status, watchdog and recovery | Session readiness differs from cached telemetry and scan visibility |
| HIST and database-4/5/9/10 | Anchored samples, daily flags and marker context | Defer GPS and expenses while retaining timing dependencies |
| activities-18–20, fragments-9–14, database-0/1 | Crank and charge archives, result provenance and per-device eligibility | EVENT-04 remains open. Timers and acknowledgements cannot establish test success |
| activities-2–4/23, fragments-7, database-3/8 | Stable entries, compatible options, alarms and observed firmware | Preserve legacy values. Defer remote submissions, phone tracking and programming |

## [Phase 4 upload identity](UPLOAD_IDENTITY.md)

Preserve RC3 payload conflicts and local per-entry archives. Android upload success may replace a later payload. An owner lookup failure must not erase HA results.

## Source boundaries

[Phase 4 accounting](PHASE_4.md) reconciles linked methods, resource exceptions, reflection, native boundaries and delayed event acknowledgements. 155/176 verified, 20 partial, FINAL pending. EVENT-04 and hardware checks remain open.

Keep tracker-specific record identity and acquisition separate from phone-side replacement. Image transport timeouts, parking duration and native task callbacks supply no new BLE settings. Preserve unresolved runtime and vendor edges.

## Phase 4 · [Test page identity](EVENT_PAGES.md)

Android clamps a missing selection to the first eligible page and uses positional saved state. Preserve HA entry identity and reject stale responses. No Android race reproduced or RC3 change made.

## Phase 4 · [Same-address re-add](REENROLLMENT.md)

| Android path | HA reconciliation |
|---|---|
| Explicit removal versus 401 cleanup | Keep HA entry-scoped removal and independently attributed version evidence. No automatic reuse of results by MAC alone. |
| Missing profile prevents Android event persistence | Preserve attributable captures separately from profile-dependent interpretation. No evidence of this failure in HA. EVENT-04 remains open. |

## Phase 4 · [Application error recovery](RECOVERY_PATHS.md)

Android can clear test records for every address and refresh UI and scan state on an application error. Do not implement this destructive account policy in HA. Keep per-entry manager archives across failures, separate an empty archive from a failed read and remove data only on explicit scoped removal. EVENT-04 remains open. No RC3 behavior changed.

## Phase 4 · [History picker](HISTORY_PICKER.md)

| Android action | RC3 | Disposition |
|---|---|---|
| Select start, end or span | history_calendar, one day per entry | Partial. Keep HA timezone and UTC pagination. Avoid fixed day length and inverted resets. |
| Browse month flags | history_view.py groups candidate samples | Adapt per tracker. Preserve separate flags and missing evidence. |
| Chart preflight | Explicit acquisition separate from browsing | Keep separation. No demonstrated picker-driven BLE range or required vendor query. EXPORT-01 remains open. |

## Phase 4 · [Action evidence](ACTION_PATHS.md)

| Android action | RC3 correspondence | Decision and limits |
|---|---|---|
| Open Cranking or Charging | test_history reads HA records | Partial. Each client has its own archive. Distinguish empty archive from failed acquisition. Tracker retention remains unknown. |
| Charging Recheck | Import final response only | Guided sequence missing. Keep active operations disabled. |
| Profile edit, cancellation and save | app_options.py and advanced_toolkit/manager.py | Adapt through explicit local confirmation. Preserve saved settings on cancel or failed commit. |
| Register saved device and request connection | Per-entry setup and BLE lifecycle | Adapt by entry identity. Android sequence slots and delayed connection do not prove readiness. |
| Initialize identity and handle application 401 | Local HA configuration and storage | Preserve HA archives independently. No demonstrated requirement for Android preference seeding or destructive cleanup. |

## Android enrollment · [Phase 4 evidence](ENROLLMENT.md)

| Path | RC3 comparison and disposition |
|---|---|
| P4-ENROLL | Adapt identity selection and duplicate prevention via config_flow.py:280–375. Camera text input and checkMac are separate and neither is an HA authenticity check. |
| P4-BLE-LIST | Keep setup discovery separate from sensor freshness. Android can publish cached rows with no measured voltage. Verify stale and duplicate discovery behavior independently. |
| P4-BAR | Bundled scanner consumes camera images for setup. No demonstrated HA dependency on Android ML Kit or Barhopper. Defer camera-specific controls. |

Phase 3 follow-up keeps remote retrieval unresolved. Phone render callbacks are local. [Phase 4 native bindings](NATIVE_BINDINGS.md) establish no additional HA dependency. The Phase 5 review supersedes the prior pending enrollment assessment.

## Phase 2 · [Event evidence](EVENT_DEPENDENCIES.md)

| Trace | HA equivalent and decision |
|---|---|
| P2-01 | Local display adapted via test_history. Receipt time differs from Android event time. |
| P2-02 | Keep per-entry conflict retention. Do not mirror remote upload or delete on missing owner. No permanent exclusion of remote retrieval. |
| P2-03 | Partial. Manual and conditional scheduled cranking, recorded final charge import only. No confirmed tracker charging archive. |
| P2-04 | Incorrect status reporting in advanced_toolkit/manager.py. EVENT-04 stays open until development and regression testing. |

## Phase 1 · Bluetooth dependency review at 1503bb5

[Android control flow and limits](BLUETOOTH_DEPENDENCIES.md). Paths below are relative to custom_components/bm7.

| Trace | HA behavior | Decision and remaining evidence |
|---|---|---|
| P1-01 | bm7_connect.py uses bounded connections for polling | Adapt. Separate link, sightings and last valid sample. Verify reconnect on both trackers. |
| P1-02 | bm7_connect.py handles live notifications. advanced_toolkit/capture.py expects the requested response prefix. | Retain stricter correlation. A write callback or unrelated notification cannot establish success. Check interleaving against captures. |
| P1-03 | advanced_toolkit/manager.py:433,1593–1640,1736 opens a separate session. Scheduled follow-up requires a running schedule, abnormal alerts, crank opt-in, guided stage 1, clean end or no-data history and an available lock after at most a short wait. Manual capture is separate. | Partial. Android can stay connected and conditionally skip. No proof the device needs that session or preceding writes. Preserve safeguards. |
| P1-04 | advanced_toolkit/manager.py crank_outcome, capture.py and result_archive.py distinguish requests and local records. | Partial. Compare stored records with phone queries in Phase 2. Never present a missing row as a verified empty device. |

[Current component findings](#approved-comprehensive-local-release) supersede the earlier baseline tables. See CHECKPOINT.md and local_status.py for the active gate.

Paths are relative to custom_components/bm7. Staged paths refer to the private beta14-gap-work tree with experimental/beta14_regressions patches 01–07. Status applies to the named scope.

## Progressive relevance review

All earlier exclusions and deferrals are provisional until traced. Ownership and scheduling do not determine value. Use the ledger relevance fields with each referenced trace, inputs, dependencies, output, decision and native equivalent. A missing field is an open review. A mixed workflow keeps pending branches even after local functionality is delivered.

## Baseline at ae832c8 plus private calendar patch

**Not ready.** No unresolved vendor operation is called as a prerequisite on the inspected HA paths. This is a code dependency finding. Whether both physical devices will respond without prior Android provisioning or in a restricted device state is unknown. Do not infer permission or device capability from a successful poll or a version frame.

| Local path | Evidence | Release decision |
|---|---|---|
| Discovery and setup | manifest.json Bluetooth matchers, config_flow.py:278–305,345–393 use local HA discovery and address uniqueness. __init__.py:60–78 loads entry data and statistics, creates the coordinator and forwards platforms. | No account, remote device list or cloud enrollment step. Verify discovery, duplicate handling and reload on both trackers. |
| Polling | coordinator.py:89–115 and bm7_connect.py:193–244 use scanner connections, FFF4 notifications, a D15507 request and local corrections. | A version notification cannot finish a live poll. LIVE-01 blocks release. Subscription-time and previous-scanner data can count as fresh despite a reset-only response. Invalid frames alone, recovery and two-entry isolation passed offline. |
| History | Production history_stream.py and advanced_protocol.py are helpers. No tracker archive import is wired into production setup or polling. In stage, advanced.py:48–55 loads an entry-specific HA Store. manager.py:1038,1222–1252 handles opt-in scheduling and local reconciliation. | Local retrieval needs no vendor sync timestamp or upload ACK in this code. Do not advertise production tracker history until framing, anchors, conflict handling, per-entry persistence and integration are validated. |
| Settings and upgrade | config_flow.py:484–555 starts from saved entry data and applies local updates. Staged manager.py:671 saves a local profile. configuration.py:234–257 separately checks fresh advertising and a version read for an explicit tracker operation. | Preserve existing settings and entry identity on upgrade. Do not equate an HA save with device configuration. Keep automatic commands and firmware transfer out of scope. Staged VERSION-01 blocks promotion of version-dependent functionality. |

### Outstanding vendor rows by local impact

These dispositions do not close any Android workflow. The evidence comes from VENDOR_WORKFLOWS.md, PROTOCOL_SPECIFICATION.md and the paths above.

- **Exclude remote functions.** api-12 firmware offer lookup, api-19/20 history and sync uploads, api-24/25 test uploads, api-29 remote trip submission, api-34/36 log checks and file transfer. Continue local data handling independently. Exclude only the remote portion of these flows. A successful upload is not a measurement or tracker acknowledgement.
- **Mixed behavior.** api-5/6 add and edit have local persistence even on error. Exclude the network requests and preserve local entry changes without importing Android account state.
- **Unresolved relevance.** api-1–4, 7, 9–10, 13, 16–18, 21–23, 26–28, 30–31 and 33 have no demonstrated dependency on the inspected paths. Their names and declarations alone cannot establish all side effects. Trace these progressively in the full queue, prioritizing actual dependencies.

### D15501 and U06

The production version field is transient raw hex. The optional staged version display reads the last candidate, while tracker configuration demands a fresh capture. The decoder rejects joined responses but manager.py can still overwrite the good candidate after decode failure. See VERSION-01. Exclude Android firmware offers and flashing from this local release. U06 supplies no HA setting to migrate. No cached value or upgrade offer proves the installed version.

## Full APK reconciliation

Workflow | Production | Staged evidence and required action
---|---|---
Android process, UI, permissions and analytics | Not applicable | Use __init__.py entry setup, coordinator and platform unload. Do not collect app identifiers, upload diagnostics or require Android consent preferences.
Beacon wake and scan | Partial | manifest.json matches exact name. No equivalent region entry. Use HA Bluetooth callbacks and check passive recovery in range. Avoid copying Android service timers.
GATT live transaction | Partial | const.py FFF3/FFF4 and bm7_connect.py write mode selection, wait for RealTime and finally cleanup exist. Verify cancellation and no stale success across scanner retries. Preserve asynchronous correlation instead of sleeping on shared flags.
Single-block crypto | Implemented for valid 16-byte blocks | bm7_connect.py AES key and zero IV match. For joined notifications root rejects length other than 16. Staged advanced_toolkit/protocol.py decrypts independent full blocks. Route by workflow, reject truncated frames.
Live motion | LIVE-02 reproduced for (2,7) and (0,65535) | BM7RealTimeData assigns A/B directly. Staged telemetry preserves raw words and derives max/min. Expose both without changing historical entity identity. Keep guard against malformed sign and SOC.
Live reset | Verified offline for two marker forms | APK clears mapped point lists on prefix. HA explicitly ignores the zero-padded variant and rejects the other via the sign guard. Preserve per-entry isolation. Hardware timing remains open.
Profile and SOC defaults | Missing in root | Staged apk_parity.py matches supported numerical profile grid and curve constants. Verify persistence, validation, ACK handling and migrations before considering applied state.
Ordinary history | Missing in root | Staged sync.py and history_view.py include 3.00 V. Smaller ordinary rows consume no timestamp slot. Raw indices remain intact. Device anchoring is unverified.
Test archives | Partial in stage | Confirm charge ripple units and crank duration, context at test time, first-zero handling, deletion and deduplication against positive captures.
Firmware upgrade | Hardware dependent | FEE1 is separate from FFF3. Determine applicability and model constraints. No firmware writes during validation.
Vendor calls | No required call identified on inspected HA paths | Local exclusions and outstanding full-audit questions are separated above.

Full register remains in AUDIT_TASKS.json. Unreviewed rows retain historical leads only.

### Notifications and passive data

Staged advanced_toolkit/notifications.py abnormal now includes both 6 and 18 V relative to Lyh0.k. Its timestamp ordering, opt-in and scheduled-read guards are HA adaptations. Keep notifications opt-in. alarms.py accepts zero SOC, independently latches thresholds and coalesces crossings unlike Android priority and shared suppression. Test zero, both threshold equalities, 300000 vs 300001 ms, suppression reset and separate devices. Verify historical profile context separately from current advertising. Production lacks this passive alarm dispatch.

### Identity and storage

Manual checkMac is not applicable to local discovery. config_flow.py 296–320 and 353–388 reject duplicate unique IDs. Preserve this without vendor calls or a claim of vendor approval. Android also proceeds on the error callback described in WORKFLOWS.md.

Test storage is partial in the private candidate. advanced_toolkit/result_archive.py 55–85 keys crank by raw device timestamp when available plus payload digest, otherwise reception time plus digest, including charge. Unlike STORAGE.md rows 0–1 this can retain corrected payloads for one time. Decide how to expose a single current result while preserving capture evidence. Check per-entry isolation outside the key. Historical display in advanced_toolkit/history_view.py uses rows and pagination. Reconcile sparse slots and missing-value semantics separately from the Android chart widget. No direct transfer of Android serialized objects or GPS records.

### Profile editing and vendor session loss

Staged advanced_toolkit/app_catalog.py validate_profile and validate_curve match the offered numeric combinations and tested input boundaries. app_profile.py clears the inherited curve on standard selection. A preview leaves saved data unchanged. A saved preview cannot demonstrate that a tracker applied it.

The account cleanup in WORKFLOWS.md is inapplicable to HA local discovery. Preserve user settings and history across service errors, including code 401. No Android account replication.

CURVE-01 passed all three standard transitions with patch 05. Keep prior settings intact during migration.

ShareActivity is partial (EXPORT-01). Per-entry JSON/CSV and an exclusive upper midnight in a chosen timezone are reasonable HA adaptations. The chooser is Android-specific. The staged report omits both battery test families and does not lock a pagination snapshot. Preserve explicit opt-in for sensitive trip fields.

Staged app_records.py device_settings uses trimmed Python string length 16 and allows an empty name. Keep the HA registry name fallback rather than exposing a hardware identifier. Eight-character nonnegative numeric validation is stricter than Android input filtering. Explicit blank values become unknown and omitted updates preserve prior values. Keep costs unknown when inputs are missing. Test supplementary Unicode, empty versus omitted, zero, currency changes and stale numeric data after switching fuel units.

Firmware controls for one or four slots are hardware dependent. The Android back handler and fixed slot layout are inapplicable. Keep any reported version distinct from an offered version and from the UI success cache. No automatic download, transfer or maintenance command in HA.

### Local equivalents and exclusions

See VENDOR_WORKFLOWS.md. Account feedback, photo uploads, clipboard export, device and nearby scan lists, vendor log transfer, remote session cleanup and upload acknowledgement are Android or vendor services. They are inapplicable to local HA operation. No automatic outbound diagnostic transfer. An HA diagnostic export must exclude addresses, photos, location and free text. Local configuration saves must succeed independently of these APIs. Keep removals local to the intended entry.

DAY-01 and PARK-01 passed offline. history_view.py aggregates batteryVolStatus separately from low warnings and leaves missing data unknown. parking.py and manager.py dispatch new timers at expiry, preserving earlier advance timers. HA event delivery remains unverified.

### Device presentation

WORKFLOWS.md linked controls table maps the additional Android screens. Validate slot ordering separately from entry count. HA can preserve entry identity and explicit location provenance without replicating the Android map, orientation or file chooser. Check staged test eligibility before exposing controls. Preserve unknown prices across unit changes.

### Device and test controls

- Android grid and view styling are inapplicable. Production config_flow.py:353–354 uses discovery address and aborts duplicates. Keep identity distinct from profile, name, order and visibility. Multi-series filtering remains partial in the staged history view.
- Explicit removal is missing a custom hook in production. Staged bm7/__init__.py:110 removes advanced and poll_stats stores by entry ID. Retain HA recorder ownership and preserve other entries. Verify shared location retention and migration separately.
- Charging control is partial. Staged advanced.py and advanced_toolkit/capture.py require opt-in. manager.py:213–222,297–302 checks order, resets before sending and allows 180 seconds after a clean response candidate for steps 1 and 2. Step 3 additionally requires decoded dict. Preserve explicit supervision and response checks. A dict alone cannot prove a positive result. Never schedule a write from a timer or a connection event.

- Multi-device chart is partial. Staged history_view.py:57 pages by calendar and series. Verify alignment across devices, inclusion masks and missing points against 1b81a8. Do not infer health from the display.
- Staged advanced_toolkit/presentation.py and apk_parity.py match the tested 12/24 V gauge calculations. Deliberate deviation for 6 V is to withhold assessment pending appropriate evidence. result_archive.py agrees on status labels. Crank display differs for repeated zeros. See G14-03.

- Android GPS subscriptions, compass, map selection and camera padding are inapplicable to HA. G14-12 keeps local opt-in pins distinct from phone and tracker coordinates. No map SDK or vendor analytics needed.
- Staged notifications.py has matching hour choices and opt-in defaults instead of Android auto-enable. Preserve opt-in. Staged alarms.py is partial. It preserves legacy pairs, requires 20 points on new edits, includes SOC zero and coalesces thresholds with per-threshold recovery. Android uses first eligible branch and address suppression. Make migration non-destructive and keep acquisition and delivery separate.

- G14-10 partial. Staged history_view.py computes whole-day extrema before paging, using local dates, finite values and row eligibility. Keep true local-day boundaries, preserving absolute times across DST. Add aligned multi-day inspection and gap-aware plotting. Do not copy inverted reset bounds, BLE refresh or missing-sample sentinels into HA measurements. Native Celsius is appropriate for HA.
- G14-07/15 partial. Staged journey_view.py groups by local start, sorts by start then ID and validates revision before offset paging. Preserve this to avoid cursor losses. Its counts follow the filter, unlike Android all-type tab counts. Keep separate currencies and unknown fees. journey_archive.py uses start/end keys and refuses conflicting ordinary points, with no automatic remote reconciliation. Preserve incomplete evidence separately.

### Database reconciliation

- Tables 0–1 are partial in staged result_archive.py. Keep distinct receipts and conflict evidence. Do not emulate silent MAC/second replacement. Preserve raw source and the G14-03 chart distinction.
- Tables 2–3 are partial. HA entries and coordinator retain identity and polling statistics independently of candidates. Keep restored samples unavailable until refreshed. Failed unload must restore active schedules. No deletion on account errors.
- Table 4 vendor acknowledgement is inapplicable. Tables 5 and 9 are partial in history_view.py. Pending local acquisition, upload success and a selected calendar icon have three separate meanings. Preserve empty days and address filters.
- Tables 6 and 10 are partial in journey_archive.py. Staged rebuild requires two-minute continuity and resets at discontinuities. It deliberately does not synthesize an earlier start or merge nearby journeys using Android SQL. Expose conflicting candidate matches before any merge.
- Table 7 phone tracking is inapplicable by default. Use explicit G14-12 attribution. Table 8 staged protocol.py version_response preserves raw bytes and candidate version. Keep offer metadata outside observed state and invalidate per entry.

- api-0 is Android vendor policy, excluded from local HA. config_flow.py keeps discovery and identity checks local. Do not translate account results, connectivity failures or elapsed time into authorization, device commands or data deletion.
- api-1 remains partial. The shared Retrofit proxy and observer paths establish no emailLogin-specific fallback or need for HA credentials. Keep local setup independent of the vendor account.

## Approved comprehensive local release

COVERAGE.json local_release.groups links the 13 functional groups to existing APK rows. Reconciled means a documented local behavior decision supported by source evidence. Implemented requires production linkage and passing targeted acceptance. These are equally counted work groups, not an estimate of effort. Regression, independent review, packaging and physical validation are additional release gates. Later batch entries supersede earlier snapshots.

Order of execution is freshness and motion, firmware persistence, lifecycle and recovery, profiles and migration, history acquisition and anchors, daily interpretation, cranking, charging, alarms, staged integration, HA controls and diagnostics. Preserve entries and entity IDs. No clock, authorization, profile, maintenance or firmware operations. No live device operations in development.

Targeted dependency review adds the local event paths. Lo7.run 19a258 +046f–0533 reaches Lbg.c 1c4080 and Lbg.b 1c3e68 with local event parsing and DAO storage before remote charge submission. The staged manager, capture, result_archive, notifications and alarms paths use local state. No vendor response is an input to the HA decoders or alarm policy. Add/edit local fallback is documented at 416ae0, 192e50 and 192c68. No journey pricing, parking timer, Android display setting or flasher is required for these operations. Keep these and unrelated cloud workflows in the full queue. The D15501 byte 5 branch, D15502 provisioning and D15508 device state remain potential device restrictions. Do not bypass or assume them. Check on each tracker separately. Guided charging analysis is required, active testing is unauthorized.

### Approved scope and baseline

Use the approved local exception in AGENTS.md. D15507, reset and D15501 decisions use the verified protocol rows. Keep the separate Android gate open.

### LIVE-01 and LIVE-02

bm7_connect.py uses a synchronous per-attempt callback, opened immediately before request and closed before unsubscribe. First valid reply wins. coordinator.py retains raw A/B and orders the existing keys by max/min (1c5754). Same-window unsolicited frames have no wire transaction ID.

### VERSION-01 and progressive relevance

08-version.patch applies to the patched beta14 stage after 01–07. Preserve latest raw failure while promoting only successfully decoded firmware. D15507 and reset decisions documented in the ledger. D15501 version display has local value, byte 5 and remote dependencies remain open. See MASTER_AUDIT.md for the parallel semantic queue.

### Production storage, discovery and lifecycle

Promoted staged local manager, storage and protocol dependencies including patches 01–05 and 08. Omitted active charging transport, configuration submission, journey actions and parking dispatch. Keep legacy storage fields. Use registry names without changing entry IDs. Explicitly bind coordinator entry and read manifest relative to integration. Firmware uses one guarded response and cannot advance live state. No schedule enabled by default.

### Profile and migration acceptance

Promoted local HA options for 6/12/24 V, seven chemistry profiles and custom curves. Preserved monitoring identifiers and unrelated entry options. Rejected nonfinite calibration and preserved corrected zero. D03–D09 decisions are local profile metadata and test context. Existing live SOC algorithms are unchanged. Alarm options staged for delivery checks.

### Ordinary history retention and daily interpretation

Entry-scoped pending capture inbox preserves independent raw frames, progress and manual attribution. Eight pending captures stop new reads. Failed saves restore the inbox. Timers never authorize automatic timestamp assignment. G14-06/13 local views verified. Protocol-6/7/11 retain stream and clock gaps.

### Native actions and test archives

Admin actions scope each operation to one loaded entry. Read version, ordinary history or stored crank. Explicitly review captures and browse calendars, event snapshots and imported final charging results. Active charging blocked. Version and event sensors use retained evidence. Stages 1 and 2 deferred based on traced logging and timer behavior. Independent charge acquisition remains unproven.

### Notification and diagnostic integration

Fresh polls alone drive device SOC and periodic status. Preserve per-entry latches across short connections and emit abnormal alerts only for new positive crank archives. Optional persistent notifications complement local events. Diagnostics allowlist excludes scanner, identifiers, raw payloads, user text and keys. Historical motion keeps wire order, unlike live readings.

### Device identity, authorization dependencies and crank routing

Verified add/edit body transformation, local fallbacks and case-insensitive event selection. Device provisioning remains hardware dependent. D15501 never initiates side effects in HA. Two new regressions corrected. DISC-01 address casing could offer a saved tracker again. CRANK-01 interleaved live/history frames could invalidate the crank curve. Keep raw frames for review.

### History attribution, native controls and Actions recovery

D15505 transfer progress, D15506 receive handling and G14-14 are reconciled at static scope. Hardware timing remains unverified. HIST-02 and HIST-03 corrected in the component. The HA platform probe validates both trackers’ IDs and availability, all seven registered actions and their selectors. The guided charge workflow remains partial.

### Event controls, display units and upload recovery

G14-03 Android workflow traced. Native duration and ripple sensors retain identifiers. Explicit historical context enables a read-only comparison when no snapshot exists. EVENT-01 fixed. api-24 and api-25 have separate local saves and retry semantics. HA keeps event types independent. api-4 and api-7 lack proven remote subscribers. All 13 groups have local reconciliation decisions. Charging and controls remain partial for acquisition.

### Firmware evidence migration and device slot reconciliation

VERSION-02 fixed. Rebuild the firmware diagnostic from encrypted notification evidence in current and legacy layouts. Keep unreadable versions for review. Traced api-8 and api-11. Display removal leaves the device intact. api-9 and api-10 require subscriber evidence.

### Firmware offers and local release verification

api-12, api-14 and api-15 traced through actual payload sources and observers. Keep firmware and profile state local. api-13 remains unresolved. LOCAL_RELEASE.md covers rehearsal, rollback, seven admin actions and evidence limits. No active charging acquisition, hardware verification or release approval inferred.

### Synchronization boundaries and out-of-order crank results

api-19 and api-20 traced. api-16–18 and api-21–23 still require actual request bindings. EVENT-02 corrected after confirming CrankDao and ChargeDao order by different time sources. Sensor conflicts stay unknown and retain both events. No physical operations.

### Journey and diagnostic paths, isolated upgrade rehearsal

api-29, api-34 and api-36 deferred after tracing five trip submissions, four log checks and multipart log uploads. Local measurements need no output from these paths. Preserve private HA diagnostics. api-26–28, api-30–31 and api-33 still lack selected request and subscriber evidence. See VENDOR_WORKFLOWS.md.

### Post-upgrade command dispatch

protocol-12 verified for Android sender semantics. Seven call sites include a distinct cancellation branch for selector 18. Selector 24 does not send on cancellation. HA leaves maintenance disabled and does not infer firmware success.

### Device identity and trip field persistence

D10–12 and T01–06 verified. Android sequence affects connection eligibility. HA retains stable entry identity without the four-slot filter. Preserve historical measurements independently of Android expenses, notes and trip classification. G06 selection and refresh verified, startup reader still missing.

### Export isolation, calendar and timer semantics

U01–05 reconciled. The first checked address ends export iteration. Android workbooks can include locations and remarks. Adapt explicit date, entry and series selection through local calendar and event actions. Defer workbook sharing and parking sessions. No change to HA options or entities.

### Firmware client verification boundary

U06 static client workflow reconciled. File format checks, byte counts and terminal status do not establish installed firmware. Version observation and restoration remain independent. Maintenance remains disabled.

### Phase 1 configuration closure

U07, U08 and G06 reconciled. Use host Bluetooth discovery and entry lifecycle. Preserve existing curve review, tracker identity and version evidence. Defer phone hints, map UI and firmware promotions. Initial Google MapView is independent of the observed map=2 write. No HA settings or code changed.

### Phase 2A — activity evidence and journey integrity

G14-04/08/07/15 assessed. See [PHASE_2.md](PHASE_2.md). Android can store a paired event without GPS. Automatic HA history skips mixed captures. Prioritize measurement recovery and safe attribution. Defer trip calendars and expense tools. No production edits.

### Phase 2B — data export and chart assessment

G14-09 and G14-10 assessed. [Phase 2](PHASE_2.md) distinguishes Android workbook, staged text response and production actions. Keep real observation times separate from the Android chart midpoint.

### Phase 2C — location, visibility and support

G14-12, G14-16 and G14-17 assessed. [Phase 2](PHASE_2.md) covers all nine comparisons from this phase. Keep phone fixes distinct from tracker events, appearance independent of BLE membership and the HA download separate from the component payload. All 18 G14 rows have static assessments. Charging, controls, mixed-history behavior, candidate review and hardware gates remain open.

### Phase 3A — vendor request and response contracts

The [contract and response trace](PHASE_3.md) groups 20 unresolved methods into six evidence groups. The indexed payload readers lead to diagnostic transfers, firmware offers and journey upload acknowledgements. No unresolved method has a proven subscriber. Preserve the existing HA features and all provisional relevance decisions.

### Phase 3B — receiver provenance and response handling

All six [vendor evidence groups](PHASE_3.md) have targeted static checks. No new method binding was found. All 20 rows remain partial and final relevance stays open. The observed journey page inputs use local totals. Preserve local history, settings, tracker firmware evidence and per-entry identity independently of Android network state.

### HIST-MIX — explicit recovery of ordinary readings

The inbox now offers sample-only review for complete mixed transfers. An independent ordinary anchor is mandatory. Stop extensions consume no slot. Held evidence survives reload and must be explicitly discarded. Both saved legacy history vectors now tolerate a single valid trailing live frame. No automatic import, ride inference or new Bluetooth command. See LOCAL_RELEASE.md.

### Legacy capture and offset review

Restored the staged manager summary. Nonzero offsets expose diagnostic framing only and never enter the ordinary inbox. Scheduled reads distinguish held legacy anchors and acquisition failures from newly pending samples. No automatic import.

### Legacy compatibility — explicit point review and interrupted configuration

Seven of twelve distinct legacy scenarios restored. See DEVELOPMENT_GAPS.md for the five remaining conflicts. Legacy point review stays offline and isolated from the HA calendar. An interrupted configuration record can no longer retain a contradictory verified flag. No device command added.

### G14-03 — isolated charging archive upgrade

Two saved final responses at the same receipt time remain separate across reload. A later profile and a temporary review context do not become a test-time snapshot. Removing one entry preserves the other archive and profile. Active acquisition and physical validation remain open. See DEVELOPMENT_GAPS.md for legacy compatibility dispositions.

### EVENT-03 — receipt conflicts and archive filters

HA adaptation for charging history. The newest tied receipt previously produced 13.2 V by arbitrary record ID. Both results now remain visible with conflicting_event_candidate and latest sensors return unknown until a newer unique receipt. This does not establish device event order. Dated cranking events still use device time.

### Offline package verification

At 1d12c31 the tracked component packaged at the bm7.zip root passed CRC, 69-file inventory, import origin and manifest/version checks. The isolated interpreter imported the extracted component with disposable configuration. This tests the tracked layout, not the published workflow artifact, HACS installation or a full HA boot.

### Two-entry HA loader rehearsal

Packaged HA loader rehearsal at acf4a6e used two synthetic saved v1 entries, real HA registries, sensor forwarding and startup in temporary storage. The test pre-marked bluetooth_adapters and device_tracker as loaded and substituted unavailable polls. No HACS install, real dependency startup or physical evidence.

### Phase 5 — offline verification and candidate hold

Offline verification complete for the 1.0.3 component at 295dba0. Candidate held. G14-03 charging acquisition and controls remain partial. APK handlers 19a258 and 1c3e68 support final-result interpretation. Neither a timer nor a configuration acknowledgement establishes physical success. Saved choices remain local. See HARDWARE_VALIDATION.md for missing evidence on each tracker.

### Phase 5 reopened — Beta 13 upgrade hold

Hold installation of 492d0f2. The preflight reported Beta 13 with TG2 and no replacement or restart. Repository comparison confirms two upgrade blockers. TG2-01 — all 40 Beta 13 services.yaml names match the archived TG2 contracts.json keys. None overlap the seven target actions. The ACTIONS table in experimental/beta13_tg2_detail_extension/www/bm7-console/detail-core.mjs uses 18 distinct legacy services across 19 operations. PREF-01 — experimental/beta13_consolidated/custom_components/bm7/config_flow.py:493 exposes app_preferences backed by app_options.py:118. The target menu omits that step. Both versions use the same per-entry advanced store. The target retains app_device_settings but that alone does not establish menu or archive compatibility.

### PREF-01 — restore native local preferences

The pre-install report confirms 11 Beta 13 preference fields on both entries. Restored the menu, validated entry-local settings and confirmation before changing the cost basis. GPS is a preference only. TG2 services are separate. The installed build was unchanged.

### ENTITY-01 — registry continuity in the archived Beta 13 fixture

Use the existing registry and owner config entry to reattach 19 retired diagnostic IDs without creating them on clean installations. Event projections use replayed archives and retain conflict handling. An archived two-entry rehearsal is evidence for the reference build only. Live registry identities remain unverified.

## TG2-01 — Beta 13 compatibility decision

The handover reports a completed backup job and an unchanged installation. A restore has not been proven. Do not replace the live component. The archived core and detail action tables matched the redacted dependency map, including defaults. Run `node audit/tg2_contracts.mjs <private-snapshot.json>` to repeat the comparison locally. Omit the argument for the archived contract checks alone. The 20 core and 19 detail operations reference 22 distinct services. This establishes declared calls only. The component still has seven different actions.

### Proposed compatibility path for separate approval

Keep the installed TG2 clients and the seven current HA actions. Implement an explicit, authenticated, per-entry adapter for the 22 dependencies below. All names in these tables omit the experimental_ prefix. No blanket forwarding or fallback to old commands.

| TG2 dependencies | Required adaptation and acceptance |
|---|---|
| capture_summary, read_capture | Preserve the distinction between latest outcome and retained candidate. Do not open a Bluetooth connection. Test empty, invalid and stale captures and prevent cross-entry disclosure. |
| history_schedule, battery_notifications, soc_alarms | Accept status only. Verify schedule state, alert preferences and notification destinations stay unchanged. Never route status to the new schedule mutation. |
| history_coverage, history_archive, plan_history, journey_summary | Validate times, pagination and gaps against explicitly attributed records. A plan cannot start acquisition. No new timestamp attribution. |
| app_profile_status, app_preferences_status, app_configuration_catalog, configuration_status, offset_review | Use saved evidence with freshness and source labels. Never report installed configuration or chemistry from a candidate. |
| assessment_preview, named_app_profile, app_preferences | Enforce preview only. Compare response fields, settings and state before and after. Verify no persistence or communication. |
| app_history_card, app_export | Produce local card descriptions and bounded results with explicit dates, timezone and paging. No dashboard changes or external transfer. |
| parking_timer, journey_metadata, edit_soc_point | Detail allows previews only. Core can request explicit local commits. A scope decision is needed for deferred parking and journey edits. Validate explicit commit, per-entry isolation, cost basis and save rollback. Never treat a failed save as success. |

### Other 18 contracts

These are outside the reported client dependency set. Preserve the inventory for separate evaluation of other consumers. No automatic reactivation.

| Beta 13 names | Current treatment |
|---|---|
| capture, capture_history_range, observe_history_offset, inspect_scanner_profile, read_profile | No direct aliases. Current read_tracker is limited to history, stored cranking and version. |
| analyze_history, app_offset_preview, app_range_plan, reconcile_history, reconcile_offset, rebuild_journeys | Preserve explicit attribution, pending ID and mixed-capture review. No implicit import. |
| app_profile_settings, dashboard_card, preview_configuration, profile_status | Native settings and diagnostic projections are partial alternatives. Verify additional callers separately. |
| apply_saved_profile, guided_charging, write_configuration | Prohibited physical operations remain disabled. |

### Candidate checks

Require mandatory HA responses, validated field selectors, authenticated administrators and loaded entries for every service. Exercise both clients with mocked WebSocket traffic, including response shape, transaction lock, timeout without retry and rejection of override fields. Compare local state and transport calls for every preview. Rehearse from the reference registry again after the adapter. Verify the installed HA version and dependencies separately from the 2025.1.4 harness. Resolve the version downgrade from the installed Beta 13 build and verify update ownership before approving a package. No version bump is authorized here.

### Beta 13 handover — TG2-01 remains open

Reference upgrade retained the 40 existing registrations on both simulated entries and added three each. Native preferences restored. Archived TG2 core and detail match the handover. All 40 names mapped in APK_HA_MATRIX.md. The 22 client dependencies still lack compatible services. Keep live installation held.

### TG2-01 — battery workspace and detail replacement

TG2-01 superseded by owner-approved battery-only replacement. Use www/bm7-console and audit/TG2.md. The legacy 22-service adapter proposal is withdrawn. Seven supported HA actions replace the experimental client dependencies. No change to unrelated TG2 surfaces or physical operations. The local candidate remains held.

### TEST-01 and REL-01 — current Core and candidate metadata

Reproduced missing subentries_data on HA 2026.12.2 / Python 3.14.10. Test-only keyword selection supports both Core constructors. Added a dual CI matrix. Set both version sources to 1.0.5-rc.1 in development. No tag or release.

### Revised Phase 6 preflight — paired 1.0.5-rc.1 candidate

REL-01, DELIVERY-01, UI-01/02/03, CACHE-01 and TEST-01 corrected in development. Both payload trees at 8ebc27b were tested together. See LOCAL_RELEASE.md and TG2.md for matched delivery, battery-only URLs and limits. No HACS ownership assumed.

### TG2 unified motorcycle details

Frontend a90b1f9 replaces duplicate motorcycle sections with one summary, recorder charts and grouped controls per bike. Only the workspace retains URL-only scope. Main Batteries and RC1 backend unchanged. See TG2_DEPLOY.md.

### Monitoring HTTP form repair

OpenCode reported successful c7c70ef frontend cutover and authenticated mobile and tablet screenshots for both bikes. RC1 backend unchanged on site. MONITOR-01 reproduced on both HA versions in setup and options for MAIN and CUSTOM_VOLTAGE. b6aeca9 uses standard finite float bounds so HA can serialize these forms without changing stored values. No frontend or version change. Pin by commit.

### RC2 backend package

RC2 carries MONITOR-01. Only configuration form validation and version fields changed from the deployed RC1 baseline. The frontend build remains e163f5e4157c60ef. Owner approved the backend upgrade through the live session.

### RC3 · scoped TG2 handoff

RC2 was visible in owner screenshots. The reported stuck request and empty archive do not demonstrate a device fault. RC3 limits browser waits and isolates section controls. It graphs existing crank samples by index. The paired component reports per-entry link state, passive sightings and last crank attempt, bounds reads, backs off after poll failures, handles a brief opt-in crank conflict and saves a simple local profile. No automatic opt-in or new protocol claims.

[Android event routing and RC6 gaps](EVENT_ROUTES.md) supersedes older event comparisons for this release. Keep active charging disabled.

## [Local event review](EVENT_REVIEW.md)

Keep strict curve framing, timestamp provenance, per-entry isolation and operation serialization. Alert toggles do not determine acquisition in the traced Android branch. No live capability signoff.
