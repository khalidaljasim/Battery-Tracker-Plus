# Battery Tracker Plus checkpoint

## Phase 2A — activity evidence and journey integrity

**Next local task** — Phase 2B — G14-09 and G14-10. Verify export completeness and historical chart controls.

G14-04/08/07/15 assessed. See [PHASE_2.md](PHASE_2.md). Android can store a paired event without GPS. Automatic HA history skips mixed captures. Prioritize measurement recovery and safe attribution. Defer trip calendars and expense tools. No production edits.

activity_gap_probe.py passed targeted DEX checks and four synthetic word pairs on root. trip_marker_probe.py against root passed 5 SQLite and 16 flag-5 cases. Stage08 trip_page_probe.py, journey_summary_probe.py and 13 journey-view tests passed. staged_gap_probe.py reproduced a detached annotation after reanchoring and an export duplicate. These are open staged limitations, not release passes.

Run `python -B audit/local_status.py` for counts and `python -B audit/next_task.py` for the separate Android queue. Local reconciliation and component acceptance count the fixed groups in COVERAGE.json independently. Hardware, live HA and RC validation remain open. No physical writes or deployment. Use PYTHONPATH=/tmp/agdeps if needed.

## Separate full APK queue

Dependency selector result — **G14-09**. See [Phase 2](PHASE_2.md) for the static findings, unresolved acceptance criteria and hardware limits.

**api-2 and api-3 remain partial.** Each targeted lookup in the saved evidence returned unrelated or insufficient matches. See VENDOR_WORKFLOWS.md for the exact offsets. Resume api-2 with a mail-code event handler and response subscriber, api-3 with a provider result handler and sign-in consumer. No new link to api-1. api-4 and api-7 also need concrete caller evidence. api-9 and api-10 have similar evidence blockers. api-13 needs a serialNo-bound caller. api-16–18 and api-21–23 lack a request binding. api-26–28, api-30–31 and api-33 lack bound subscribers. These 20 vendor rows still count against FINAL.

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
