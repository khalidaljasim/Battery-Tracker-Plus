# Experimental Battery Tracker Plus candidate

This directory contains the standalone protocol toolkit, guarded Home Assistant overlay, build tools and regression tests. It is not automatically loaded by Home Assistant. The normal integration remains unchanged.

## Local verification

From this directory, install requirements in a virtual environment and run:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

The suite includes synthetic transport tests and fixtures derived from observed hardware responses. Run the full suite on the exact revision before deployment.

## Build for controlled validation

The overlay identifies this experimental build as version `1.0.4-beta.11`. Always record the immutable Git commit and package SHA-256 as well. The core manifest is unchanged. Tracker identity is derived from the exact Battery Tracker+ advertisement; local battery calculation profile is not detected chemistry. No existing battery profile, entry ID or entity ID is rewritten.

Use a disposable checkout of the existing development branch with persistent PollStats. From this directory run:

```sh
python build_candidate.py /path/to/repository /path/to/bm7.zip
```

The builder copies the integration, applies a guarded overlay, compiles and packages it. It does not install or publish. Review resulting changes and validate in a real Home Assistant environment before deployment. Existing entry IDs, battery polling intervals and dashboards must be preserved.

The overlay adds admin-only experimental capture, summary, read and history analysis services; per-entry shared locking; persistent latest captures and candidate diagnostic sensors disabled by default. No advanced requests run periodically. Capture requires explicit opt-in. Charging stages additionally require separate active-test approval and physical supervision; do not execute them until the procedure is established. No clock, erase, reset, chemistry, calibration, lock or unlock commands are included.

Historical transfer boundaries, request parameters, timestamps, power-gap handling, event semantics, duration and ripple units remain unverified on hardware. The history analyzer requires a manually verified payload and optional independently established timestamp anchor. It does not backfill the HA recorder. Candidate results are not validated battery-health measurements.

## Validation sequence

1. Run original repository tests and the experimental suite. Build against the full pinned source and verify HA dependencies, service schemas and lifecycle.
2. Back up HA and install only after approval. Check existing telemetry and persistent diagnostics, session cleanup, and reload behavior.
3. Capture version, history and cranking independently using the admin-only service. Preserve notification boundaries and raw evidence locally, and compare against the official mobile app in mutually exclusive sessions.
4. Use real responses to resolve unknown protocol behavior before implementing automatic synchronization or publishing a stable release. HACS and full HA runtime validation remain pending.


## Parameterized history validation candidate

History capture requires an explicit integer `history_records` from 1 to 51840. For an initial bounded probe use 10. The request count is encoded at offsets 6–8, big-endian, with offsets 3–5 zero in this candidate. This is a static-audit-derived request format, not hardware-validated synchronization. The CLI accepts `--history-records 10`. The service requires `history_records: 10` alongside administrator opt-in. Firmware replay adds a version candidate and retains raw bytes. Replay retains recorded notification offsets; older reports without offsets report unknown timing. Actual version and empty history/cranking responses have been obtained on two trackers. An incorrectly encoded Ducati history request produced a CA80 header and 207 notifications before disconnection and timeout. Non-empty measurement candidates exist, but a complete bounded history transfer, timestamps and positive cranking responses remain unvalidated. No automatic synchronization or active charging tests are enabled.

## Corrected history and capture reliability candidate

The static audit indicates a big-endian three-byte count at offsets 6–8. A ten-record request is `D1550500000000000A`. The earlier little-endian encoding is superseded. The corrected format is not hardware-validated yet. Host-side capture bounds and a conservative header mismatch stop protect against excessive acquisition; they do not prove device-side transfer limits. Remote disconnect, timeout, cancellation and cleanup errors remain distinct. Cancellation during acquisition retains bounded partial frames and re-raises cancellation after saving in the manager; repeated cancellation or storage failure may prevent persistence. Replay retains the source outcome and suppresses decoded diagnostics for failed acquisitions. The firmware version candidate sensor is disabled by default and uses persisted successful capture evidence, without automatic Bluetooth traffic. Absolute timestamps, history transfer completion and charging units remain unverified. No APK or private capture dataset is published.

## Beta 2
Battery voltage and chemistry selection is available regardless of state algorithm. These are local calculation profiles, not tracker configuration writes. Unsupported voltage/type combinations are rejected. Firmware diagnostics project the last successful candidate, with latest acquisition outcome and errors separately exposed. Beta 1 hardware observations demonstrated ten-record big-endian history requests on two trackers. Absolute timestamps and sample ordering remain unverified; no automatic history synchronization is enabled.

## Beta 3 — historical framing and planning
The ordinary ten-record framing demonstrated on both physical trackers is recognized automatically only when the explicitly bounded request, count, ordinary records, terminal marker and padding agree. Later live notifications are excluded. Event/gap variants remain unresolved. No absolute timestamps are assigned. The offline planner follows the APK Lbg;.i observed minute alignment, 120000 ms divisor, ten-record overlap and 51840 ceiling; it defaults to the hardware-tested ten-record cap. The initial/no-history branch and boundary arithmetic are not claimed equivalent to the app. Rejected notifications retain a bounded prefix within the acquisition budget. Trip counts without an anchor remain unavailable. No device configuration writes, clock synchronization, automatic requests or recorder backfill.

## Beta 4 — timestamp reference and candidate reconciliation
APK 1.4.4 Lbg;.i offsets 0038–0062 stores an aligned reference in g. Lo7.run 02c1–02c3 passes g into Lbg;.d, whose ordinary-record branch 011f–0124 subtracts record position times 120000 ms. The no-history branch 0064–0078 uses 51840. The gap branches 0189–01e9 consume additional bytes and adjust time; these are deliberately not automatically interpreted. The new offline reference helper and explicit ordinary timestamp candidate implement the ordinary path only. A command-start reference is exposed as candidate metadata, not assigned to measurement entities or used as verified tracker time. Candidate reconciliation requires explicit reference provenance, preserves identical overlaps and rejects conflicting records atomically. It is not wired to automatic HA synchronization or recorder persistence. No device writes are added.

## Beta 5–6 — persistent candidate reconciliation
Beta 5 adds a persistent ordinary candidate archive. Beta 6 exposes the manager operation through admin-only response service `bm7.experimental_reconcile_history`. Preview is the default; persistence requires `commit: true`. Supply a timezone-aware ISO 8601 reference and provenance. No Bluetooth traffic, recorder backfill or automatic synchronization is introduced. Timestamp semantics remain unvalidated on hardware. Full HA runtime validation is required.

## Beta 7 — archive retrieval and bounded synchronization preview
Admin-only `bm7.experimental_history_archive` provides newest-first pages of up to 500 candidate rows; pass the returned next_before cursor to continue. `bm7.experimental_plan_history` uses the previously audited APK Lbg;.i count calculation (two-minute divisor, ten-record overlap, 51840 ceiling) with a local cap of ten, using the newest stored candidate timestamp. Neither service initiates BLE traffic or writes storage or the HA recorder. Candidate timestamps, event gaps and sample cadence remain unvalidated. The archive is not a guaranteed complete history and no automatic synchronization is enabled.

## Combined Beta 9–10 candidate (Beta 8 unresolved)
Explicit admin opt-in enables a per-entry delayed periodic ten-record capture through `bm7.experimental_history_schedule`. Default 1800 seconds, range 900–86400. Busy polling is skipped, failures wait for the next interval, and unloading stops the task. The schedule is intentionally not persisted; automatic import is disabled. Only the latest attempt and last candidate are retained as before. `bm7.experimental_journey_summary` reports candidates from the latest explicitly anchored analysis; trip pairing now rejects non-contiguous timestamps. No automatic journey database, gap timestamp correction, or recorder backfill. APK Lbg;.d ordinary engine event and motion extensions remain the basis for existing event decoding; gap variants are not resolved. Runtime and hardware testing required before use.

## Beta 11 — audit corrections
Replay now honors the requested history count and requires the caller-supplied history to match the complete framed body (not an arbitrary substring). Candidate timestamps use UTC arithmetic. Explicit anchored history analysis persists deduplicated journey candidates across captures and restarts, with bounded capacity and rollback on storage errors; existing beta 10 analyses remain readable. Scheduled acquisition reports transport/cleanup errors and warns for intervals exceeding the nominal ten-record coverage. It remains opt-in, nonpersistent, and does not import automatically. APK Lbg;.d 0189–01e9 and 0338–04a6 reveal conditional power-gap extensions; exact reconstruction is unresolved and still deliberately stops at such records. No recorder backfill or active charging changes.

## Beta 11 completion revision
Adds explicit opt-in persistent scheduling and automatic ordinary-record candidate archive import using an explicit app-equivalent timezone. Defaults remain off. Import refuses mixed frames, conflicts, errors and capacity overflow. No catch-up guarantees or HA recorder writes. The nominal 15-minute interval is below the ten-record 20-minute window, but skipped cycles and connectivity failures can still leave gaps. APK Lbg;.d gap branches expose the raw four-byte seconds field and minute-floor candidate for inspection without claiming the conditional anchor correction or record continuation is resolved. Full gap parity, recovery of older missing records, real cranking/charging and configuration parity remain open.

## Beta 11 packaging and coverage repair
Fixtures now include the actual setup completion hook and assert schedule restoration in the ZIP. The admin-only coverage service reports internal candidate archive gaps; it does not retrieve older missing records or certify timestamps.
