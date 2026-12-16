# Beta 14 — consolidated functional gap audit and implementation handoff

Source: original Battery Tracker Plus 1.4.4 split APK, version code 29. GitHub baseline `4fe7b61e384dbb0b7b5f0b08d967609141c0e75c`. Bluetooth reliability excluded. No production changes or hardware operations.

## Closure criterion and verification

This closes the *inventory-based functional gap register*, not the semantic analysis of every method or the implementation backlog. Source SHA256 verified again: classes.dex `06940009468eb2c9c3c984311a2ad1a2e20b2c6a705062349ae7055e7ed01c38`, classes2.dex `82bbdf589e5d2a2e0c384b43d813521b85ca210319391da3892484dc44d238d6`, resources.arsc `e47c3490b6be29fa9e6d9ea29acd9f09c528dc48e072063bcb5b9bfbd915627c`. Compared original Beta13 manager.py and TG2 detail.mjs with pinned Git blob hashes `bc15f584701d95ed15894ea9d45735c38739880f` and `6aba61315e9791fcdbe415ce0a3d1354cd515a95`.

The original systematic index has 12,468 classes and 72,835 methods, including 68,602 code methods. This pass scans all defined code items for direct `const/31i` references to every layout/string ID (not only the earlier 227 resource candidates). Instruction-width scan completed without a mismatch. 454 distinct IDs have 619 direct sites. Absence of a direct site does not mean a resource is unused: XML, generated code, dynamic lookup, resource aliases and indirect references are not covered by this scan. The crosswalk assigns all 738 entries (537 strings, 201 layouts) a resource-level disposition: 425 workflow-linked by names/known meanings (326 strings, 99 layouts), 258 platform/SDK-named, 55 generic UI; zero unassigned. The 425 mappings are coarse workflow associations, not proofs of code ownership, reachability or all semantics. The 2,731 previously unattributed obfuscated classes and native-library behavior still preclude a verified whole-APK semantic percentage.

## Additional source-level closure

- History progress: MainActivity.onMsgEvent code item `0x411538` at `00e7` references `is_synchronize` (0x7f12014f), followed by getString at `00ee` and display call at `00f2`. SingleSelectChart.onMsgEvent `0x425034` at `001c` references `is_deal_history` (0x7f12014e), displays it then calls getHistory at `0027`. Together with the previously mapped Lo7.run progress-denominator/END handling, these establish separate acquisition progress and history-processing presentation. Beta13 manager stores results and schedule attempt status; TG2 detail.mjs displays schedule/status and latest capture, not a per-capture live progress UI. Refine G14-14/G14-10: expose observed acquisition/processing phases, bytes received and bounded progress candidate when denominator is known, actual completion only on validated transfer result, indeterminate state otherwise. Never use header progress to authorize import or prove count. No extra BLE requests, no changed capture ceilings.
- First-edit warning: AddNo3Activity.r code item `0x419140` at `0019` inflates `first_edit_parameter_layout` (0x7f0d0071), with dialog cancellation disabled in the traced path. The actual resource ID is authoritative in ui_disposition.json; the workflow belongs to D03–D09. HA already requires review/confirmation; preserve this deliberate local-save distinction, no automatic physical write. Exact acknowledgement persistence remains outside this narrow trace.
- Guided charging: Lql1/Lrl1/Lsl1 onClick code items `0x293664`, `0x293968`, `0x293c38` invoke Observable.interval at `002f`, then load long constant 7 at `0033` and call take at `0035`. This confirms seven emissions, not independent device test duration. G14-03 should use actual stage result and cancellation; a countdown is guidance, not proof of test completion.
- Localization: in the original consolidated source, English options.step contains ten keys, each other locale three. Seven new keys (`monitoring`, `app_profile`, `app_profile_choice`, `app_curve`, `app_profile_review`, `app_preferences`, `app_alerts`) are missing in all 28 other translation files. G05 remains an implementation task; preserve existing translations and add reviewed labels rather than invent APK locale coverage. TG2 currently uses English labels.
- Workbook: four sheet names and month scope are established in APK_SYSTEMATIC_AUDIT.md; retain local XLSX adaptation and arbitrary explicit date ranges. Map fit-all behavior and strict historical warning rules are established in prior audits. No duplicate work package.

## Implementation closure register (all pending for Beta14 unless explicitly stated)

| ID | Deliverable / acceptance focus | Dependencies |
|---|---|---|
| G14-01 | Persistent positive crank/charge archives; no-data/failure must not replace positive evidence; bounded paging and dedupe | storage schema and migration |
| G14-02 | Immutable local test-time context; device time candidate distinct from HA receipt | 01 |
| G14-03 | Status labels, first-zero curve treatment, raw preservation, exact gauge operation order, guided three-stage workflow | 01/02; positive hardware validation separate |
| G14-04 | Journey stop-motion raw fields and candidate labels | 08 |
| G14-05 | Explicit entry removal cleanup; unload/reload non-destructive | storage lifecycle |
| G14-06 | Timezone-aware history month/day availability; no fabricated activity | 14 |
| G14-07 | Journey calendar and day list | 08 |
| G14-08 | Stable evidence-aware journey identity, overlap/conflict review and annotation preservation | 14; real anchored events |
| G14-09 | Four-category downloadable workbook, CSV/JSON, monthly/range/device selection; snapshot coherence | 01/07/14 |
| G14-10 | Separate tracker-history charts, saved period/series, measured extrema and point inspection; preserve recorder graphs | 06/14 |
| G14-11 | Opt-in HA notification destinations/status, preserve existing event contract and threshold policies | 18 |
| G14-12 | Explicit per-device attributed location/parking pin and local map; no automatic GPS or cloud | authorized location source or manual pin |
| G14-13 | Historical daily warning flags, exact recovered chemistry predicates and temperature >100, context/provenance, excluded history samples distinct | 06/14 |
| G14-14 | Bounded pending evidence inbox, purpose isolation, progress/processing, eligibility >3.0 V as separate APK presentation classification, reconciliation and explicit retention | migration; independently anchored import only |
| G14-15 | Classification filters, complete dataset aggregates, currencies separate, missing values explicit | 07/08 |
| G14-16 | Hide/show/reorder without deletion or data loss | 05 separate lifecycle |
| G14-17 | Redacted local support download and documentation, no cloud submission | authorization and redaction tests |
| G14-18 | Correct inverted daily status mapping 0 normal/1 low/2 charging; reconcile live/offline motion labels while retaining wire-order fields | compatibility tests; no Bluetooth transport changes |

43 original configuration IDs remain individually mapped in workflow_register.json. The following crosswalk ensures none is lost when implementing the 18 overlapping work packages: D01 identity/native discovery; D02 local name save; D03–D09 named profiles/voltage/application/custom curve/reset and deliberate save; D10–D11 rates and explicit unit basis; D12 visibility/order (16); D13 lifecycle (05/16); N01–N07 alert configuration/delivery (11/18); N08 attributed location (12); G01–G04 unit/currency choices and immutable trip context; G05 localization; G06–G07 native map/fit-all (12); G08 multi-device views (16); T01–T06 annotations/expenses/aggregate (08/15); U01–U02 exports (09); U03–U04 chart preferences and history navigation (06/10); U05 parking presets 30/45/60/120/180/240/360/480 and custom 10–1439 min, preserve existing 1440-minute timers, deliberate start/cancel (11/12); U06 status only pending verified firmware; U07 native permission model; U08 deliberate review/consent instead of Android internal flags. Add local save controls to TG2 where supported; installing/testing must not change actual settings automatically. Preserve native options and current styling.

## Explicit unresolved evidence (not silently treated as completed)

- Hardware: complete nonzero-offset transfer and independently corroborated order/time/cadence, real positive cranking and charging, actual journey start/stop/discontinuities, physical profile and full curve readback. Keep automatic unverified import and all unapproved physical writes disabled. APK clock side effect is omitted deliberately.
- Vendor: genuine compatible firmware, authenticity/recovery and server runtime semantics; full alternative provider enumeration and manufacturer MPG gallon convention not established. Use documented HA adaptations (explicit gallon basis, local XLSX, native map, no vendor cloud/account/telemetry submission).
- Unattributed obfuscated/native code and dynamic runtime paths remain beyond proven functional inventory scope. No claim of full semantic or hardware parity.

## Handoff / definition of done

Implement the 18 work packages plus outstanding 43-item controls in dependency order; prioritize G14-18 source defects and local saves, migration/archives/evidence retention, history and journey views, reporting and utilities. Each package must have implementation, isolated tests, compatibility checks and a GUI disposition; hardware-dependent positive paths must be gated and identified separately. Preserve all existing Beta13 integration files until a vetted Beta14 candidate is staged. No unnecessary HA restart, Bluetooth investigation, actual configuration changes, or synthetic live records. Full regression and hardware validation have not been run by this audit. Do not keep adding micro-audit items without a concrete source discrepancy or implementation need.
