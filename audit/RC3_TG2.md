# RC3 · TG2-only installation

Apply only when sent by the owner with a full commit ID. This procedure isolates the presentation layer. The BM7 Python integration is shared across Home Assistant. No backend installation, restart, reload, tracker operation, persistent configuration change outside these three TG2 iframe URLs, or dashboard redesign is authorized.

## Scope and safeguards

1. Read the complete testing-ground-2 dashboard through the supported HA API. Save a verified private copy with revision. Verify the three existing view paths and exact single iframe targets against the owner’s RC2 deployment. Match the Ducati and Honda poll anchors to distinct BM7 entries. Note the actual installed backend version and any currently pending work. Do not resend, cancel or duplicate an outstanding operation. Stop on mismatched mapping, active dashboard edits or any need to change unrelated content.
2. Fetch the successful development CI artifact bm7-pair-<full commit> from khalidaljasim/Battery-Tracker-Plus. Verify workflow provenance, SHA256SUMS, inventory.json commit, version 1.0.5-rc.3, build 91c816710a7998cb and each frontend file against Git. A clean checkout of that exact revision can also run `python audit/build_pair.py --output dist --tag v1.0.5-rc.3`. Do not install bm7.zip.
3. Stage the five files of bm7-console.zip directly under **www/bm7-console-tg2-rc3/**. Do not replace www/bm7-console. Use a fresh folder or reuse verified identical files. Stop if an existing destination conflicts. Verify the served bytes, MIME types and versioned relative imports before editing TG2.
4. Change only the three existing iframe URLs below. Preserve card sizing, order, style, navigation and every other property. Use the exact build and entity query strings from inventory.json with only the directory prefix overridden for TG2.

| Existing TG2 view | Isolated iframe URL |
|---|---|
| battery-tracker-plus | /local/bm7-console-tg2-rc3/index.html?v=91c816710a7998cb |
| battery-motorcycle-ducati | /local/bm7-console-tg2-rc3/detail.html?v=91c816710a7998cb&entity=sensor.ducati_panigale_v4_speciale_poll_outcome |
| battery-motorcycle-honda | /local/bm7-console-tg2-rc3/detail.html?v=91c816710a7998cb&entity=sensor.honda_cbr600rr_poll_outcome |

5. Verify the complete diff, recheck the live revision immediately before guarded save and read back the configuration. Do not edit .storage. Leave the main Batteries page, other views, templates, shared assets and all other dashboards unchanged. Verify the URLs, navigation, correct bike association, one summary per bike, Refresh, tablet and phone layouts, including scrolling past the shared bottom bar where possible. Use no service calls to trackers, import, settings submission or schedule changes. Report any unavailable checks. On failure revert only those three URLs against the current revision, preserving concurrent edits.
6. Report redacted before and after revisions, verified hashes, frontend build, actual backend version and remaining checks. Keep backups and private evidence local. Never report a shared backend upgrade from a frontend-only installation.

## Capability boundary

The RC3 frontend limits waiting, isolates busy sections, rejects late results, separates recent readings from the BLE link and offers stored voltage plots by sample index where the archive contains valid data. Browser timeout does not cancel HA work. Never automatically resubmit when an outcome is unknown. With RC2 the live link is explicitly unknown. Do not infer a link from a successful poll or RSSI. No archive match proves neither tracker retention nor absence.

The separately packaged RC3 backend adds per-entry link transitions, optional passive advertisements, deadlines, progressive poll recovery, crank attempt reporting, short contention recovery for existing opt-in schedules and a basic battery form. This requires a separate shared component installation and is outside this procedure. Existing automatic crank eligibility still requires the notification options, a running schedule and a clean history response. No new schedules or tracker settings are enabled. The advanced menu retains custom curves, calibration and algorithm selection.
