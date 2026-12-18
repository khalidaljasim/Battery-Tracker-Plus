# Battery Tracker Plus task list

Full APK audit open. 88 of 176 tasks verified, 57 partial, 31 pending. These are ledger counts. Semantic coverage remains unquantified. AUDIT_TASKS.json is the authoritative queue.

## Resume here

**Local release is not ready. Next local task is LIVE-01** in DEVELOPMENT_GAPS.md. Scope the notification callback to the active scanner attempt and request window. Run `python -B audit/live_probe.py` against the regression cases before and after a fix. LIVE-02 follows for motion ordering. Keep VERSION-01 separate. The full APK queue is independent.

**Current batch.** protocol-8 and protocol-9 static traces verified. The existing connector tests passed. The new probe passed valid readings, 22 malformed cases, both reset variants, recovery and two-tracker isolation. It retains four failing assertions across three methods for stale callbacks and motion labels. See ACCEPTANCE_TESTS.md. No integration changes or physical tests.

No inspected local HA path requires a vendor endpoint. Remote services are excluded where supported by evidence. Device behavior without prior provisioning is unverified. Tracker history is staged only. Before release, verify local settings upgrades, isolation and recovery on each device. Keep optional version-dependent features out until VERSION-01 passes. Firmware offers and flashing are outside local scope.

**Previous batch.** protocol-0 (D15501) static request, response, sequencing and rejection verified. U06 is excluded locally and partial for the full APK. Seven focused tests passed. New audit/version_probe.py reproduces the loss of a prior 2.1 candidate after a joined notification, including after reload. See ACCEPTANCE_TESTS.md. No changes to integration behavior.

## Separate full APK queue

`python audit/next_task.py` still selects **api-4 — listDevice** for the full audit. Leave this and other uncertain vendor workflows open unless required by local evidence or a later full audit request. No live calls or APK rescan.

**api-2 and api-3 remain partial.** Each targeted lookup in the saved evidence returned unrelated or insufficient matches. See VENDOR_WORKFLOWS.md for the exact offsets. Resume api-2 with a mail-code event handler and response subscriber, api-3 with a provider result handler and sign-in consumer. No new link to api-1. Three blocked rows remain in the 34 outstanding vendor tasks and still count against FINAL.

**api-1 — emailLogin remains partial.** The saved presenter and observer traces and one targeted alternative through Retrofit dispatch did not identify a caller. See VENDOR_WORKFLOWS.md. Resume only with evidence binding the selected Method and receiver to an application caller and result/error subscriber. Clear its `blocked_on_evidence` field when that link becomes available. It still counts against FINAL. No other endpoint was identified by this trace.

Use the verified private files at /workspace/recovery/files, targeted code-item traces in /workspace/recovery and patched candidate at /workspace/recovery/stage. If the candidate alone is missing, apply experimental/beta14_regressions/01 through 07 in order to a fresh private copy of beta14-gap-work. Never reapply to an already patched tree.

## Completed since 9b21b2c

- [x] api-0 request encoding and callback branches in VENDOR_WORKFLOWS.md (18aa0e2).
- [x] LIFE-01 unload rollback including transient schedules, cancellation and next scheduled tick (de36b43 and follow-up probe).
- [x] Ordinary history selection and timestamp spacing (afeb7db), separate daily flags (7b9ea3c).
- [x] Crank chart and alert endpoints (4db3b0b), alarm edits and profile changes (d48900f).
- [x] Parking expiry with legacy timer preservation (34b5860), legacy journey summaries (e8d4161).
- [x] Fresh replay matched stage. Staged validation 84 passed and all 20 offline probe scripts passed. See ACCEPTANCE_TESTS.md for the original cross-version failures and their resolution.
- [x] After ae085ca, resolved both compatibility fixture conflicts. Recovery checks target 0x21 and scheduled cranking uses explicit opt-out. Legacy review data and omitted preferences survive reload in the offline probe. Targeted 2/2, cross-version 83/83, original 83/83 and staged validation 84/84 passed. No runtime changes or patch replay.

## Outstanding ledger work

- [ ] 34 vendor API rows including api-1. Check callers, encoding, fallback, local applicability and exclusion evidence.
- [ ] 10 protocol rows beginning at protocol-1 (D15502). Verify direction, framing, payload, sequence and rejection against source and fixtures.
- [ ] 25 configuration rows beginning at existing_configuration_catalog-0 (D01). Confirm defaults, ranges, persistence and migration.
- [ ] 18 G14 work packages. Reconcile each requirement with APK_HA_MATRIX.md, production and staged patches.
- [ ] FINAL. Reconcile remaining methods, indirect and native targets, resources, exclusions, gaps, acceptance tests and hardware limitations against original evidence. Keep the gate closed until supported.

Keep local release decisions independent of the full APK count. Track physical checks separately in HARDWARE_VALIDATION.md. No deployment, physical writes or HA restart in this run.
