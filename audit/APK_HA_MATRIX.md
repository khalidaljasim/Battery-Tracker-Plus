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
