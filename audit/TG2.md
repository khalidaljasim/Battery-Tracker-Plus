# Battery Tracker Plus · TG2 handoff

## Scope approved by the owner

Replace the test battery tracker overview and detail panels only. Preserve the TG2 design and surrounding navigation. Keep the existing HA entries, entity identities, valid archives and local settings. The other TG2 dashboards, cards, resources, automations and integrations are outside scope. Do not revive the 22 legacy service dependencies. The archived clients under experimental remain evidence only.

Start with AGENTS.md and audit/CHECKPOINT.md on feature/antigravity-support. The task state is in git. No access to private chats, backups, live HA files or tracker addresses is required for development. The preflight reported Beta 13 installed, a completed backup job and no deployment. The backup has no verified restore rehearsal. No physical checks have passed.

## Replacement files and navigation

The separate frontend source is www/bm7-console. The five files must stay together. They are outside the component ZIP. A future authorized installation must pin both to the same revision and verify the old files and iframe URLs before changing them. Do not install or delete anything from these instructions alone.

| Panel | Existing HA iframe route |
|---|---|
| Battery workspace | /local/bm7-console/index.html |
| Tracker detail | /local/bm7-console/detail.html?entity=sensor.EXISTING_POLL_OUTCOME_ENTITY |

Use the actual registered entity ID, URL encoded. Any uniquely registered sensor on that BM7 entry can anchor the page. An unrecognized entity fails closed. Each page expects the same-origin, signed-in HA parent and an administrator. No token input or separate login. The panel uses 20 px corners, 86 px disclosure rows, blue-grey icons and inherited HA colors. The Settings link opens the native BM7 integration page. Existing TG2 navigation and non-battery graphs are not modified.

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

Before installation verify real HA frontend WebSocket responses, sandbox and CSP support, frame sizing, mobile navigation and theme against an approved test environment. Compare existing battery iframe routes and cache behavior. Confirm HA version and Python dependencies, installation ownership and release version ordering. Installed Beta 13 is newer than the development manifest 1.0.3. No version bump, release or production change is authorized. Preserve matched backup and storage. A code-only downgrade can discard four fields. See HARDWARE_VALIDATION.md for independent device checks.
