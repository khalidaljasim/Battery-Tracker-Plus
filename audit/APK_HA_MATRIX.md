# Preliminary reconciliation

Area | HA evidence | Assessment and next check
---|---|---
Ordinary history | staged advanced_toolkit/reconcile.py merge_ordinary | Likely incorrect against historical report. Verify and filter before insertion and day aggregation while preserving raw slots.
Telemetry | custom_components/bm7/bm7_connect.py lines 152–158 and 215–249 | AES CBC with zero IV, prefers unacknowledged writes, waits for RealTime, stops notifications and disconnects in nested cleanup. Compare timeout and fallback paths to BleService and Lnf.
Crank and charge archives | experimental/beta14_test_archives/result_archive.patch | Staged only. Confirm per-device migration and positive result retention before integration.
Vendor identity | workflow_register.json api row 0 checkMac | Three recorded calls. Local discovery cannot demonstrate vendor verification. Trace success and rejection before deciding adaptation.

Other dispositions remain provisional in AUDIT_TASKS.json. No APK parity certified.
