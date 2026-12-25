# Changelog

<!--next-version-placeholder-->

## 1.0.5-rc.5 · Bluetooth reliability candidate

- Wake a waiting live poll on link loss and reject already disconnected clients. Keep existing retry limits and per-entry backoff.
- Keep the original failure when cleanup also fails. Report safe error codes, scanner rank, poll stage and recovery time for each tracker.
- Show connection state and reading age independently in TG2. Hide stale values and expire stalled requests without issuing new reads.
- No migration, tracker programming, protocol change or hardware verification. See [installation](audit/RC5_OPENCODE.md).

## 1.0.5-rc.4 · Development candidate

- Distinguish the latest crank request, response progress and archive decision, including after reload.
- Guard manual and scheduled crank reads for known 6 V and energy storage profiles. Saved records remain accessible.
- Keep active charging disabled. See [offline checks](audit/PHASE_8.md) and [upgrade precautions](audit/RC4_OPENCODE.md).

## 1.0.0 (BM7)
- Added support for BM7 (BM300 Pro) devices
## 1.0.3
- Added support for multiple Bluetooth scanners/gateways. Now the BM6 device is supported by more than one Bluetooth scanner/gateway. The scanner with the best signal strength is automatically selected to connect to the BM6. If you have more than one scanner/gateway, this version is just for you.
## 1.0.2
- Improvement of code especially translation.
## 1.0.1
- Improvement of code especially translation.
## 1.0.0
- First release.