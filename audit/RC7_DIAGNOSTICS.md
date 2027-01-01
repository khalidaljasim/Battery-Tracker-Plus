# RC7 supported diagnostics

Component source `c2dc4ab1b5f9418031cbb3751a2aeb036ad9c59f`, version `1.0.5-rc.7+sync.4`, frontend `95074d22d9912ec9`. The supplied OpenCode reports show sync.4 on both entries and the frontend on TG2 and MiCasa. The backend is shared across dashboards and entries. No independent live inspection was performed here.

The 07:50 Riyadh snapshot predates the first restored cycle. Each entry had a cached zero version flag, two retained frames classified as `empty_header_ff`, no stored crank or charging event and no fresh sync trace. Both rolling schedules were enabled at 900 seconds. The retained replies predate the restart. Check the first fresh post-start cycle separately for each bike. See [saved-device authorization](RC7_AUTHORIZATION.md#enrollment-and-saved-bikes).

## Earlier sync.2 report

The report confirms persistent 900-second rolling history schedules with automatic crank reads on both bikes. The Ducati reached an empty-candidate crank response. Honda's latest history attempt failed and its latest cycle skipped cranking. The previously reported empty result for Honda belongs to a different attempt. Both archives were empty. Two retained frames do not imply two crank results. The original classifier did not independently replay those frames. Firmware candidate 2.1 on each entry is unrelated to the number of available events.

Direct access to HA internal storage was unavailable. Retire the earlier direct-file prompt. No repeat inspection of the old diagnostic interface can recover the omitted data. The [authorization decision](RC7_AUTHORIZATION.md) still applies. No observed authorization requirement, lock state, retention policy or charging failure can be inferred from an empty crank result.

## Supported evidence on sync.4

Download diagnostics from the BM7 integration entry for each motorcycle. No separate service call, raw file access, tracker request, setup action or dashboard change is required to generate the report.

- **retained_reply_replay** replays cached and latest version captures and the latest crank capture already in the integration's memory, off the event loop. Only fields needed to distinguish missing, indeterminate, version flag, empty FF and end-marker candidates are returned. A replay is a second pass using the same decoder. It cannot reconstruct a complete session or verify the physical source.
- **recent_syncs_since_load** keeps eight completed or failed shared sync attempts per entry in memory. Each row starts fresh, with UTC timestamps, the stage reached and any exception type. A subscription records the version flag, authorization status category and presence of a profile header. History stages record requested and advertised counts, outcomes and errors. Crank, archive and live return come from that same attempt. A pre-subscription failure has no reply fields. Earlier sessions cannot fill in a skipped crank. No payloads or identifiers are included in these fields.
- "none" or false refers only to recognizable single-block headers observed while subscribed. A prefix during a stream could be incidental. No status is used as an authorization grant. The trace resets on reload. A saved version response cannot establish the state of a later session.

## Acceptance and next observation

The [compatibility probe](rc7_sync2_diagnostics_probe.py) generated synthetic records using the actual sync.2 tree and replayed them with this candidate. The same two-frame empty pattern, failed subscription, independent entries, redaction and bounded retention passed offline. Repository tests 64/64, polling simulations 18/18, packaged HA component 50/50 on each of 2025.1.4 and 2026.12.2. Legacy workflow count 155/176 unchanged. Static checklist 52.621%, zero change in each category. Physical acceptance 0/10.

Apply the following checks independently to both entries after a separately authorized installation. Each entry owns its own history cursor, eight most recent sync attempts and saved results. No shared success criterion can establish that both bikes passed.

| Motorcycle | Detail route | Verify on its own next scheduled cycle |
|---|---|---|
| Ducati Panigale V4 Speciale | `battery-motorcycle-ducati` | Check whether the saved empty result replays as FF. Match a fresh start to its own crank receipt and archive outcome. |
| Honda CBR600RR | `battery-motorcycle-honda` | Check the history stage and exception first. If history failed, record the skipped crank separately from any older empty reply. Repeat on a clean cycle. |

For each bike, use its own diagnostic export. Record the time of the next normal start, keep the official app closed on all devices and let one complete scheduled cycle run in reliable range. Check the time, history result, crank classification and archive. A time-matched positive result establishes success on that bike without a new HA authorization transaction. A failed history cycle gives no crank verdict. An empty response alone cannot isolate authorization. Opening the app afterwards can alter several variables and display a cached event. Check charging separately using a supervised test only if authorized.

Packaged rehearsals passed for both RC7 and sync.2 upgrade paths on both HA versions. Source-only downgrade remains unsafe. Keep matching configuration, storage and backend backups together.
