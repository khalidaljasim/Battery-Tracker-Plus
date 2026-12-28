# Development Gaps

[RC6 visuals](RC6.md) implemented offline for stored tests. Live validation, missing positive captures, retention and guided acquisition remain open.

P10-ALIGN confirmed different zero positions in TG2 versus Android. The display decision remains open. Physical timing is separate.

P10-AXES resolves the Android chart display scales. HA sample equivalence remains open under P10-ALIGN. See ALGORITHM_REFERENCE.md.

## Event display and acquisition follow-up · open

RC5 battery.mjs crankPlot displays stored samples by index. Charging shows numerical no-load, loaded and ripple fields. The reported RC5 archives contained zero events. The phone screenshots show a timed cranking curve, range indicators and verdicts. They cannot establish how HA can retrieve the records.

Trace acquisition separately from rendering. Compare an independently matched stored event per bike before attributing missing history to erasure or connection timing. Verify sample timing, scale, invalid gaps, charging field meanings, thresholds and verdict logic before adding axes, bands or labels. Preserve the index axis and existing labels where evidence is insufficient. Test empty, partial, valid and stale records and cross-bike isolation. No active requests authorized.

RC3 findings below are historical. [RC4 offline release candidate](PHASE_8.md) resolves EVENT-04 and EVENT-05 in code. GitHub Actions run 51483315872 passed 4/4 jobs at 283b26c. Component 41/41 on both HA versions, Node 7/7, live 12/12, repository 27/27. No live install. Physical acceptance 0/10. Charging acquisition and related controls remain restricted. Semantic and relevance counts remain 155/176.

## EVENT-05 · resolved offline in RC4 · test profile eligibility

[Phase 6](PHASE_6.md#event-05--reproduced-eligibility-difference) reproduced manual and scheduled connections for saved 6 V and energy-storage profiles in mocks. Android filters those profiles before page selection. RC4 guards both paths in manager.py under lock and exposes eligibility through radio attributes, schedule status and battery.mjs. Keep existing archive access, unknown legacy context, monitoring and peer settings intact. Active charging remains disabled.

## EVENT-04 · resolved offline in RC4 · diagnostics

RC3 collapses FF, silence, partial records and disconnect into not_positive_candidate. Preserve the capture outcome and archive disposition separately in manager.py, including restored state in advanced.py and display in battery.mjs. No automatic retries. See [reproduction](EVENT_DEPENDENCIES.md). See [RC4 acceptance](PHASE_8.md).

## Current TG2 scope

TG2-01 superseded by owner-approved battery-only replacement. Use www/bm7-console and audit/TG2.md. The legacy 22-service adapter proposal is withdrawn. Seven supported HA actions replace the experimental client dependencies. No change to unrelated TG2 surfaces or physical operations. The local candidate remains held.

## Original Beta 13 preflight (historical)

Hold installation of 492d0f2. The preflight reported Beta 13 with TG2 and no replacement or restart. Repository comparison confirms two upgrade blockers. TG2-01 — all 40 Beta 13 services.yaml names match the archived TG2 contracts.json keys. None overlap the seven target actions. The ACTIONS table in experimental/beta13_tg2_detail_extension/www/bm7-console/detail-core.mjs uses 18 distinct legacy services across 19 operations. PREF-01 — experimental/beta13_consolidated/custom_components/bm7/config_flow.py:493 exposes app_preferences backed by app_options.py:118. The target menu omits that step. Both versions use the same per-entry advanced store. The target retains app_device_settings but that alone does not establish menu or archive compatibility.

Reproduce with the archived TG2 contracts, detail page and Beta 13 settings. Check installed client calls against the HA service registry, payloads, response keys, admin restrictions and error handling. Verify safe reads and previews, native preferences editing, unrelated fields, entity identities, archive and schedule persistence across two starts. Unsafe operations must remain blocked and visibly unavailable. Prior 34 component passes did not exercise these client contracts.

Inherited acceptance scope from experimental/beta14_audit/APK_FUNCTIONAL_GAP_CLOSURE.md. All require revalidation after overlays. Also track HIST separately.

ID | Requirement | Dependency or constraint
---|---|---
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
| G14-14 | Bounded pending evidence inbox, purpose isolation, progress/processing, eligibility >=3.0 V as separate APK presentation classification, reconciliation and explicit retention | migration; independently anchored import only |
| G14-15 | Classification filters, complete dataset aggregates, currencies separate, missing values explicit | 07/08 |
| G14-16 | Hide/show/reorder without deletion or data loss | 05 separate lifecycle |
| G14-17 | Redacted local support download and documentation, no cloud submission | authorization and redaction tests |
| G14-18 | Correct inverted daily status mapping 0 normal/1 low/2 charging; reconcile live/offline motion labels while retaining wire-order fields | compatibility tests; no Bluetooth transport changes |

## Primary-source corrections

- HIST supersedes strict greater-than claims. Preserve 300 centivolts, skip smaller ordinary rows without consuming their two-minute slots. Treat retention of raw evidence separately from canonical history. Test zero markers and negative-temperature flags separately.
- G14-18 needs raw plus ordered motion semantics in root. Do not infer physical acceleration from word order.
- BLE must correlate expected responses across unrelated notifications, failed writes, late frames and session changes. Preserve per-entry isolation and bounded cancellation.
- Profile defaults match source. Keep unverified hardware write semantics distinct from successful local encoding.
- Check charge and crank eligibility on both controls and backend. Reject stored energy and 6 V for those test workflows without disabling monitoring. Verify missing/unknown profile behavior.
- Numeric comparison intentionally avoids case-sensitive mismatch for A–E profiles. Require known device, validated payload and matching saved configuration.

### Corrections from callback and export traces

- CURVE-01. Staged app_options.py bypasses the curve form for regular profiles. manager.py 658–684 forwards the prior settings with reset default false. app_profile.py then carries the old curve into a standard profile on unchanged voltage. Reconcile by clearing the active curve on standard save and preserving any migration backup independently. Confirm no settings loss on cancelled preview. See curve_transition_probe.py.
- EXPORT-01. advanced.py 601–622 and advanced_toolkit/app_records.py report restrict export to history and journeys. Include crank and charge records and preserve timestamp provenance. Use synthetic fixtures for sensitive fields. Confirm device isolation, calendar boundaries and pagination. See WORKFLOWS.md.

- DAY-01. Separate batteryVolStatus from low_voltage_candidate. For attributable daily data reproduce the predicates in ALGORITHM_REFERENCE.md. Keep missing context unknown in HA and document the deviation from empty-data zero. Do not assign previous samples the current chemistry silently.
- PARK-01. Staged parking.py subtracts 600 seconds for reminder_epoch. manager.py _parking_loop marks expired before checking pending delivery. A ten-minute timer is due for a reminder immediately and lacks the Android expiry alarm. Preserve saved timers and explicitly distinguish any existing advance alert from expiry delivery. Do not silently change legacy timers.

G14-03 additional finding — history.py preserves raw samples and the one-removal storage candidate. presentation.py uses a separate all-nonzero curve. Add an explicit chart projection from the stored candidate removing at most one further zero. Keep the original data, existing export semantics and missing-sample uncertainty. Verify G14-10 alignment with staggered starts, checked but hidden series and gaps. Track G14-05 deletion separately from hiding and reordering.

G14-11 — separate 20-point editor constraint from persistence. Preserve existing narrower pairs on load, expose incompatibility when editing and test before changing. Include valid zero SOC while rejecting missing samples. Reconcile cooldown and shared address suppression with the staged per-threshold latches before altering the event contract. G14-05 must target the actual store namespace, avoiding the Android preference suffix discrepancy.

G14-10 and G14-15 — preserve local-day pagination validated by chart_probe.py and deterministic revision paging in trip_page_probe.py. Distinguish all-type counts from filtered subtotals. Add an explicit test for a trip ending at the next trip start before changing pagination. No automatic ten-point BLE request on a chart refresh.

LIFE-01 — staged __init__.py async_unload_entry and advanced_toolkit/manager.py close/reopen stop the history task even on failed unload. Preserve the active schedule including non-persisted settings across rollback. Restore only previously active tasks once and propagate the original exception or cancellation. Successful unload must leave no background tasks. See lifecycle_probe.py.

G14-07 — staged journey_archive.py requires continuity. APK uses persisted marker and ±120000 ms proximity queries. Document collisions and original provenance before combining candidates. Do not infer clock continuity across a barrier.

LIFE-01 resolved in stage by 01-lifecycle.patch. Rollback restores only a previously running timer after a full interval. Normal reopen still leaves persistence restoration to setup.

HIST ordinary selection resolved in stage. Preserve raw indices while counting only eligible samples for timestamps. The inherited strict boundary test was incorrect per DEX 1c4794. Event and gap records remain outside this import.

DAY-01 closed in stage. Independently aggregate the APK at-or-above flag and HA below-cutoff warning. Empty or unattributable samples retain unknown status.

Cranking display and abnormal voltage boundaries corrected in stage. Use a copy of the stored curve for plotting and retain the legacy fallback. Strict elapsed-time condition unchanged.

CURVE-01 and staged alarm boundary fixes verified. Standard selection no longer inherits custom values. Previously stored narrow pairs survive unrelated changes, new edits require 20 points. Zero SOC is eligible. This leaves the broader alarm delivery policy unchanged.

PARK-01 closed in stage. New timers dispatch at expiry. Persisted 600-second advance reminders keep their original due time. Restore after expiry is missed. A latch is saved before the best-effort local event.

Journey summary now tolerates partial legacy anchors while preserving duration totals and complete journey metadata.

**VERSION-01 (staged fix in 08-version.patch).** In advanced_toolkit/manager.py the last version candidate can be replaced after replay fails. Require a successfully decoded, clean version response before promotion, retaining latest raw evidence separately. See the failing joined-frame case in audit/version_probe.py. Gate staged version display and any configuration path relying on that evidence. Production polling does not depend on this cache.

**LIVE-01 — resolved offline, freshness.** In bm7_connect.py isolate callback state per scanner attempt. Accept a response only during the originating request, including immediate replies during the write. Invalidate callbacks on every exit. A pre-request or prior-attempt frame must never advance PollStats.last_success, change battery state or complete a later poll. Keep valid recovery and cleanup covered by audit/live_probe.py.

**LIVE-02 — resolved offline, motion labels.** Keep raw 16-bit A/B in wire order and publish max/min under the existing rapid acceleration/deceleration keys, preserving entity identity. Retain both equal and asymmetric cases. No physical unit has been established.

### Production history and control regression gate

- HIST-02 resolved offline. A same-time, same-raw duplicate consumed an explicitly attributed capture while leaving its old scheduled estimate unusable. Preserve old provenance and metadata when accepting the independently matched time. Keep preview and failed saves isolated.
- HIST-03 resolved offline. A D15506 response followed by a syntactically valid delimiter passed ordinary measurement checks. Quarantine ambiguous D155-prefixed bodies and nonzero offsets. Retain raw evidence.
- The local control surface is restricted to reviewed operations. Independent clock and range evidence, positive device samples and guided charge parity remain open. No approved active charge procedure or tracker writes.

### Event detail and charge review

EVENT-01 resolved offline. Selecting an archive ID bypassed the requested event type. Require both selectors to agree and retain per-entry lookup. The display units are now backed by the Android field-to-view trace. A historic profile supplied for a comparison does not replace archived context. Active charge acquisition and independent device validation remain outside this verification.

VERSION-02 corrected on restore. A stale cached report could disagree with retained bytes, and an older store containing only the latest valid response lost its diagnostic. Replay clean evidence for all three layouts, retain failed candidate evidence separately, and expose a review indicator without the payload.

EVENT-02 resolved offline. A late 9.01 V result could mask a newer 9.12 V cranking event. Sensor selection now follows plausible device time, exposes the basis and reports ambiguous ties. Evidence and receipt-order pages remain intact.

## Phase 2 — static reconciliation versus implementation

[Phase 2 evidence and per-row acceptance gates](PHASE_2.md). G14 verification records that the comparison was completed. The following implementation decisions and uncertainties remain separate from that status.

* G14-04/08 — Mixed event captures are ineligible for the root ordinary calendar. Validate the impact on disconnected battery history before release. Keep provenance, barriers and both motion words separate from inferred activity. The private stage also detaches notes on a corrected interval. Do not promote that rebuild without conflict review.
* G14-07/15 — Defer dedicated calendar and cost features. Preserve metadata. Do not import category, distance or expense assumptions into battery metrics.
* G14-09 — Stage offset export can repeat rows as data changes. Require a stable snapshot or invalidate paging before enabling battery exports. Keep notes and location out of default downloads.
* G14-10 — Production exposes local-day data through an action. Saved multi-day chart controls and a dedicated interactive view are absent. Preserve accurate anchored instants and ordinary recorder graphs. No new dashboard authorized.
* G14-12 — No attributed pin source in the integration. Preserve old preferences without starting phone tracking. Keep the map deferred.
* G14-16 — Preserve independent tracking when changing presentation. Android slot membership affects connections. Validate HA hide/show and ordering separately from disable and removal.
* G14-17 — Component diagnostics passed a synthetic privacy check. Verify actual HA access policy, attachment metadata, filename and contents before sharing. See [support boundaries](PHASE_2.md).

## Phase 3 — local safeguards

[Vendor comparison](PHASE_3.md). The Android object equality checks omit dimensions needed for local archive identity. Keep device and measured time in HA. An account error must never erase HA records. Empty remote firmware text supplies no installed reading. Neither server sync metadata nor a page summary is a verified source for tracker timestamps or event totals. No new component change is justified by the twenty unbound contracts alone.

HIST-MIX resolved offline for explicitly anchored ordinary measurements around unambiguous start/stop markers. Original evidence stays in the inbox until discard. No automatic ride, charging event or gap reconstruction. Hardware counting and clock attribution remain outstanding. Review legacy manager differences separately before release.

## Legacy manager comparison against ff2a758

The temporary comparison runs each manager scenario in ManagerTests and the inherited Fixture. Legacy tests and fixture inputs remain unchanged. Compare against the production component separately from the previous stage08 build.

| Legacy scenarios | Production disposition |
|---|---|
| capture_persistence, offset_capture_requires_explicit_anchor, legacy_scheduled_anchor_requires_review | Passed twice each. Summary omits packet contents. Nonzero offset metadata cannot enter ordinary history. Old schedule estimates require independent review. |
| history_analysis_with_explicit_anchor, journey_summary_requires_anchor, journey_archive_survives_capture_and_reload, journey_across_two_captures | Passed twice each. Restored offline compatibility for explicitly attributed points and duration-only summaries. No new HA service or background collection. |
| automatic_candidate_import_is_bounded_and_deduplicated | Two failures retained. Scheduling does not establish sample time. Require independent attribution. |
| persistent_candidate_archive | Two failures retained. The old API implicitly selected the last transfer. The inbox requires a pending ID and consumes it on ordinary import. Explicit persistence and duplicate handling are covered by test_history_inbox_and_calendar. |
| configuration_attempt_persisted_and_interrupted_recovery | Two failures retained. The component explicitly forbids configure_tracker. The supported migration path preserves the prior attempt, clears contradictory verification on interruption and exposes a review flag without contacting the tracker. |
| guided_charging_sequence, guided_failure_resets | Four failures retained. An active sequence is disabled even with the legacy opt-in. Verify offline final-frame analysis independently. Revisit acquisition only under a separately authorized hardware scope. |

Legacy point analysis requires a complete matching payload, explicit aware anchor and direction, a count matching logical rows, and contiguous two-minute points for pairing. The mixed measurement importer independently requires a word count. Neither path retries with the other convention. The legacy API cannot overwrite conflicting points, reanchor a previously attributed report, drop an existing interval, merge across a saved barrier or insert into HA measurement history. Both conventions still require physical evidence.

### EVENT-03 — corrected offline

HA adaptation for charging history. The newest tied receipt previously produced 13.2 V by arbitrary record ID. Both results now remain visible with conflicting_event_candidate and latest sensors return unknown until a newer unique receipt. This does not establish device event order. Dated cranking events still use device time.

### Phase 5 compatibility decision

Replayed the unchanged five-file legacy comparison against the production toolkit at 295dba0. Both ManagerTests and Fixture produced the same five failures each. The 77 passing cases and 10 failures remain individually visible in the comparison. No legacy expectation was removed.

- Automatic import and implicit selection conflict with independently anchored, explicitly selected history. Retain both safeguards. See test_manual_selection_required and test_history_inbox_and_calendar.
- The legacy configuration API is absent. test_interrupted_profile_upgrade preserves the intent and marks interrupted state unknown. Never replay the submission on startup.
- The two guided sequence tests require active charging. test_legacy_requests_stop_before_transport covers all three guided commands, invalid HA requests and legacy opt-in rejection with zero connection attempts. test_active_guard checks capture-level rejection. These tests verify refusal only. Guided acquisition and physical profile application remain unresolved.

## [Local event review](EVENT_REVIEW.md)

RC6 differences include signed Android timestamp overflow, independent first-marker searches, partial-triple truncation and the local replacement key. Preserve stricter validation. Physical acquisition remains open.
