# Battery Tracker Plus — TG2 detail extension validation

Completed 2026-12-15. **PASS for achievable GUI scope; hardware-dependent controls
remain gated. Tracker communication intermittency is intentionally unresolved.**

## Installed source

- Commit: `de5fc7aef8cd50ef81903f9f04a604107169cc1d`
- Repository: `khalidaljasim/Battery-Tracker-Plus`
- Branch: `feature/antigravity-support`
- Authoritative directory: `experimental/beta13_consolidated/custom_components/bm7/`
- Installed integration: `1.0.4-beta.13`, **73/73 files byte-identical**.
- Dependencies unchanged: `pycryptodome==4.8.0`, `aiofiles==25.1.0`.
- **No local integration source changes, settings changes, physical tracker writes,
  integration reloads or HA restarts.**

## Dashboard changes

Only existing TG2 Honda and Ducati detail views changed. Existing overview cards,
MiCasa dark-gradient heroes, theme, core card dimensions/styles, graph
configurations, navigation, Technical information and communication statistics
were preserved. No generic replacement layout or new Lovelace resource.

Seven subordinate expandable sections were added directly to both detail pages:

1. **Battery configuration:** saved app profile/voltage/application/types/expected
   hex/curve status, local display name and fuel/history summary.
2. **History & sync:** actual schedule/import status, local archive count, latest
   candidate capture, coverage limitations and missing anchor/offset evidence.
3. **Cranking & charging:** saved capture availability, FF no-data states and
   prerequisite-gated candidate assessment.
4. **Notifications & alerts:** actual daily/abnormal switches and intervals,
   scheduled cranking dependency, SOC switch and both thresholds.
5. **Journey / trip:** anchored availability, metadata support and rebuild
   prerequisites. No fabricated trips.
6. **Parking & export:** actual local timer status, preview-only duration control,
   inclusive timezone-aware JSON/CSV export and explicit pagination.
7. **Advanced diagnostics:** poll/success timestamps, duration, cumulative success
   rate/counters, scanner availability, firmware/profile candidates and gates.

A native styled freshness card was added below each hero. Ducati's existing
measurement cards retain genuine recorder-backed values: **94%, 13.29V, 26.0°C,
OK** in the original **13:22:58 UTC** fallback snapshot, explicitly marked stale
when used. Last-success and retained-snapshot timestamps are separate. A bounded,
read-only HA recorder query on page load refreshes retained values when live
Ducati entities are unavailable; if history is unavailable, the dated original
snapshot remains the fallback. Fresh live values always take precedence.
No live state is rewritten and no health conclusion is made. Dynamic recorder
retention and non-mutation were tested in isolated browser fixtures; actual stale
fallback and subsequent naturally recovered live rendering were screenshot-verified.

## Functional controls

Every new embedded service control uses the signed-in HA administrator,
registry-resolved loaded BM7 entry, current parameter schema, response-only
contract and `return_response: true`. Responses/errors are displayed safely as
text. UI/transport duplicate submissions are blocked.

Implemented draft editors:

- Seven named profiles with voltage-compatible application selectors.
- Eleven-point SOC curve input, validation, catalog defaults and reset preview.
- Saved-custom-curve point preview when a saved custom branch exists.
- Device name, distance/fuel units, currency, fuel values, history days/series.
- Existing anchored trip type/purpose/parking/toll/remarks previews.

Other controls: saved-status refresh, coverage read, synchronization planning,
saved offset review, saved capture read, gated test assessment, parking preview,
date-filtered JSON/CSV export, next page and export text selection/copy.

**No settings changes were authorized.** Therefore new embedded configuration
editors execute real backend validation/previews with `commit: false`; they do
not save. Native BM7 Configure remains linked for deliberate local saves.
Notifications/alarms have no backend dry-run branch, so no misleading dashboard
Save action was added.

Timer start/cancel/replacement, profile apply, schedule activation, active
capture/charging, BLE observation, offsets, reconciliation/import, reset, erase,
firmware and Bluetooth recovery are intentionally not exposed in the new client.
The pre-existing standalone advanced workspace was left unchanged.

## Native Configure

Both actual entries returned the expected native menu:

- Monitoring settings
- Battery profile and custom SOC curve
- Device/fuel/history preferences
- Notifications and SOC alarms

Both temporary verification flows were aborted without submitting settings.
Native profile/curve/preferences/alerts behavior, including local persistence and
cancellation, passed the isolated native suite. Open-dialog pixel interaction is
not claimed from a screenshot-only tool. No native code repair was necessary.

## Validation

- **232 automated tests passed:** 170 adapted consolidated regressions, 17 core
  tests, 16 native/HA tests, 13 new transport/validation tests, 16 browser tests.
- **16 additional actual read/preview controls passed on each motorcycle.**
  These included all seven named profiles, custom eleven-point/reset previews,
  current preferences, parking preview, JSON/CSV export, sync planning, saved
  offset review and saved capture. Saved profile/preferences/alerts matched
  before and after. Nine initial actual saved-status reads also completed.
- Positive custom-point/journey/assessment paths unavailable on actual trackers
  were exercised only in isolated fixtures, never synthetic live HA data.
- Actual desktop (1440px) and mobile (390px) rendering checked for both bikes.
  Parent-theme inheritance was also checked with an isolated dark-theme fixture.
- An empty disclosure-query selector defect found during screenshot validation
  was fixed and regression-tested. Final URLs have no verification parameter.
- Dashboard saved with reviewed revision guards and read back exactly.
  Summary/unrelated views, templates, graph definitions and core styles unchanged.
- All **16 static entity references exist**. Lovelace actions are only existing
  `more-info`, `navigate` or `none`; none call response-only services directly.
- HA configuration check: **valid**, no errors or warnings.
- Screenshots are attached to the conversation. The screenshot tool does not
  save image files; no downloadable screenshot files are claimed.

## Tracker status and outstanding prerequisites

At the final runtime check (`2026-12-15T19:04:16Z`):

- **Honda:** stale/unavailable at the latest check. Last successful communication
  `2026-12-15T15:37:43.684953+00:00`; last recorded attempt failed at
  `2026-12-15T15:43:18.798120+00:00`; 308 cumulative successful / 5 failed polls,
  98.4%, one consecutive failure. Earlier successful polling was observed;
  no GUI health claim or communication repair is made.
- **Ducati:** naturally reporting at this snapshot, last successful communication
  `2026-12-15T19:01:24.744132+00:00`; 304 cumulative successful / 40 failed polls,
  88.4%, zero consecutive failures. Its earlier stale state and retained
  readings were verified. This natural recovery is not attributed to the GUI,
  and underlying intermittency remains uninvestigated.

Outstanding: independently corroborated history time/order/cadence; complete
offset body and trusted overlap; anchored journeys/events; explicitly saved
custom/numeric app profiles; clean positive cranking/charging evidence and curve
readback. These remain unavailable or candidate—not zeros or verified results.

## Rollback / GitHub synchronization

Original TG2 backup (actual inner configuration, verified top-level `views`):
`/homeassistant/backups/dashboards/testing-ground-2.20261215_140740.json`.
Original frontend files were copied to the validation workspace before changes.
Restore a dashboard only through the supported `hab dashboard save-config`
workflow after rollback approval, then verify readback.

New local files requiring synchronization:

- `/homeassistant/www/bm7-console/detail.html`
- `/homeassistant/www/bm7-console/detail.css`
- `/homeassistant/www/bm7-console/detail.mjs`
- `/homeassistant/www/bm7-console/detail-core.mjs`
- `/homeassistant/www/bm7-console/DETAIL-EXTENSION.md`
- This validation report, relevant changelog entry and the two new test scripts
- Minimal dashboard extension/retained-reading patch instructions

Workspace: `/data/v2/cache/opencode/btp-beta13-detail-extension-20261215/`.
The sync bundle excludes private whole-dashboard backups and diagnostics.
No GitHub commit or push was performed. Prior unsynchronized standalone-console
files are still needed as dependencies; the bundle includes the existing
`core.mjs` and contracts for reference.

**HA restarts in this extension: 0.**
