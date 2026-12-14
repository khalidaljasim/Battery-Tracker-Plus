# Antigravity Battery Tracker Plus (experimental)

The integration retains the upstream bm7 domain. Discovery includes Battery Tracker+; the manual scan compares names case-insensitively. New configurations default to device-reported SoC and 300-second polling (also applies to new BM7 entries; existing entries unchanged).

## Protocol
The supplied APK audit reports FFF0 service, FFF3 write, FFF4 notifications and the same AES-128-CBC key as upstream. The upstream zero-filled D15507 telemetry request is the only request sent by the polling path. Notifications are subscribed before requesting telemetry. Writes use the advertised characteristic properties, preferring write without response. The response wait is bounded and alternate scanners are tried.

Telemetry: D15507 header, byte 3 temperature sign, byte 4 temperature magnitude, byte 5 status, byte 6 SoC, bytes 7–8 big-endian centivolts. Only single-block telemetry is accepted in this initial implementation.

## TG3 validation
- Back up affected HA configuration; deploy only this branch to TG3, not TG1 or TG2.
- Verify the two actual advertisements and GATT properties.
- Compare fresh voltage, temperature and device SoC against the original app.
- Verify two-device polling, proxy fallback, out-of-range behavior and recovery.
- Check existing BM7 devices for regressions where available.
- No configuration writes, clock synchronization, firmware updates or lock/unlock operations.
- Historical data, cranking, charging tests and trip reconstruction are future work, not supported features of this change.
- Do not publish personal device addresses, proprietary APK or disassembly.

Hardware support is not yet validated. Do not tag a stable release or merge until the integration tests and live validation pass.
