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

## B. Exports and tracker charts

### Source trace

* ShareActivity 41cff8:0044–00ac skips unchecked devices and stops after subscribing once. 1b81a8 selector 12 calls 1b6d34:000b–002e with one calendar and one address. Four separate queries retrieve history, crank, charge and trip rows. History 40d43c walks calendar days and adds only nonempty lists. The others use stored month keys (40c82c, 40c084, 40f084). No shared revision or transaction is apparent around those sequential reads. Do not guarantee a consistent workbook if the database changes.
* 1b6d34 opens an output stream at :0219. At :0579–05bd it consumes temperature, power, voltage and time, at :063c–0687 crank status/duration/voltage/time, and at :06e8–0761 charge status/ripple/load/no-load/time. :07eb onward includes trip, expense, location and text fields. :09c4–09de finalizes and emits the path or wraps a caught error. 28b20c checks existence and shares a stream URI with read access through the chooser, or reports a missing file. This is not evidence of an automatically uploaded support file. No actual sharing performed.
* Stage08 advanced.py experimental_app_export converts inclusive local dates into a half-open interval ending at next midnight. app_records.report accepts history or journeys only, returns JSON or CSV with an offset and limit ≤500 and creates no file. The TG2 detail page displays and selects returned text. Its query signature guards user filter changes, not new records. An earlier insertion between two limit-one history pages repeated the first result. Its CSV quoting did neutralize the synthetic formula. The staged test archive and root test_history have separate revision checks. Root history_calendar uses a before cursor. There is no common four-category snapshot.
* See STORAGE.md Chart range endpoints and CONFIGURATION_REFERENCE.md U03–04. 421444:01fe–0221 gates extrema on the display flag and exactly one enabled line. It selects the corresponding array and at :0242–028a skips −1001, updates on strict comparisons, keeps first ties and suppresses a second label at the same index. 420580 uses down/move X relative to origin divided by slot width, checks the four enabled arrays and invokes 422010 when there is a non-placeholder at the index. 421bcc:0004–0015 displays calendar base + index × 120 seconds + 60 seconds. This is the center of a display slot. It cannot establish a device clock or justify moving a sample by a minute.

### G14-09

One checked address and month drive four separate database reads, workbook generation and user-directed sharing. Neither the Android calls nor staged offset paging establish snapshot consistency.

**Evidence** — 41cff8, 1b6d34, 28b20c, WORKFLOWS.md Month export, Stage08 advanced.py and app_records.report, staged_gap_probe.py, root actions.py and result_archive.py.

**HA recommendation (adapt)** — Prefer explicit, authenticated, per-entry exports of measurements and attributed battery events. Preserve units, clock source and unknowns. Defer the full trip workbook and location content.

**Gap** — Production actions expose separate calendar and event pages only. Stage CSV/JSON omits the two battery test groups and duplicates a row under concurrent insertion. A consistent cross-category export requires a frozen revision and explicit dates.

**Acceptance** — Test both local date boundaries, DST, two entries, concurrent mutation, empty groups, formula-like text, unit and timestamp fidelity and denial for non-admins. Do not expose raw captures, notes or identifiers by default.

**Unverified** — No Android workbook file or chooser was executed. A complete device archive has not been demonstrated.

### G14-10

Android charts calculate extrema for a single visible line and derive a display clock from two-minute slots. Touch selection skips missing values. Chart rendering does not establish measurement time.

**Evidence** — 420580, 421444, 421bcc, 422010, 424954, 425930, 40d5a8, chart_probe.py, root history_view.view and actions.py, Stage08 app_records.device_settings and TG2 detail.mjs.

**HA recommendation (adapt)** — Use local-day calendar data and measured extrema per tracker and series. Keep recorder graphs separate and expose original anchored timestamps.

**Gap** — Root has paged values for three series with daily extrema and provenance, but no dedicated point inspector or saved period selection. Stage saves 1/3/5 and series preferences without proving a production chart. Avoid implicit polling on browse.

**Acceptance** — Verify gap display, constant series, exclusions, equal extrema, DST, selected timestamp, entry isolation, preference retention, no additional BLE traffic or recorder backfill.

**Unverified** — No native HA frontend rendering or Android interaction tested. Hardware timestamp accuracy remains open.

## C. Location, device visibility and support

* There are two distinct local location stores. N08 gates trip enrichment by tracker, while 408e48 tests whether any listed tracker enables GPS. In 4095cc the app skips null and zero-axis fixes, records the serialized address list, phone epoch seconds and coordinates, then truncates speed × 3.6. The inclusive range reader 40ce6c uses substring containment on the list. A shared fix cannot establish physical presence of an individual motorcycle. The ten deletion predicates in removal_probe.py leave the shared GPS record. See STORAGE.md.
* Luf.onLocationChanged is a multiplexed callback. On the branch at 1c2924:01b3–0239, the counter increments before the coordinate checks. Exactly 40 unregisters and returns. Otherwise a missing fix or either zero coordinate skips the write. A valid fix unregisters, looks up a battery by address and skips a missing row. It sets phone wall time rounded down to a whole second in milliseconds, copies Android Location values, calls replace and posts event 17 without checking the return value. This is the pin write, distinct from the shared GPS history and from other callback arms. The map query and renderer apply different filters (WORKFLOWS.md, 40bc58 and 41be60). Do not adopt a zero-axis sentinel, since those coordinates can be genuine.
* HA comparisons below use the repository component. The older stage08 diagnostics redacts selected keys on broader dictionaries. The current callback constructs a limited payload instead. In the offline HA installation, helpers/http.py defaults views to authentication. components/diagnostics/__init__.py checks admin for its websocket metadata handlers. DownloadDiagnosticsView.get dispatches separately and adds HA context and identifiers including a device name in the device filename. The component probe covers only the returned integration dictionary. Treat a downloaded file and its filename as private until separately reviewed.

### G14-12

The app persists an address-specific phone location with a phone timestamp. The parking view reads it with optional trip metadata. No battery row yields no parking record. A separate GPS series may cover several addresses.

**Evidence** — 1c2924:01b3–0239, 4095cc, 40ce6c, 288330:0008–0071, 2874a8, 287ba8, N08, support_gap_probe.py and removal_probe.py.

**HA recommendation (defer)** — Retain prior options. Stage08 app_records.gps_preference is a boolean. manager.py retains parking_timer and app_trip_metadata. A future manual pin or explicitly authorized HA location source must identify the tracker, origin, time and accuracy.

**Gap** — Neither a timer nor a ride interval establishes location. No attributed coordinate source or pin UI. Battery monitoring and marker pairing work without this input. Defer the map.

**Acceptance** — Test missing, stale, equator and prime-meridian fixes, consent withdrawal, deletion and isolation across two entries. Never copy shared phone coordinates to both automatically.

**Unverified** — Physical tracker location capability and disconnected retention remain unproven. No phone or map session exercised.

### G14-16

Show assigns sequence 2 or the selected slot to a checked inactive row. Hide persists zero and promotes a sole remaining positive slot to one. The app posts change events and requests remote synchronization after local updates. Sequence 1–4 controls connection membership in input order.

**Evidence** — 1b89fc:015c–01ed, 1bacec:00a8–0137, 21c820:0015–00f2, 411b64, 1f7a44, D12, VENDOR_WORKFLOWS.md addShow/removeShow and support_gap_probe.py.

**HA recommendation (adapt)** — Keep stable per-entry identity. Prefer HA entity visibility and view ordering. __init__.py separates unloading from explicit store removal. Leave presentation changes independent of both.

**Gap** — No integration-specific slot order. Do not translate hidden into disabled, removed or disconnected. A four-slot cap would discard eligible trackers.

**Acceptance** — Hide, reorder and restore two trackers across reload. Check IDs, archive, alarms and polling continuity. Verify explicit disable and remove separately and ensure refused unload preserves scheduling.

**Unverified** — No live frontend round trip, remote sync outcome or physical connection behavior verified.

### G14-17

Three rapid copyright taps expose crash and log choices. The app reverses the directory listing, collects checked indices and shares existing files through an Android chooser with read permission. Empty directory, no selection and no surviving files produce messages. This action is separate from remote log workflows.

**Evidence** — 41c158, 41c248:0090–00c5, 186850:008e–00b0, 41c3ec:0005–006a, 1869f0, 186a54:0004–0099, 263734 and support_gap_probe.py.

**HA recommendation (adapt)** — Use native per-entry and device diagnostics. diagnostics.py selects counters, error class and review states. manager.py and advanced.py supply schedule and delivery outcomes. See LOCAL_RELEASE.md for safe support instructions.

**Gap** — No raw log chooser required. HA supplies download authorization and wrapping. The component privacy test cannot establish safety of the entire download.

**Acceptance** — Check anonymous, non-admin and admin access separately and cross-entry paths. Inspect attachment metadata and body with synthetic names, errors, credentials, scanner labels, coordinates and raw packets. Confirm no vendor submission.

**Unverified** — HA component canary passed. HTTP access, full response and Android chooser delivery were not exercised.
