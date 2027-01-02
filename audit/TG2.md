# Battery Tracker Plus · TG2 handoff

[RC7 sync.5](RC7_VENDOR_CLIENT.md) · Build bb2d32383031fa6d discloses the vendor check before confirmed profile apply. Unbound profiles remain preview only.

[RC7 diagnostics for both motorcycles](RC7_DIAGNOSTICS.md) · Component c2dc4ab pairs with frontend 95074d22d9912ec9. Use the paired inventory for the workspace, Ducati Panigale V4 Speciale and Honda CBR600RR routes. Preserve each route's own poll sensor and existing MiCasa adaptations. Hardware validation remains pending.

[RC7 authorization](RC7_AUTHORIZATION.md) · Build 95074d22d9912ec9 pairs with fcab353. Profile review stays local. Standalone clock changes require confirmation.

[RC7 startup](RC7_STARTUP.md) · Build eb83e38db41bd1ea requires the nine-action backend at 710e42e. Tracker setup is optional and can change device settings. Installation held.

[RC7 reconciliation](RC7_RECONCILIATION.md) · Frontend aca88fb0145896d9 distinguishes guided, passive and imported charging responses and displays post-crank telemetry status. Pair with 07b57c3. Older installation prompts target previous builds.

[RC7 event correction](RC7_EVENTS.md) · Use Cranking test for Sync cranking result or Enable automatic sync on a stopped entry. Charging test offers Start testing and a separate offline preview. Web build ef0d9d9e617cbb2a requires the matching eight-action backend at 04e8582. Earlier install prompts remain historical.

[RC7 local sync.4](RC74.md) · Preview charging steps is local only. No simulated measurement is saved. Previous install prompts refer to older builds.

[RC7 sync and charging](RC73.md) · Local candidate only. No authorization to install. Earlier prompts reference prior builds.

[RC7 automatic synchronization](RC72.md) · Use the [maintenance build paired handoff](RC72_OPENCODE.md) for the new automatic sync mode. Earlier installation guides are historical.

[Separate TG2 test views](RC71_TG2.md) · Use this frontend-only handoff for an existing RC7 backend. Earlier paired installation instructions below are historical.

Use [RC6 paired handoff](RC6_OPENCODE.md) for the authorized RC5 backend upgrade and three TG2 URLs. Prior procedures are historical.

Previous [RC5 handoff](RC5_OPENCODE.md) retained for reference.

Use [RC4 handoff](RC4_OPENCODE.md) only for a separately authorized shared backend upgrade and isolated TG2 refresh. Keep the RC3 frontend-only procedure as history.

## RC3 · TG2 only

Use [RC3_TG2.md](RC3_TG2.md) for the isolated frontend and three URL changes. RC2 screenshots confirm the prior upgrade. The earlier deployment procedures below are historical. The shared backend remains outside this installation.

## Scope approved by the owner

Replace the test battery tracker overview and detail panels only. Preserve the TG2 design and surrounding navigation. Keep the existing HA entries, entity identities, valid archives and local settings. The other TG2 dashboards, cards, resources, automations and integrations are outside scope. Do not revive the 22 legacy service dependencies. The archived clients under experimental remain evidence only.

Start with AGENTS.md and audit/CHECKPOINT.md on feature/antigravity-support. The task state is in git. No access to private chats, backups, live HA files or tracker addresses is required for development. The preflight reported Beta 13 installed, a completed backup job and no deployment. The backup has no verified restore rehearsal. No physical checks have passed.

## Replacement files and navigation

The separate frontend source is www/bm7-console. The five files must stay together. They are outside the component ZIP. A future authorized installation must pin both to the same revision and verify the old files and iframe URLs before changing them. Do not install or delete anything from these instructions alone.

### Unified motorcycle layout

Use the three values from inventory.json. Match views by their existing paths under testing-ground-2 and check the current card URLs before any future separately authorized patch. For RC1 follow TG2_DEPLOY.md. Replace both motorcycle detail bodies with one iframe each. Only the workspace retains its surrounding cards and receives a URL-only change. Preserve shared navigation and the main Batteries page.

| View | Iframe URL |
|---|---|
| battery-tracker-plus | /local/bm7-console/index.html?v=e163f5e4157c60ef |
| battery-motorcycle-ducati | /local/bm7-console/detail.html?v=e163f5e4157c60ef&entity=sensor.ducati_panigale_v4_speciale_poll_outcome |
| battery-motorcycle-honda | /local/bm7-console/detail.html?v=e163f5e4157c60ef&entity=sensor.honda_cbr600rr_poll_outcome |

The workspace maps only these two known poll anchors to parent views. Other entries do not get guessed routes. A mismatched motorcycle view is rejected. Navigation uses parent history and the HA location-changed event. Screen and confirmation labels use registry names or safe fallbacks, never config entry titles. Service calls still target the loaded entry ID. The old open=sync query is retired. After editing assets run `python audit/build_pair.py --stamp` and refresh the reviewed URLs from the new inventory.

The panel uses 20 px corners, 86 px disclosure rows, blue-grey icons and inherited HA colors. The Settings link opens the native BM7 integration page. Existing TG2 navigation and non-battery graphs are not modified.

The panel uses cached HA sensor states and explicitly labels past results. It never polls a tracker on page load. A failed poll hides the last voltage, charge and temperature. Each operation resolves a loaded entry, validates mandatory HA response metadata and sends one entry ID. There is no timeout retry. Refresh reloads status and clears unsaved form drafts.

| Interface | HA contract |
|---|---|
| Battery history | history_calendar with selected local day, series and cursor. Lines join only consecutive two-minute values. |
| Cranking and charging | test_history with a per-kind revision and receipt-time order. Ties remain flagged. |
| Inbox | pending_history and review_history. Explicit capture, independent timestamp and preview are required before import. Mixed captures keep event evidence. Discard requires confirmation. |
| Tracker reads | read_tracker for version, recent history or stored cranking only, with a separate confirmation. |
| Schedule | pending_history for status. Explicitly confirmed history_schedule changes only. |
| Charging import | import_charge for an independently recorded final result and original receipt timestamp. No active test. |

There are no legacy journey, parking, export, raw offset, tracker-write or flashing controls. Existing native preferences remain available. Deferred Android workflows remain in the audit inventory.

## Tests and remaining gates

Run `node --test audit/tg2_session.test.mjs` and `python -B audit/tg2_browser_probe.py` from the repository. The latter requires Playwright, PyYAML and Chromium. It intercepts requests and uses synthetic states and stubbed responses with fields drawn from services.yaml. It exercises all seven actions, failed readings, terminal cancellation, selection, preview invalidation, missing response support, two trackers and access denial. No real browser session or network credentials are used. Package and upgrade tests remain separate, see LOCAL_RELEASE.md.

The revised handover identified a manually staged installation with no proven HACS or Marketplace update path. The 1.0.5-rc.1 sources supersede the version-order hold. Both HA matrices passed in isolation. The Chromium parent-shell mock remounts each view's iframe. The separate loopback cache test uses synthetic old bytes and a 31-day cache. Neither is a live HA or Safari result. Actual parent navigation, Safari cache and layout, server response bytes and device state remain pending. See LOCAL_RELEASE.md for delivery and rollback.
