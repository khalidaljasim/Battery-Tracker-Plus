# Reconciliation at ae832c8 plus private calendar patch

Paths are relative to custom_components/bm7. Staged paths refer to the private beta14-gap-work tree only. Status applies to the named scope.

Workflow | Production | Staged evidence and required action
---|---|---
Android process, UI, permissions and analytics | Not applicable | Use __init__.py entry setup, coordinator and platform unload. Do not collect app identifiers, upload diagnostics or require Android consent preferences.
Beacon wake and scan | Partial | manifest.json matches exact name. No equivalent region entry. Use HA Bluetooth callbacks and check passive recovery in range. Avoid copying Android service timers.
GATT live transaction | Partial | const.py FFF3/FFF4 and bm7_connect.py write mode selection, wait for RealTime and finally cleanup exist. Verify cancellation and no stale success across scanner retries. Preserve asynchronous correlation instead of sleeping on shared flags.
Single-block crypto | Implemented for valid 16-byte blocks | bm7_connect.py AES key and zero IV match. For joined notifications root rejects length other than 16. Staged advanced_toolkit/protocol.py decrypts independent full blocks. Route by workflow, reject truncated frames.
Live motion | Incorrect labels when A smaller than B | BM7RealTimeData assigns A/B directly. Staged telemetry preserves raw words and derives max/min. Expose both without changing historical entity identity. Keep guard against malformed sign and SOC.
Live reset | Partial | Root ignores exact zero-padded sentinel. APK resets lists on prefix. Test nonzero suffixes and isolate device state intentionally.
Profile and SOC defaults | Missing in root | Staged apk_parity.py matches supported numerical profile grid and curve constants. Verify persistence, validation, ACK handling and migrations before considering applied state.
Ordinary history | Missing in root, incorrect in stage | advanced_toolkit/reconcile.py inserts subthreshold rows, sync.py assigns their slots, history_view.py excludes equality. Separate raw evidence from accepted records before timestamp assignment and aggregation. Correct validation/test_history_view.py as part of gated work.
Test archives | Partial in stage | Confirm charge ripple units and crank duration, context at test time, first-zero handling, deletion and deduplication against positive captures.
Firmware upgrade | Hardware dependent | FEE1 is separate from FFF3. Determine applicability and model constraints. No firmware writes during validation.
Vendor calls | Unresolved applicability | Trace dependencies of vendor validation and local storage before assigning exclusions. Do not imply online vendor approval from local discovery.

Full register remains in AUDIT_TASKS.json. Unreviewed rows retain historical leads only.

### Notifications and passive data

Staged advanced_toolkit/notifications.py abnormal incorrectly excludes both 6 and 18 V relative to Lyh0.k. Its timestamp ordering, opt-in and scheduled-read guards are HA adaptations. Keep notifications opt-in. alarms.py rejects zero SOC, independently latches thresholds and coalesces crossings unlike Android priority and shared suppression. Test zero, both threshold equalities, 300000 vs 300001 ms, suppression reset and separate devices. Verify historical profile context separately from current advertising. Production lacks this passive alarm dispatch.

### Identity and storage

Manual checkMac is not applicable to local discovery. config_flow.py 296–320 and 353–388 reject duplicate unique IDs. Preserve this without vendor calls or a claim of vendor approval. Android also proceeds on the error callback described in WORKFLOWS.md.

Test storage is partial in the private candidate. advanced_toolkit/result_archive.py 55–85 keys crank by raw device timestamp when available plus payload digest, otherwise reception time plus digest, including charge. Unlike STORAGE.md rows 0–1 this can retain corrected payloads for one time. Decide how to expose a single current result while preserving capture evidence. Check per-entry isolation outside the key. Historical display in advanced_toolkit/history_view.py uses rows and pagination. Reconcile sparse slots and missing-value semantics separately from the Android chart widget. No direct transfer of Android serialized objects or GPS records.

### Profile editing and vendor session loss

Staged advanced_toolkit/app_catalog.py validate_profile and validate_curve match the offered numeric combinations and tested input boundaries. app_profile.py profile_settings retains stored_curve_v on the same voltage when no reset or explicit curve is supplied. AddNo3 Next clears the curve on regular or AGM selection. Compare the actual HA caller on custom → regular → custom before deciding whether to retain a separately labeled draft. A saved preview cannot demonstrate the tracker applied it. Firmware gating still requires reconciliation.

The account cleanup in WORKFLOWS.md is inapplicable to HA local discovery. Preserve user settings and history across service errors, including code 401. No Android account replication.

The staged curve retention difference above is reproduced in all three standard transitions (CURVE-01). This is incorrect for an active Android-style profile. Do not silently overwrite existing user data during migration.

ShareActivity is partial (EXPORT-01). Per-entry JSON/CSV and an exclusive upper midnight in a chosen timezone are reasonable HA adaptations. The chooser is Android-specific. The staged report omits both battery test families and does not lock a pagination snapshot. Preserve explicit opt-in for sensitive trip fields.

Staged app_records.py device_settings uses trimmed Python string length 16 and allows an empty name. Keep the HA registry name fallback rather than exposing a hardware identifier. Eight-character nonnegative numeric validation is stricter than Android input filtering. Explicit blank values become unknown and omitted updates preserve prior values. Keep costs unknown when inputs are missing. Test supplementary Unicode, empty versus omitted, zero, currency changes and stale numeric data after switching fuel units.

Firmware controls for one or four slots are hardware dependent. The Android back handler and fixed slot layout are inapplicable. Keep any reported version distinct from an offered version and from the UI success cache. No automatic download, transfer or maintenance command in HA.

### Local equivalents and exclusions

See VENDOR_WORKFLOWS.md. Account feedback, photo uploads, clipboard export, device and nearby scan lists, vendor log transfer, remote session cleanup and upload acknowledgement are Android or vendor services. They are inapplicable to local HA operation. No automatic outbound diagnostic transfer. An HA diagnostic export must exclude addresses, photos, location and free text. Local configuration saves must succeed independently of these APIs. Keep removals local to the intended entry.

Daily status is partial. Staged advanced_toolkit/history_view.py classify uses a low-voltage predicate and aggregate_flags treats missing data as unknown. Preserve both semantics for warnings. They cannot stand in for the Android daily export field (DAY-01). Staged advanced_toolkit/parking.py and manager.py _parking_loop implement duration, restoration and advance notice. Expiry delivery differs (PARK-01). HA per-entry state can intentionally avoid the Android vendor round trip and shared request-code-zero alarm. Keep timer delivery local and opt-in.

### Device presentation

WORKFLOWS.md linked controls table maps the additional Android screens. Validate slot ordering separately from entry count. HA can preserve entry identity and explicit location provenance without replicating the Android map, orientation or file chooser. Check staged test eligibility before exposing controls. Preserve unknown prices across unit changes.

### Device and test controls

- Android grid and view styling are inapplicable. Production config_flow.py:353–354 uses discovery address and aborts duplicates. Keep identity distinct from profile, name, order and visibility. Multi-series filtering remains partial in the staged history view.
- Explicit removal is missing a custom hook in production. Staged bm7/__init__.py:110 removes advanced and poll_stats stores by entry ID. Retain HA recorder ownership and preserve other entries. Verify shared location retention and migration separately.
- Charging control is partial. Staged advanced.py and advanced_toolkit/capture.py require opt-in. manager.py:213–222,297–302 checks order, resets before sending and allows 180 seconds after a clean response candidate for steps 1 and 2. Step 3 additionally requires decoded dict. Preserve explicit supervision and response checks. A dict alone cannot prove a positive result. Never schedule a write from a timer or a connection event.

- Multi-device chart is partial. Staged history_view.py:57 pages by calendar and series. Verify alignment across devices, inclusion masks and missing points against 1b81a8. Do not infer health from the display.
- Staged advanced_toolkit/presentation.py and apk_parity.py match the tested 12/24 V gauge calculations. Deliberate deviation for 6 V is to withhold assessment pending appropriate evidence. result_archive.py agrees on status labels. Crank display differs for repeated zeros. See G14-03.

- Android GPS subscriptions, compass, map selection and camera padding are inapplicable to HA. G14-12 keeps local opt-in pins distinct from phone and tracker coordinates. No map SDK or vendor analytics needed.
- Staged notifications.py has matching hour choices and opt-in defaults instead of Android auto-enable. Preserve opt-in. Staged alarms.py is partial. It accepts narrower pairs, skips SOC zero and coalesces thresholds with per-threshold recovery. Android uses first eligible branch and address suppression. Make migration non-destructive and keep acquisition and delivery separate.

- G14-10 partial. Staged history_view.py computes whole-day extrema before paging, using local dates, finite values and row eligibility. Keep true local-day boundaries, preserving absolute times across DST. Add aligned multi-day inspection and gap-aware plotting. Do not copy inverted reset bounds, BLE refresh or missing-sample sentinels into HA measurements. Native Celsius is appropriate for HA.
- G14-07/15 partial. Staged journey_view.py groups by local start, sorts by start then ID and validates revision before offset paging. Preserve this to avoid cursor losses. Its counts follow the filter, unlike Android all-type tab counts. Keep separate currencies and unknown fees. journey_archive.py uses start/end keys and refuses conflicting ordinary points, with no automatic remote reconciliation. Preserve incomplete evidence separately.

### Database reconciliation

- Tables 0–1 are partial in staged result_archive.py. Keep distinct receipts and conflict evidence. Do not emulate silent MAC/second replacement. Preserve raw source and the G14-03 chart distinction.
- Tables 2–3 are partial. HA entries and coordinator retain identity and polling statistics independently of candidates. Keep restored samples unavailable until refreshed. Failed unload must restore active schedules. No deletion on account errors.
- Table 4 vendor acknowledgement is inapplicable. Tables 5 and 9 are partial in history_view.py. Pending local acquisition, upload success and a selected calendar icon have three separate meanings. Preserve empty days and address filters.
- Tables 6 and 10 are partial in journey_archive.py. Staged rebuild requires two-minute continuity and resets at discontinuities. It deliberately does not synthesize an earlier start or merge nearby journeys using Android SQL. Expose conflicting candidate matches before any merge.
- Table 7 phone tracking is inapplicable by default. Use explicit G14-12 attribution. Table 8 staged protocol.py version_response preserves raw bytes and candidate version. Keep offer metadata outside observed state and invalidate per entry.

- api-0 is Android vendor policy, excluded from local HA. config_flow.py keeps discovery and identity checks local. Do not translate account results, connectivity failures or elapsed time into authorization, device commands or data deletion.
