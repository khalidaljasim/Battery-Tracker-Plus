# RC5 · Bluetooth reliability and diagnostics

Use [OpenCode instructions](RC5_OPENCODE.md) with the pinned source
`b5d7720012e4ef9dc6b006b03f35aa8054ef4829`. Version 1.0.5-rc.5,
frontend 1fa70c07637801d7. The later documentation checkpoint is separate.

## Evidence and limits

The owner's RC4 report establishes a prolonged absence and subsequent
post-connect failures. It does not identify the underlying exception,
another client or a faulty adapter. RC5 keeps the shared BM7 backend
and isolated TG2 assets. No connection reset, forced rediscovery, change
to polling configuration, battery logic, event commands or storage migration.

* BLE-ERROR-MASK reproduced offline when a failed write was followed by
  failing unsubscribe and disconnect. Keep the initial stage and exception
  class, then list cleanup failures separately. Expose only known exception
  names and safe codes. Scanner ranks refer to signal order within one poll.
* BLE-WAIT-LOSS wakes the live wait when the matching client disconnects.
  Ignore stale callbacks, skip a known disconnected client and clean up
  within existing limits. Reuse scheduled backoff and fresh scanner selection.
  Recovery requires valid telemetry. Diagnostics are per-entry and in memory.
* Stage labels describe the operation being awaited. BLE library discovery
  inside connection or subscription can surface there. The services stage
  covers explicit characteristic lookup and capability checks. Validation
  means notifications were seen without usable live data. A timeout or
  busy error cannot identify an outside client.
* TG2 uses cached HA state. A normal idle link can have fresh telemetry.
  Old readings lose their numeric display. Request expiry releases controls,
  without cancelling backend work or sending another request.

## Offline checks

Repository 27/27, scripted polling 17/17, frontend 8/8. The ride fixture
models 64 failed polls and more than four hours of calculated delays,
a failed connection, subscription failure and recovery with peer polling.
This is simulated time and synthetic Bluetooth. Chromium passed interaction,
seven simulated actions and warm-cache integrity. Active charging guards passed.
Both HA 2025.1.4 and 2026.12.2 passed 41/41 component checks each, package
loading, storage and RC4 upgrade rehearsals including 24 sensor IDs per entry.
The legacy downgrade test reproduces data loss. Never roll back code alone.
Local build checksums passed for both ZIPs and inventory.

[Candidate CI](https://github.com/khalidaljasim/Battery-Tracker-Plus/actions/runs/51728009715).
All four GitHub jobs passed. Physical checks remain 0/10. No live installation performed by this work.
