# Battery Tracker Plus checkpoint

## HIST-MIX — explicit recovery of ordinary readings

**Next local task** — Review the 12 distinct legacy manager mismatches against current HA actions and the supported upgrade path. Start with persisted capture visibility and offset review. Preserve anchor requirements and device write restrictions. Charging and controls remain open.

The inbox now offers sample-only review for complete mixed transfers. An independent ordinary anchor is mandatory. Stop extensions consume no slot. Held evidence survives reload and must be explicitly discarded. Both saved legacy history vectors now tolerate a single valid trailing live frame. No automatic import, ride inference or new Bluetooth command. See LOCAL_RELEASE.md.

The original HA mixed review and trailing notification regressions failed before correction and now pass. Repository 23/23, simulated live 12/12, HA component 30/30, isolated HA storage 1/1. Activity, marker and chart probes passed. A separate temporary legacy overlay comparison used compat08 tests, overlay files and btr_dev with component toolkit modules copied over. Ran test_sync, test_history_bounds, test_reconcile, test_skipped_history and test_manager. Commit 396220d passed 62/87 and current passes 63/87. Both saved vectors now pass in one test. The same 24 failures remain across two manager classes for legacy APIs, automatic or offset attribution, guided test and configuration permissions and journey methods. No existing assertion changed. Earlier staged results describe different artifacts.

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
