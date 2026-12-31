# RC7 cranking and charging candidate

## Current correction at 81812b1

The source now supersedes 04e8582. Frontend and version label are unchanged.
The DEX comparison pins list insertion at 1c4378 +0208, HistoryDao.replaceAll
at +053f, getLatestHisTime at 1c5d78 +0016 and the per-address maximum
timeline query at 40d68c +000d. The sync planner uses the later local time.
Validated mixed transfers containing qualifying ordinary samples alongside
start or stop events now retain an estimated request reference for planning.
This is an HA adaptation of the APK timeline lookup. The calendar remains
unchanged. Existing captures without a cursor may require one full read.
Gaps, unknown markers and incomplete extensions do not advance this cursor.

The six-word fixture changed from two maximum requests to 51,840 then 10
across JSON reload. Repository 50/50, component 47/47 in each environment,
both simulated trackers over 100 cycles, 72 DEX routing cases and package
checksums passed. Earlier upgrade tests below applied to 04e8582 only.
The Android conditional setup sequence in EVENT_ROUTES.md remains distinct
from the local version handshake. No motorcycle failure is attributed to it.

## Previous candidate

The paired source is `04e85820c5769b7f615e7519ca33382f67b26da0`. The backend
retains `1.0.5-rc.7+sync.4`. The version string also appears on the earlier
preview-only commit. Check the Git SHA, the package inventory and web build
`ef0d9d9e617cbb2a`. This evidence covers local software only.

## How the controls work

Open the selected motorcycle and choose **Cranking test** or **Charging test**.
Opening either view reads stored results without a Bluetooth request.

- **Sync cranking result** requests the stored event after history synchronization.
  A stopped schedule does not block a manual request. **Enable automatic sync**
  on a stopped, eligible entry starts history and cranking together every 15 minutes.
  Existing settings survive upgrades. New entries already default to the 15-minute
  option. To change the interval, use **History schedule** in Advanced controls.
  Abnormal alerts are independent. The first scheduled tick follows one interval.
- **Start testing** connects after confirmation. Each of the three Test buttons
  issues one stage. Neither opening the page nor waiting runs another stage.
  **Stop test** closes the session. Previously sent commands cannot be recalled.
  **Preview charging steps** remains separate and local.
- A valid charging final can arrive independently. No history download for an
  old phone charging test has been established. A countdown never creates data.
  Preserve prior saved results when no new result is available.

## Trace and acceptance

| Path | Android evidence | RC7 implementation and offline checks |
|---|---|---|
| Link | [Initialization and send wait](EVENT_ROUTES.md), 1c1024, 1c19b0, 1c1fe8 | advanced_toolkit/session.py holds the entry connection and FFF4 subscription, requires a version response and isolates stale callbacks. A wait-mode send wakes on any notification, up to four attempts on silence. Matching still requires a valid response. No retry on a received crank FF. |
| History | [Mode 1](EVENT_ROUTES.md), 1c5ed0, 1c5d78, 1c5f70 | manager._sync_cycle is shared by default manual crank reads and rolling sync. Zero goes directly to crank. Positive uses the last odd minute, two-minute slots, ten overlap records and the APK maximum of 51,840. The next request uses the newest eligible ordinary or attributed sample. Rolling estimates never certify calendar time. |
| Crank | 19a258 at 0493 and 04bc, 1c4080 | Reject interrupted or mismatched history. Preserve the FF/timeout distinction. Parse and deduplicate complete curves. Request live telemetry after FF or a completed crank. An explicit synchronize=false remains available for isolated diagnostics. Normal telemetry polls are separate. |
| Charging | [Step handlers](WORKFLOWS.md#charging-page-triggers--android-144-build-29), 293664, 293968, 293c38, 293394 and 1c3e68 | actions.py and charging.py require the same admin, tracker and session token. Each tap writes only that stage, with no automatic retransmission. Stage acknowledgements are optional. The session accepts a delayed final and distinguishes earlier receipts. Only a replayable final can populate the result gauges. |
| Display | [Event review](EVENT_REVIEW.md) and [presentation](ALGORITHM_REFERENCE.md) | TG2 shows stored curves and stage gauges. The local preview and actual action use the same 6-to-0 countdown. The UI offers cancellation and releases the browser controls on timeout. |

The Android comparison starts at history preflight. Four decision cases now match
through crank dispatch, including the no-cursor maximum. The maximum-size test
uses the production planner without overrides. It processes 12,962 history frames
and archives a synthetic crank. Other probes cover three final statuses, all 21
preview countdown values, delayed and absent finals, wrong owner, stage order,
disconnect, expiry, unload, an interrupted transfer, a second independent entry
and rolling retention after 100 cycles on each simulated bike.

## Boundaries and next evidence

- Android can submit clock, account authorization and battery profile data before
  preflight. HA uses the local version handshake and assumes an already configured
  tracker. No vendor login, clock or profile changes were added. Whether a tracker
  needs that setup repeated in the same connection remains unknown.
- Android chart suppression and pending trip routing are covered by the planner
  only. HA uses locally stored charts and has no Android trip state. HA closes the
  connection after returning to live mode. Automatic sync uses HA scheduling.
- HA allows 45 seconds of history inactivity and up to 900 seconds for a large
  transfer. The guided session expires after 120 idle seconds per step, with up
  to ten extra seconds for a final after the last countdown. These are HA resource
  deadlines. Observer disposal does not establish cancellation at the device.
- The phone may show local historical records. No evidence establishes whether
  the firmware consumes, retains or overwrites a particular event after a read.
  Neither the earlier empty responses nor Ducati link failures have a proven cause.

Next compare a sanitized trace of version, history counts, crank outcome and live
return with an independently observed fresh event for each entry. Match guided
final receipt and values separately. See [hardware checks](HARDWARE_VALIDATION.md).
No production changes, manual radio tests, firmware operations or installation
are authorized by this document. Earlier installation prompts target other builds.

## Offline validation at 04e8582

- Repository tests passed 48/48 and simulated normal polling passed 18/18.
- The packaged component passed 47/47 on both Python 3.13 and 3.14. File storage,
  loader and identity checks passed. Both environments completed upgrades from
  original RC7 and sync.2. All four runs retained the tested sensor IDs.
- Node passed 10/10. Chromium exercised all eight simulated HA actions, including
  cancellation and the three individual taps. Warm-cache verification passed.
- Both archives and inventory passed SHA-256 checks, covering 72 component files
  and five frontend files. The historical Phase 5 charging blocker is resolved
  for offline implementation only. The wider controls group remains open.
- Static APK review stays at 52.621%. The legacy ledger stays at 155/176.
  Independent hardware groups remain 0/10. There is no GitHub CI result for this build.
