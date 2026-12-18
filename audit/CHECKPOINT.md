# Battery Tracker Plus checkpoint

## Device identity, authorization dependencies and crank routing

**Next local task** — Final component integration checks, audit status consistency, history recovery and native UI verification. Keep unresolved offset and stop-command evidence explicit.

Verified add/edit body transformation, local fallbacks and case-insensitive event selection. Device provisioning remains hardware dependent. D15501 never initiates side effects in HA. Two new regressions corrected. DISC-01 address casing could offer a saved tracker again. CRANK-01 interleaved live/history frames could invalidate the crank curve. Keep raw frames for review.

HA component 20/20 after reproducing duplicate discovery and absent crank report, including three version flag values without follow-up traffic. At the preceding validation gate root 17/17, stage08 84/84 and original and stage08 compatibility 83/83 each. The compatibility runner needs the original overlay directory along with tests. No hardware used.

Run `python -B audit/local_status.py` for counts and `python -B audit/next_task.py` for the separate Android queue. Local reconciliation and component acceptance count the fixed groups in COVERAGE.json independently. Hardware, live HA and RC validation remain open. No physical writes or deployment. Use PYTHONPATH=/tmp/agdeps if needed.

## Separate full APK queue

`python audit/next_task.py` still selects **api-4 — listDevice** for the full audit. Trace unresolved paths progressively in parallel with local work. No final exclusion without evidence. No live calls or APK rescan.

**api-2 and api-3 remain partial.** Each targeted lookup in the saved evidence returned unrelated or insufficient matches. See VENDOR_WORKFLOWS.md for the exact offsets. Resume api-2 with a mail-code event handler and response subscriber, api-3 with a provider result handler and sign-in consumer. No new link to api-1. Three blocked rows remain in the outstanding vendor tasks and still count against FINAL.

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

## Queue maintenance

Use local_status.py for current counts and next_task.py for dependency checks. The 01–07 private stage is intact. ../stage08 is a separate copy with 08-version.patch. The HA probe uses PYTHONPATH=. ../ha-test/bin/python audit/ha_component_probe.py. No live access.
