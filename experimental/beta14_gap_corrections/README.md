# Beta 14 — staged gap corrections, iteration 1

Baseline branch feature/antigravity-support, commit fa15fe878317dc7a859acbde2cf6fb391645dbe1. Apply only to a disposable copy of experimental/beta13_consolidated, retaining the already-corrected manifest dependencies. Original six source blob hashes were checked against GitHub. This patch is not a complete Beta14 release, has no version bump, and must not be deployed on its own.

Changes:
- G14-18: correct daily status candidate (0 normal, 1 low, 2 charging), leave raw codes and notification scheduling unchanged. Expose raw motion words and consistent APK max/min candidates in offline telemetry and live diagnostic attributes. Preserve existing live sensor state semantics, IDs, disabled default and recorder statistics. No BLE transport changes.
- G14-03: apply traced binary32/binary64 arithmetic to loaded/unloaded charging and cranking presentation. Preserve raw measured voltage, existing response keys and unsupported 6V assessment boundary.
- G14-03: retain packed cranking sample words and separately expose APK-style first-zero-removed curve candidate. Keep existing nonzero display curve field for backward compatibility; no physical zero interpretation. Status labels, archives and guided UI not completed by this patch.

Validation: 25 isolated pytest cases passed on Python 3.13 in 0.20s (28,812 gauge input comparisons inside four parameterized tests). Syntax/static wiring check for HA-specific files, not a live HA import or coordinator test. The arithmetic oracle is a separate source-derived model, not Android runtime execution. No full legacy regression suite, HA runtime, hardware or browser validation. No actual tracker operations, notifications, configuration changes, HA reload/restart or Bluetooth reliability investigation.

Reproduce: copy pinned consolidated tree; verify BASELINE_HASHES.json; from its root run `git apply --check /path/to/gap_corrections.patch` then `git apply /path/to/gap_corrections.patch`. Copy test_gap_corrections.py to validation/test_gap_corrections.py and run `python -m pytest -q validation/test_gap_corrections.py` with pytest and cryptography available. The test uses isolated module imports; do not run on a live HA interpreter or alongside a suite that requires actual bm7 package initialization. Validate with the existing full suite before combining changes. No installation approval requested.

Remaining: all other G14 work packages, G14-03 archives/status/guided GUI, G14-18 live HA and legacy compatibility validation, 43-item outstanding saves/localization and hardware-dependent prerequisites. This closes specific source defects at isolated patch level only, not all gaps.
