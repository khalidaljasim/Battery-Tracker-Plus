# Phase 2 — development-gap assessment

Compared the Android 1.4.4 client, the private beta14 candidate with patches through stage08 and the shipped component tree at a7b4cf9. “Verified” on a G14 row means its software behavior and implementation difference were traced. It does not certify a completed feature, physical device behavior or a deployment. Decisions apply to release planning. Deferred work stays in the register. All hexadecimal locations are classes.dex code items and code-unit offsets unless specified. Component paths below are relative to custom_components/bm7, with helper modules in advanced_toolkit.

## A. Activity without the phone

**Can HA recover a ride?** The app can construct an interval from downloaded point data without a GPS fix. The inspected production HA importer cannot automatically turn such a capture into a ride. Neither disconnected logging, the exact meaning of those markers on each motorcycle, retention time nor the reliability of device timestamps follows from the client parser. Do not generate a last-ride, engine runtime or ride-specific charging result from Bluetooth availability alone.

### Source trace

* 1c4378:0275–0320 produces mark 1 from flag 2 and mark 2 from flag 4. At :047e–0496 flag 5 uses an epoch and two following words. The first word below 500 consumes the extension for mark 2. At or above 500 it takes mark 3 and reconsiders the word. This threshold controls framing. It is not an acceleration limit. Preserve raw words even when their physical units are unknown.
* After reversal, :0583–05ac starts with no prior state, then a mark 1 sets state 1 and replaces the pending start time. A mark 2 copies both motion values. With state zero, :05cf–061c asks 4102e0 for the latest usable start. A missing start skips the timestamp assignments and still reaches normalization. State 1 uses the in-batch start. Other nonzero states skip pairing. Mark 3 at :07b7–07c0 branches to :079e, setting state 2. This prevents a subsequent stop from falling back across that barrier. Do not synthesize a missing start.
* :0636–065c applies two successive address-scoped lookups before the inclusion check. At :068a the constant is 1000 ms. GPS disabled (:068c) or no fixes (:06aa) both branch to :0770, carrying this constant into :077e–0798. With fixes, :06c1 preserves it too. Persistence requires end strictly greater than normalized start plus 1000 ms. 1c5f70:00a9–00ae has the same strict guard and its :00c6 branch skips GPS work directly to :0191–0195. Phone GPS is a separate input for distance, locations and fees. This proves a local path without those inputs, not collection while offline. See STORAGE.md and ALGORITHM_REFERENCE.md.
* In production, report.replay with explicit matching payload and anchor calls history.decode_records and reconstruct_trips. Only consecutive timestamped, two-minute samples between compatible markers can pair. A gap record breaks pairing even when it carries a candidate stop. sync.ordinary_history_span rejects nonzero event bits. manager._retain_history records an ineligible pending capture, not an automatically usable ride or a partial ordinary import. This can also withhold ordinary samples from a mixed transfer. Keep that guard until event framing and clock attribution are confirmed.

### G14-08

The local trip key is address plus start. Android first snaps to the latest matching start within inclusive ±120 seconds, then to the latest start with a stall within the same window of the adjusted value. It rejects an existing start < candidate ≤ stall and replaces accepted rows. This does not resolve every overlap.

**Evidence** — 1c4378, 40f78c, 40f8d4, 40e9e0, 40eb00, 4102e0, STORAGE.md. Stage journey_archive.rebuild, manager.rebuild_journey_candidates and annotate_journey. Root manager.load and _save.

**HA recommendation (adapt)** — Retain activity evidence per entry with explicit timing confidence. Require review for overlaps, corrections and ambiguous annotation matches.

**Gap** — Root preserves existing point, barrier, trip and annotation maps, with no equivalent staged rebuild action. Stage rejects conflicting point bytes and respects barriers, but recomputes identity from start/end. Replacing points with a +120 s correction orphaned a synthetic note. The note remained under the old key. Never auto-attach it by proximity.

**Acceptance** — Replay identical, adjacent, corrected, missing-start, crossed-barrier and conflicting records across two entries. Preserve notes, provenance and prior state on failure or reload. Require an explicit, reversible resolution for ambiguous matches.

**Unverified** — Real event retention, record order, time anchor and absolute alignment after a disconnection.

### G14-04

Stop motion preserves A then B as rapidAcce and rapidDece. The app assigns these directly to speedUp and speedDown. Live telemetry sorting cannot be reused here.

**Evidence** — 1c4378:030f/0320,047e/0491,05c1–05cc. Root history.Record, Trip, report.replay, sync.ordinary_history_span. activity_gap_probe.py and trip_marker_probe.py.

**HA recommendation (adapt)** — Retain raw paired words with stop evidence for battery activity review. Defer rider-behavior labels and derived ride sensors pending validation.

**Gap** — Root decodes the raw stop fields but Trip contains only start, end and duration. Stage rebuild also omits motion from the trip. No automatic mixed-event ingestion. This assessment leaves the existing live decoder intact.

**Acceptance** — Both word orders and zero must survive replay. Reject truncated extensions. At 499/500/501 verify word consumption. Do not promote unanchored or conflicting samples, cross a gap or contaminate another entry. Review mixed-history recovery before release.

**Unverified** — Whether either tracker records unconnected events and what those words physically represent.

### G14-07

The app builds year/month ranges and three category tabs. It pages 20 rows by descending start with strict stall < cursor. All-type totals instead use an inclusive start range. A crossing trip or stall at the cursor can disappear from the list but contribute to totals.

**Evidence** — 2a6c04, 298d24, 298cc4, 40f53c:001c–0055, 40f410:0011, 2984c8, STORAGE.md Trip pages and totals, trip_page_probe.py.

**HA recommendation (defer)** — Defer a dedicated journey calendar. Keep HA history_calendar focused on anchored battery samples. A future activity view should group by local start date with stable pagination.

**Gap** — Stage journey_view.view uses local start, ID tie-breaks and a revision guard. Production has no journey list action. Absence of a journey row cannot establish that a bike was parked.

**Acceptance** — Test 21 tied starts, equal stall cursor, overnight trips, local month rollover, missing anchors, stale revisions and tracker isolation. Keep ordinary battery days independent.

**Unverified** — No evidence that a tracker transfer always covers an entire day.

### G14-15

Android counts all three local types while summing distance and fees for the active type. A supplied TripPageBean can raise individual counts and totals independently. No universal remote dependency follows from this branch.

**Evidence** — 2984c8:0140–01bd, 41f544, 40e698, ALGORITHM_REFERENCE.md Trip distance and fees, stage journey_view.view, app_records.cost_breakdown and test_journey_view.py.

**HA recommendation (defer)** — Defer trip accounting and classifications. The observed calculations do not feed battery voltage, SOC, cranking or alarm thresholds. Preserve saved metadata without inventing costs.

**Gap** — Stage filters and aggregates before paging, separates currencies and treats missing inputs as unknown. Stage uses explicit cost bases and two decimals. Android formats totals to one decimal. Root has no expense summary or category UI.

**Acceptance** — Verify whole-set totals across pagination, independent currency buckets, unit conventions, unknown versus explicit zero, metadata edits, category filters and per-entry isolation.

**Unverified** — Source of any remote maximum is unresolved under api-26–28. No automatic distance or currency inferred.
