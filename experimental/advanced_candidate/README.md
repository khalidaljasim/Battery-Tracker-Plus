# Experimental Battery Tracker Plus candidate

This directory contains the standalone protocol toolkit, guarded Home Assistant overlay, build tools and regression tests. It is not automatically loaded by Home Assistant. The normal integration remains unchanged.

## Local verification

From this directory, install requirements in a virtual environment and run:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

38 offline tests passed on the local candidate. Advanced packet fixtures are synthetic; only live telemetry vectors have physical hardware evidence.

## Build for controlled validation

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

History capture requires an explicit integer `history_records` from 1 to 51840. For an initial bounded probe use 10. The request count is encoded at offsets 6–8, little-endian, with offsets 3–5 zero in this candidate. This is a static-audit-derived request format, not hardware-validated synchronization. The CLI accepts `--history-records 10`. The service requires `history_records: 10` alongside administrator opt-in. Firmware replay adds a version candidate and retains raw bytes. Replay retains recorded notification offsets; older reports without offsets report unknown timing. Actual version and empty history/cranking responses have been obtained on two trackers; positive history and cranking responses remain unvalidated. No automatic synchronization or active charging tests are enabled.
