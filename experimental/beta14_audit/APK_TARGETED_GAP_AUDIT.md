# Beta 14 — targeted APK audit closure

Source: original Battery Tracker Plus 1.4.4 (version code 29), split APK supplied by user. Read-only DEX inspection; no server requests, hardware operations or HA changes. Base integration and TG2 commit: `70e55ab1e8ff240e92540c44c939527c38e6d3a0`.

Verified SHA-256:
- classes.dex: 06940009468eb2c9c3c984311a2ad1a2e20b2c6a705062349ae7055e7ed01c38
- classes2.dex: 82bbdf589e5d2a2e0c384b43d813521b85ca210319391da3892484dc44d238d6
- resources.arsc: e47c3490b6be29fa9e6d9ea29acd9f09c528dc48e072063bcb5b9bfbd915627c

Offsets below are DEX code-item offsets and 16-bit instruction positions. This supplements, not replaces, the existing 43-item audit.

## U05 Parking — picker bounds and presets resolved
- Ld5;.m() 0x195808, 002a–007a: eight second-valued presets 1800, 2700, 3600, 7200, 10800, 14400, 21600, 28800; first selected by default.
- Lf5;.m() 0x195a5c, 000a–0068: hour loop 0 through 23 and minute loop 0 through 59; zero-padded strings.
- Lh5;.onClick 0x195c28, 0010–0052: selected preset seconds or hours*3600 + minutes*60.
- Lqg1;.a 0x2865c4, 0000–0010: reject below 600 seconds; 0011–0043: app uploads the parking clock and computes an absolute deadline. Lvg1;.b 0x288188 handles the server response, ParkBean clock fields and Android exact alarm/cancel.
- Beta14: presets 30/45/60/120/180/240/360/480 minutes; custom 10–1439 min. Preserve persisted existing HA timers (including already-saved 1440-minute HA-extension timers); do not invalidate them on upgrade. Expose deliberate start/cancel/replace, keep preview and confirmation. Local HA notification/timer remains an adaptation; do not require cloud access.

## G03/T06 Fuel — original cost formulas traced; convention not defined
- Llv1;.g 0x2afc30, 0026–0068: adjacent GPS point great-circle distance with radius 6371 (km), sum; 006d–0081 formats two decimals.
- Lbg;.k 0x1c5f70, 0058–005f reads avgFuel and fuelPrice; 0102–012a computes mileage, formats one decimal and stores it; 013d–0173 reads unit_oil, checks nonzero inputs, computes L/100KM = distance*price*consumption/100; MPG = distance/consumption*price. Lbg;.d 0x1c4378, 0577–057e and 0717–076e repeats the same formulas when generating trips from history. The distance operand comes directly from the km-valued GPS result, not converted miles. No gallon convention conversion in those branches.
- TripLogActivity.onClick 0x41d7e8, 0042–005e stores unit_oil 0 or 1, not a rate conversion. Existing saved trip amounts should not be reinterpreted.
- Beta14: keep explicit US or Imperial gallon and correct conversions already present in HA; require explicit rate-basis confirmation when units/currency change. Do not replicate the APK's apparent dimensional mismatch. Test both conventions and missing distance/rates. BHD is an optional separately documented HA extension, not APK parity.

## N08/G06/G07 GPS and maps — source and active provider identified
- Lqd0;.k 0x21c4e8, 0004–000e checks Android fine location permission; 0035–007b uses Android LocationManager and requests GPS updates at 3000 ms, zero minimum distance, in the traced provider branch. Runtime cadence is not guaranteed.
- BleService.d 0x408e48 checks device-suffixed gps_switch. BleService.onLocationChanged 0x4095cc, 0000–004f rejects null/zero coordinates, creates GPSBean with current epoch seconds, coordinates, device MAC list and integer speed derived from phone m/s * 3.6; persists via GSPDao.replace. Lbg;.k 0x1c5f70, 00b0–0136 checks gps_switch, queries device/time-filtered GPS records, derives trip endpoints/distance and stores GPS JSON.
- SuperSeekFragment.onMapReady 0x41bbf4 and onViewCreated 0x41be10 use Google Maps MapView. SuperSeekFragment.q 0x41be60 builds markers from coordinates and adjusts camera bounds. onClick 0x41b930, 0050–00dc handles lock hint/selection; 00dd–0105 writes map preference 2 and emits event 34. Lug1;.onClick 0x287650, 0253–028a opens Google Maps navigation for parking coordinates.
- Amap icon and a getAmapList model helper exist, but no com/amap API types were located in either DEX. No complete alternate provider enum is established. Do not infer support from the icon.
- Beta14: use explicitly authorized per-bike external HA location sources; store timestamped coordinates with attribution; no route reconstruction from battery BLE data alone, no assumed phone-to-bike association, no automatic tracking activation. Native HA map and optional route view, not an invented APK provider enum. Keep GPS unavailable when no trusted source exists. Cloud services not reproduced.

## U06 Firmware — maintenance flow traced, live compatibility unresolved
- BleService.onMsgEvent 0x40967c, 035d, and Luu1;.c 0x2ac124, 0056 call ApiStores.checkUpgrade. Lne;.subscribe 0x1b81a8 reads UpgradeBean.url and fileType. UpgradeSingleActivity.d 0x41eb34 checks connection and HEX branch, references SmartBattery-V1.7.hex and SmartBattery-V1.8.hex; enables local selection only for existing files.
- UpgradeSingleActivity.u 0x41ed9c, 0000–0063 checks connection and delegates actual update to Lnf;.e 0x1c24c4. Ltg0;.b 0x22c3b4 parses Intel HEX and initiates erase; Lw1;.run 0x18c34c shows erase, program and verification sequence. Lnf;.onCharacteristicRead 0x1c205c, 007c–00e5 handles verify/end and completion/error callbacks. The APK has an actual BLE flash path, not just a UI placeholder.
- AddNo3Activity.l 0x4180d0, 0028–0038 compares getFirmwareVersionFloat to 1.7 for advanced battery profile layout; that UI check is not an authoritative hardware compatibility matrix.
- No tracker firmware HEX image is present in base.apk. Server response, target hardware compatibility, authenticated firmware provenance, rollback/recovery and successful independent flashing are not established. Do not build an enabled flashing action from this static evidence. Beta14 can expose observed firmware status and documented unsupported update state; a dedicated offline protocol and firmware safety audit is needed for any future implementation.

## D08 physical SOC curve readback — local storage confirmed, device readback not established
- BatteryInfo.getList 0x4122f0 reads local socVoltages JSON or defaults. setSocVoltages 0x41279c sets that local field and calls setLeastSocVoltage. AddNo3Activity.onClick 0x418a4c, 00d6 saves the field. BatteryInfoDao stores and restores it. Lbg;.l 0x1c6338 obtains BatteryInfo via DAO and getList, then writes profile/curve packets. Lqf;.accept 0x1c2680, 0036–004b dispatches the follow-up write.
- BleService.c 0x408f8c calculates expected profile from the local record; not a physical readback. Let1;.onMsgEvent 0x2a6768, 0091–0095; Lre;.onMsgEvent 0x1b9f0c, 00a0–00a4; Lve;.onMsgEvent 0x1bd148, 0119–011d copy local curve fields. Luf;.onLocationChanged 0x1c2924, 00be–00ce serializes local getList to a cloud request; not evidence of device readback.
- Retain separate saved, observed advertised profile, and applied-unverified states. Full curve readback command not found in traced paths; absence across all firmware is not proven. Do not invent it or treat an advertisement as proof of applied curve. Preserve guarded writes and no automatic writes.

## Closure and scope
All five open audit topics have now been revisited directly. Parking bounds/presets and fuel formulas resolved; GPS source/active map and firmware maintenance architecture established; alternate map enumeration, gallon convention, signed/compatible firmware and full curve readback remain unestablished. Historical anchors, positive crank/charge and journey evidence still need physical validation. No changes to Beta13 source, TG2, Bluetooth transport or HA. No regression execution or hardware claims. This is the targeted static evidence and development boundary, not full APK runtime parity.
