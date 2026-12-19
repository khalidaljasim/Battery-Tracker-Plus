# Battery Tracker Plus checkpoint

## Phase 3B — receiver provenance and response handling

**Next local task** — Local history reliability — isolate mixed event and ordinary sample eligibility in sync.ordinary_history_span and manager._retain_history using the Phase 2 fixtures. Keep unsafe timestamps pending. Resume vendor work only with new selection evidence.

All six [vendor evidence groups](PHASE_3.md) have targeted static checks. No new method binding was found. All 20 rows remain partial and final relevance stays open. The observed journey page inputs use local totals. Preserve local history, settings, tracker firmware evidence and per-entry identity independently of Android network state.

vendor_dispatch_probe.py passed against both verified DEX files. It checked 55 type/field references, 34 receiver sources matched to 35 call sites, two activity reflection sites, adapter and error paths, ten data casts and two null page inputs. vendor_contract_probe.py passed all 20 contracts. Ledger and scoped Ruff checks passed. These are static results only.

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
