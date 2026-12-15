# Battery Tracker Plus — experimental Beta 12

Version: `1.0.4-beta.12`. Experimental overlay only; the normal integration and production branch are unchanged.

## Changes since the installed Beta 11

- Read-only, bounded nominal history gap planning, with retention and offset limits. No automatic recovery, import or recorder backfill.
- Recomputed persistent journey candidates, including unresolved discontinuity barriers and stale candidate correction.
- Six disabled-by-default local archive/acquisition diagnostics and registry-resolved grouped dashboard previews. No automatic dashboard or entity changes.
- Matching packaged manifest and runtime VERSION constant, verified on the actual full-checkout ZIP.

Both test suites passed on the pinned source below: 17 core and 164 experimental tests. ZIP compile, manifest, runtime version, integrity and checksum validated. This is a hardware-validation candidate, not a stable release or proof of full APK parity.

## Pinned package

- Source commit: `fbfd6c1cdd8cc079c28fc864e65a129eef2055d0`
- [CI artifact](https://github.com/khalidaljasim/Battery-Tracker-Plus/actions/runs/49470833980/artifacts/16847241431) (retained 30 days)
- Inner `bm7.zip` SHA-256: `e915f0a3d23fb5e2b90d6c26d2c1f9a9e440316fae1165b71c55390a058aee0b`
- Workflows: core 49470833984; experimental 49470833980.

The artifact contains bm7.zip, COMMIT.txt and SHA256SUMS.txt. Later documentation-only commits do not change the packaged code. Do not substitute an unverified branch-head archive.

## Local verification

From this directory in a disposable checkout:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python build_candidate.py ../.. /path/to/new/bm7.zip
```

The builder copies the base integration, applies the guarded experimental overlay, compiles and validates the ZIP. It does not install anything. Independently run the core suite from the repository root using its CI instructions.

## Controlled validation

Keep the existing installation until separately authorized. Back up integration files and persistent data. If activation of changed Python modules without a Core restart cannot be proven via a supported method, stage the package outside the active directory; do not restart, manipulate cached Python modules or claim activation. Verify live version and new diagnostic behavior before hardware tests.

Honda CBR600RR first: bounded ordinary/nonzero-offset history captures, comparison of overlap and ordering, preview-only backfill/reconciliation, read-only crank retrieval, profile evidence, normal polling and connection cleanup. No automatic scheduling/import, tracker configuration writes or active charging tests. Ducati remains on normal monitoring. TG2 changes require confirmed active sensors and an authorized layout-preserving edit.

Actual offset, clock/cadence, positive cranking, charging, profile/curve readback and long-term reliability still require evidence. See [the single milestone checklist](BETA11_CHECKLIST.md) for the history and remaining gates.
