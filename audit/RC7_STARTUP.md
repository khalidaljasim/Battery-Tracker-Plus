# RC7 startup review

[RC7 authorization](RC7_AUTHORIZATION.md) · Superseded. Do not install 710e42e. Profile review now stays local without a supported authorization provider.

Offline candidate `710e42e3a792a4f654e59147f2f8d5866f3e7592` pairs 73 backend files with five TG2 files at `eb83e38db41bd1ea`. The version string is shared with earlier candidates. Publication and installation remain on hold. This updates the startup rows of [the earlier comparison](RC7_RECONCILIATION.md).

## Decision by operation

| Android evidence | HA adaptation | Limit and acceptance check |
|---|---|---|
| [Version and time](PROTOCOL_SPECIFICATION.md), 19a258 +02c8–035b, 2afbf8 | One reviewed operation subscribes, requires a version reply and sends D15509 with HA Unix seconds once. Clock-only ends here. Normal reads leave time alone. | Verify HA time first. Changing the clock could move future event timestamps. No clock readback. BLE stack owns MTU negotiation. Android's 100 ms wait does not verify delivery. |
| [Connected checkMac](VENDOR_WORKFLOWS.md#checkmac-api-0), 19a258 +03a1–03fc, 1c3804 and 1c37c4 | No vendor account request or tracker lock/unlock. Only a new D15502 with byte 3 zero during setup permits profile submission. A denial takes precedence. HA waits up to five seconds by design. | The APK can send an authorization command. HA has no verified equivalent. There is no evidence the clock alone elicits this reply. A timeout leaves the clock potentially changed and the profile withheld. A received status does not prove account ownership. |
| [Profile and history](EVENT_ROUTES.md), 19a258 +043a–046d, 1c6338, 1c2680 | Rebuild the approved saved profile using the existing APK encoder. One ordinary submission or two custom segments separated by 500 ms after the first accepted write. Only D15508 during or after the final submission releases same-link preflight, conditional history, crank and return to live. | The reply has no success check in this dispatch branch. Delayed packets have no transaction identifier. An interrupted custom write may be partial. No readback of the applied curve. A wrong voltage or curve could affect readings. Never retry a setup automatically. |
| [Cranking and charging](RC7_EVENTS.md) | Existing manual and scheduled sync continue without provisioning. Guided charging still requires three operator steps. | A successful battery poll provides no proof of a retained crank or charging result. No evidence of a generic historical charging download. |

## Operator controls and recovery

TG2 exposes **Tracker setup** in advanced controls. The administrator reviews one bike and one operation. Selecting profile shows the voltage, application, chemistry and applicable custom points. Cancel before confirmation sends no Bluetooth traffic. The service binds a single-use 90-second review to the entry, user, mode and profile digest. Reload invalidates approval. There is no arbitrary packet field. The last attempt is saved separately from the local profile. An interrupted attempt remains unverified. Restoring HA cannot reverse a tracker setting.

## Offline evidence and release gate

The six setup regressions in tests/test_rc7_startup.py cover time encoding, single use, owner, expiry, changed profile, pre-clock and denied replies, both profile forms, rejection and an early response. The positive authorization response is injected by a test double. Component coverage includes administrator access and replay. Chromium exercised cancellation and a missing authorization response across the nine-action interface, then checked warm-cache isolation. Existing DEX operand, Bluetooth dependency, event dispatch and sync comparisons passed. The dual-entry and full-size synthetic cycles passed.

Next obtain vendor-supported authorization documentation or an independently recorded, redacted sequence identifying the source and timing of D15502 for each tracker. Establish whether it occurs without an Android authorization write. If an account decision is required, keep provisioning in the official app pending a supported integration. Then independently compare each bike's history count, fresh crank waveform, return to live and charging final values with timestamps. No claim of device success, causation for the earlier empty archives, or deployment readiness.

## Package verification

HA 2025.1.4 and 2026.12.2 each passed 48 component tests and isolated upgrades from RC7 and sync.2. Repository tests passed 57/57, simulated polling 18/18 and Node 10/10. Hardware checks remain 0/10. The legacy downgrade rehearsal reproduced loss of stored fields. Recovery must restore matching code, configuration and storage together. A backup cannot undo an external clock or profile change.
