# Phase 6 · RC3 reconciliation

Baseline 810fef1. The comparison covers repository code. Installed backend
revision, tracker retention and phone behavior outside the audited Android
build remain unknown. The ledger maps each adaptation to a primary section
below. Cross-cutting dependencies remain in relevance.related and the
original 13 local groups. A comparison does not certify a fix.

## Cranking

[P1-03](BLUETOOTH_DEPENDENCIES.md), [P2-02](EVENT_DEPENDENCIES.md),
[chooser](EVENT_PAGES.md) and [record identity](UPLOAD_IDENTITY.md)
distinguish a new D15503 transaction from a stored result. The app can
show a previous result offline. Neither history success nor a dashboard
refresh proves a fresh crank was received. No client-side proof of erasure
after download or of a required phone connection at engine start.

### EVENT-04 · Reproduced

The manual TG2 control in battery.mjs:844–862 calls read_tracker.
actions._read returns capture.outcome and test_archive_outcome separately.
The receipt therefore has more information than the persistent view.
capture.Capture.export retains frames and errors. result_archive.candidate
rejects nonpositive or incomplete evidence and add returns
not_positive_candidate. manager.crank_outcome prioritizes explicit errors
then archive disposition over capture outcome. AdvancedManager.run publishes
this after save. coordinator.radio_update merges it into the per-entry radio
dictionary exposed by BM7PollOutcomeSensor.extra_state_attributes.
advanced.setup_manager calls the same helper on restore. battery.mjs:624–625
reads those attributes, while test_history queries only HA storage.
The scheduled summary instead reads capture.outcome after its own checks.

| Synthetic input | Manual outcome | Frames | Persistent result including restored helper | Archive size |
|---|---|---:|---|---:|
| FF | no_data_candidate | 1 | not_positive_candidate | 0 |
| Silence | timeout | 0 | not_positive_candidate | 0 |
| Header only | timeout | 1 | not_positive_candidate | 0 |
| Link loss | remote_disconnect | 0 | not_positive_candidate | 0 |
| Complete | end_marker_candidate | 2 | archived_candidate | 1 |
| Repeat | end_marker_candidate | 2 | duplicate | 1 |
| Later FF | no_data_candidate | 1 | not_positive_candidate | 1 |

Phase 8 must expose capture, frame progress, archive outcome and attempt
time consistently across receipt, poll attributes, schedule and reload.
Describe FF as a candidate response. The current TG2 sentence “Tracker
returned no stored data” overstates the evidence. Distinguish an empty HA
archive, transport error, partial response and save failure. Preserve last
valid results, legacy IDs and unrelated tracker state. Add no retry.
Test cancellation, capacity, corruption, duplicate and conflicting payloads
alongside the table. Preserve the separate device time and receipt order.

### EVENT-05 · Reproduced eligibility difference

WORKFLOWS.md activities 19/20 at 41a378 and 41a9f4 filter nominal 6 and
StoredEnergy before page selection. RC3 app_catalog defines scene 7 as
energy storage. The TG2 selector offers a stored crank read. actions._read,
manager.run and scheduled_crank_allowed check various operation, capacity
and schedule conditions without the same profile filter. With valid saved
lead-acid profiles the 12 V motorcycle control, 6 V motorcycle and 12 V
energy storage each reached the mock connection twice, once manually and
once after a clean empty history response. This is a client policy gap.
No firmware limitation follows from Android's filter.

In Phase 8 check current saved context under the operation lock before
connecting, surface the reason on TG2 and skip scheduled reads for known
ineligible profiles. Verify zero connections on those cases and one per
eligible request, including profile changes while queued. Missing context
must remain explicit. The observed RC3 unconfigured path can read records.
Preserve compatibility without assigning default chemistry or claiming a
supported assessment. Allow archive browsing and ordinary polls independently.

## Charging

Fragments 9–11 advance on timers, while a final response supplies readings.
RC3 manager.run rejects active stages 1–3. import_charge accepts a recorded
16-byte final response and nonfuture receipt. actions._events allows
response-only historical review for missing context. TG2 shows archived
measurements. This is partial coverage. There is no authorized automatic
charging test or demonstrated tracker-side retrieval of prior phone results.
Require distinct receipts, duplicate handling, idle/high-speed/ripple units,
profile provenance and rejection of incomplete or wrong-stage data. Never
promote a timer, import time or engine start to a test result. Retain the
active-send prohibition. Hardware evidence and scope remain prerequisites
for any different acquisition route.

## History

HIST and G14-14 map to manager._retain_history, pending_summary,
reconcile_history and sync.mixed_sample_slots. The old ordinary-only
assessment is superseded for explicit mixed sample review. actions._review
supports import_samples. A reviewed mixed import retains event evidence and
rejects a later event placed after receipt. _import_scheduled_record leaves
ordinary data awaiting an independent anchor. Preserve this restriction.
Test the 3 V boundary, two-minute slots, event barriers, conflicting anchors,
duplicate replay and rollback. Retain stop words without inferring riding
behavior. G14-08 journey rebuilding and G14-09 stable bulk export remain
unavailable as production actions. Do not use mutable offsets as a snapshot
or attach annotations by proximity. Preserve metadata and defer trip editing.

## Daily

database-9 and G14-13 map to history_view.classify, aggregate_flags and
actions._calendar. Eligible ordinary rows use voltage >= cutoff for APK
status and voltage < cutoff for the separate warning. Temperature >100
is independent. Missing context leaves voltage status unknown. Verify exact
thresholds, empty dates, local day boundaries and first tied extrema.
TG2 history_calendar and recorder charts have distinct sources. Saved
multi-day comparisons and interactive exports remain presentation gaps.
Require correct units, no interpolated data in gaps and stable device selection.

## Live

P1-01 and protocol-8/9 map to bm7_connect._decode_notification and
coordinator updates. Retain session-scoped acceptance and the last valid
timestamp. Test malformed, pre-request, stale, reset-only and version-only
notifications, a successful subsequent poll and peer isolation. A connected
session and a recent valid reading are independent. No permanent link needed.

## Motion

coordinator.py:206–230 uses protocol.motion_fields and retains raw A/B.
Preserve the distinct rapid acceleration and deceleration mapping. G14-04
historical marker words require separate framing. Check asymmetric inputs,
stop barriers and unknown units. Physical meaning still needs comparison.

## Firmware

database-8 may hold an offer or a response. manager._restore_version
replays retained bytes and keeps uncertain legacy values for review.
Only report an observed candidate, never an offer as installed firmware.
Test joined, invalid and partial notifications, restart and prior valid
retention. Device-side confirmation remains open. No upgrade command.

## Lifecycle

config_flow.py discovery and unique IDs replace camera and app slot
assignment. __init__.async_unload_entry reopens on refusal or interruption.
async_remove_entry scopes both stores to the deleted entry. advanced_sensor
retains registered Beta 13 identities. Verify renamed entries, duplicate
addresses, denied unload, schedule rollback, explicit removal and survivor
reload. HA hide/reorder is independent of connection eligibility. Preserve
prior options and recorder data. No account purge on vendor errors.

## Recovery

P1-02 maps to coordinator.radio_session, link_changed and poll retry timing.
Confirm deadline and cleanup release the correct operation, late callbacks
cannot refresh a subsequent attempt and a peer can still operate. Keep
unknown link state after ambiguous teardown and distinguish passive presence
from a ready connection. Do not reproduce authorization or clock writes.

## Profiles

app_options.py and manager.save_named_profile route choices through
app_catalog and app_profile. Preserve valid profile and custom curve on
reload, explicit reset or voltage change and review unsupported legacy
combinations. Check all 11 points, preview staleness, curve orientation,
calibration and saved units. A local selection never confirms device
chemistry or changes live SOC by itself. EVENT-05 links profile to test scope.

## Alarms

app_options.async_step_app_alerts, alarms.evaluate, notifications.periodic
and abnormal separate SOC latches, periodic updates and newly archived
abnormal cranks. Keep opt-in local delivery, per-entry state and the strict
cooldown. Verify zero SOC, recovery, retained thresholds, status 2 at 6
and 18 V inclusive, exact and just-past intervals, duplicates and restart.
Schedule permission and abnormal notification permission are separate gates.

## Controls

actions._manager checks administrator, loaded entry and manager lifetime.
TG2 session.mjs binds entities to entries and bounds pending calls.
Preserve confirmation, per-entry busy state, local archive access and
late-reply rejection. Apply EVENT-04/05 to the manual and schedule panels.
Keep camera, map, cost and phone-specific preferences outside monitoring.
Verify translated forms, restored settings, mobile navigation and controls
after timeouts. Static source and Node tests do not certify actual mobile UI.

## Diagnostics

diagnostics.py selects counters, exception classes, review flags and schedule
state. Keep support output local and redacted. Provide counts and bounded
outcome categories for EVENT-04 without raw frames, identifiers or notes.
Check permissions, downloaded filename and contents separately in Phase 7.
