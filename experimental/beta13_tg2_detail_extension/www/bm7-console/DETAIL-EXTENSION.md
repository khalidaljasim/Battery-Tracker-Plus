# TG2 motorcycle detail extension — 2026-12-15

This extends the existing Honda and Ducati pages rather than replacing them.
The MiCasa hero, overview cards, typography, spacing, rounded corners, existing
core card styles/dimensions, graph configurations and navigation are retained.

## Components

- `detail.html`: seven collapsible sections B–H.
- `detail.css`: matches `micasa_care_row_v2` (86px minimum row, 16px padding,
  20px corners, 16/14/13px hierarchy and the established blue-grey icon accent).
  Inherits the signed-in parent's HA card/text/background theme variables.
- `detail.mjs`: saved-status rendering, draft editors, explicit preview/read
  controls and same-origin native iframe content-height adjustment.
- `detail-core.mjs`: restricted response-capable transport and draft validation,
  reusing the already installed `core.mjs` registry/admin/schema validation.

The existing standalone `index.html` workspace is unchanged and navigation to
it remains available. No new Lovelace JavaScript resource is registered.

## Dashboard embedding

Each existing motorcycle sections view gains one full-width section containing:

```yaml
type: iframe
url: /local/bm7-console/detail.html?v=4&entity=sensor.honda_cbr600rr_poll_outcome
hide_background: true
allow_open_top_navigation: true
aspect_ratio: 80%
grid_options:
  columns: full
  rows: auto
```

Use the Ducati poll entity for Ducati. The default native sandbox remains on.
The script adjusts the native iframe root/host height as disclosures open,
avoiding a fixed nested scrolling panel. If same-origin sizing is unavailable,
the native iframe retains its ordinary scrolling fallback.

## Configuration and safety contract

The user approved GUI implementation with **no settings changes**, so new
embedded editors are functional **validation/preview editors**, not save buttons:

- All seven named profiles; compatible voltage/application selectors.
- Full eleven-point draft SOC curves; catalog defaults; reset previews.
- Saved custom SOC point preview, only when a saved custom branch exists.
- Local display name, units, currency, fuel values, history days/series previews.
- Existing journey type/purpose/fees/remarks preview, only for real anchored IDs.
- Local parking duration preview; date-filtered paginated JSON/CSV export.

Every service request is authenticated as the existing administrator, resolves
the loaded BM7 entry from the selected registry entity, checks current action
metadata and requests/unwraps response data. Entry/action/enable/commit overrides
are refused. Preview operations force `commit: false`; no saving API exists in
this embedded client. No Bluetooth, schedule activation, import, profile apply,
firmware/reset/erase or recovery operation is mapped.

Native Configure remains the supported path for deliberate local saves.
Notifications/SOC configuration actions have no backend preview branch, so they
are not misrepresented as dashboard preview/save buttons. Native links open the
BM7 integration page; choose the motorcycle, then Configure.

The transport/UI blocks duplicate pending submissions. A presentation deadline
does not release a still-running backend request for a blind retry. Successful
status reads are retained if a later response fails or remains pending. No
tokens are requested, copied or persisted.

`verify=previews` is an explicit diagnostic URL only, not a normal saved dashboard
URL. It exercises sixteen local preview/read paths (including seven named
profiles), compares saved profile/preferences/alerts before and after, and
displays the results. Both actual trackers passed; temporary verification
parameters were removed from the saved dashboard afterward.

## Ducati retained readings

HA currently marks Ducati telemetry unavailable. Its four existing measurement
cards now use recorder-backed fallbacks, clearly qualified by a prominent stale
banner. Values were recorded at approximately **2026-12-15 13:22:58 UTC**:
94%, 13.29V, 26.0°C and `ok`. Last successful communication was
**13:28:05.828117 UTC**, before failure at **13:33:32.183683 UTC**.

The retained snapshot timestamp is displayed separately from last success.
No new telemetry is invented and live entity states are never rewritten.
On a page load with unavailable Ducati readings, one authenticated, bounded
ten-minute HA recorder query ending just after the last-success timestamp
refreshes the four retained values. If recorder history is unavailable, the
explicitly dated original snapshot remains the fallback—not an assertion of
newer data. Valid live HA readings always take precedence.
A session-only cache also retains subsequently displayed valid readings if
communication fails again. The ten-second card redraw reads this in-memory
cache only; it does not poll Bluetooth, repeat history requests or write storage.

No attempt was made to resolve or investigate either tracker's communication
failures. The UI follows actual success/failure transitions rather than treating
an earlier failure or recovery as permanent.

## Validation and synchronization

See `/local/battery-tracker-beta13-detail-extension-validation.md` and its sync
bundle for results, rollback location, outstanding evidence prerequisites and
test scripts. Actual screenshots are attached in the conversation; the HA
screenshot tool does not save image files.

Synchronize the four new frontend files, this document, tests, the validation
report and minimal dashboard patch instructions. Do not publish the complete
private dashboard backup, registry exports or diagnostics.
