# APK 1.4.4 replication refinement — local Beta 13

Original APK reopened: `Battery-Tracker-Plus_1.4.4_apkcube.apks`, base.apk/classes.dex SHA-256 `06940009468eb2c9c3c984311a2ad1a2e20b2c6a705062349ae7055e7ed01c38`. This is source analysis, not a test of the integration. The previous Beta 13 source is preserved separately.

## Direct source evidence
- `Lbg;.h(IJ)V` code item `0x1c5b84`, units `001c–00a3`: 79 traced instruction starts matched original DEX.
- `Lo7;.run()V` code item `0x19a258`, units `0273–02c6`: 41 traced instruction starts matched original DEX.
- `Lo7;.run()V` code item `0x19a258`, units `0552–055e`: 7 traced instruction starts matched original DEX.
- `BatteryInfo.getList` code item `0x4122f0`, units `0000–002e`: 24 traced instruction starts matched original DEX.
- `BatteryInfo.setBatteryVolt` code item `0x4123fc`, units `0000–000f`: 9 traced instruction starts matched original DEX.
- `Lcom/dc/bm7_tracker/db/dao/BatteryInfoDao;.getContentValues` code item `0x40b01c`, units `007c–00a5`: 20 traced instruction starts matched original DEX.
- `Lcom/dc/bm7_tracker/db/dao/BatteryInfoDao;.getBatteryInfo` code item `0x40b5c8`, units `0094–00c5`: 24 traced instruction starts matched original DEX.
- `Lcom/dc/bm7_tracker/mvp/model/BatteryInfo;.setLeastSocVoltage(Ljava/lang/String;)V` code item `0x412504`, units `0000–002c`: 23 traced instruction starts matched original DEX.
- `Lo7;.run()V` code item `0x19a258`, units `03fe–0438`: 27 traced instruction starts matched original DEX.
- `Lbg;.d(Ljava/lang/String;J)V` code item `0x1c4378`, units `0189–01e4`: 49 traced instruction starts matched original DEX.

## Implemented behaviors
- `apk_history.py`: replicate original day-range planning, local-minute alignment, parser-reference calculation and independent END handling. The app's header is used as a progress denominator, not a strict count for completion. Raw offset preview accepts either plausible body length within the bounded endpoint, decodes existing supported flags, and exposes only candidate timestamps and journeys; never imports. The original app discards FEFEFE-bearing notifications; HA refuses ambiguous empty-marker evidence instead of silently discarding potentially mixed data. HA does not reproduce the APK's anomalous empty/future range fallback or unrestricted large live acquisition. Current ordinary guard remains intact. Prior raw diagnostic needs a real complete response to resolve count/order; header-only capture cannot prove that.
- `app_profile.py`: mirror local per-tracker BatteryInfo settings, default curves, voltage-change reset, last stored SOC threshold and configuration payload preview. Numeric branches are retained without invented chemistry names. App DAO stores socVoltages and reloads them from local storage. No dedicated curve readback established in APK. HA stores these settings separately from existing HA entry settings and writes; fresh advertisement can only corroborate the profile byte. Saved advertisement is not a write precondition. Profile and curve remain explicitly unverified on-device.
- New admin-only actions `experimental_app_range_plan`, `experimental_app_offset_preview`, `experimental_app_profile_status`, `experimental_app_profile_settings`. Local configuration preview is default; explicit commit persists only local settings, never sends a tracker command. Existing storage, legacy entities and schedules are preserved in source.

## Limits
No APK behavior was invented for firmware responses or full curve readback. Physical offset semantics, timestamp/order/cadence, positive crank/charge and event-gap evidence still need hardware validation; no firmware, clock, configuration, erase or unlock operations were performed. Android cloud and location behavior remain outside HA scope. No integration test, compile/import check, upload, GitHub edit, HA deployment or restart. Unpublished, untested Beta 13 revision; not a verified functional release.
