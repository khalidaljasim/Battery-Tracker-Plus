# Remaining reference audit and U08 prompt persistence

Original Battery Tracker Plus 1.4.4 DEX files reopened directly. SHA-256 classes.dex 06940009468eb2c9c3c984311a2ad1a2e20b2c6a705062349ae7055e7ed01c38; classes2.dex 82bbdf589e5d2a2e0c384b43d813521b85ca210319391da3892484dc44d238d6; resources.arsc e47c3490b6be29fa9e6d9ea29acd9f09c528dc48e072063bcb5b9bfbd915627c; all match prior audit. Prior native/reference inventory at fa15fe878317dc7a859acbde2cf6fb391645dbe1 is the reference baseline.

## Remaining classes
Re-scanned 2,720 previously unattributed obfuscated classes (10,726 executable methods) for the explicit domain-literal regular expression in remaining_reference_audit.py and directly implemented tracker-namespace interfaces. Zero matching literal occurrences, zero direct application interfaces, zero scan errors. This is a bounded negative result; it cannot exclude indirect behavior, constructed strings, library wrappers or code without literals.

Reviewed method-level inbound/outbound call sites between these classes and seven selected domain anchors (Lbg, Lo7, Llv1, Lnf, Lwg1, Lbo1, Lqg1). Thirteen distinct second-hop candidates:

| Class | Inspected evidence | Disposition |
|---|---|---|
| Ldo1; | c 0x298d24 Calendar range setup and Lco1 Observable | Trip filtering, G14-15 |
| Lhz0; | onViewCreated 0x2636e8, onDestroy 0x2636c0 | Shared view/presenter lifecycle |
| Lib0; | getRoot 0x21838c | Generic view binding |
| Llu1; | onClick 0x2ab474 | Firmware reminder acknowledgement, U08 |
| Lmr0; | b 0x2475a8 calls Llv1.q; onAdaptBefore 0x2475d4 uses AutoSize | Mixed permission/UI callbacks |
| Lp11; | a/m scanner wrappers, k/l/y notification channel wrappers | Android API compatibility |
| Lp7; | execute 0x19b018, a 0x19b06c: ArrayDeque, Lo7 constructor, Lq7.execute | Generic serialized executor; not additional tracker command |
| Lrb0; | onTransitionEnd 0x21875c invokes Lo7.run | Generic transition callback, mixed target class |
| Lsf; | run 0x1c2848 invokes Lbg.m | History processing/upload dispatch, G14-14 and cloud boundary |
| Ltf; | run 0x1c28b4 invokes NetworkUtils.isConnected, Lqd0.k | Network-dependent location callback; G14-12 boundary |
| Ltg0; | b 0x22c3b4 Intel HEX file parser | Already traced firmware boundary U06 |
| Lub0; | d/g/h 0x218d0c/0x218dcc/0x218ce0 | Generic view-transition helpers |
| Lyb0; | c 0x219084 invokes Lo7.run | Generic callback, mixed target class |

Class-level call graph does not prove application ownership: Lo7 and other R8-merged classes contain unrelated code branches. Keep 262 direct-link candidates and 13 selected indirect-reference candidates as separate categories; do not falsely claim all 13 are newly attributed application classes or all 2,720 are SDKs. No new local tracker workflow found in these particular paths.

## U08 first-edit acknowledgement resolved
- Leg.e (0x1c730c) and Lwu1.e (0x2acec0) at 000e–0018 use SPUtils.getInstance().getBoolean("first_tip_edit_parameter", false). At 0019–0021, false leads to AddNo3Activity.r (warning dialog) and returns. True continues to the editing path. Both are explicit in original code units.
- Lp4.onClick (0x1938e4) 0009–0018 writes the same key as true through SPUtils.put and dismisses the dialog; another branch 0019–0020 dismisses without that write. The preference literal is unsuffixed in these traced paths, unlike per-device firmware reminder preference. The stored flag is an app preference, not proof of a physical write or valid curve.
- HA adaptation: keep deliberate review/confirmation for each save/write rather than suppress a safety review merely because an app-wide first-use flag was acknowledged. Local setting and physical write authorization stay separate. Existing D03–D09 and U08 acceptance; no new work package.

## U08 firmware reminder cooldown resolved for traced branch
- Lz4.b (0x1948e4) 0009–000f gets HttpResponse data and casts the non-null result; 0011–0032 gets currentTimeMillis and SPUtils.getLong with a default zero for key built from literal fire_gradle_time_ plus Llv1.h(device identifier). 0033–003b subtracts stored time from current time, compares against const-wide/32 0x19bfcc00 (432,000,000 ms, five days), and bypasses the reminder when elapsed <= that threshold. 003d–0050 dispatches a UI event when the relevant activity exists; 005f–00a7 constructs notification path with original resource IDs 0x7f120128 (Firmware Update) and 0x7f120139 (new-version message).
- Llu1.onClick 0x2ab474 at 0009–0021 and 0022–003a both persist currentTimeMillis under the device-suffixed key and dismiss. Lf4.onClick 0x19256c 014e–0164 has a further same-key timestamp write. This establishes the local five-day suppression policy for this specific vendor response branch, not the full force-update behavior, manufacturer polling schedule or universal eligibility.
- HA: document cooldown as original-app behavior; no vendor requests, reminders for unverified updates, firmware flashing or automatic checks. If a verified local update workflow is later authorized, separate reminder acknowledgement from actual availability and update success. Preserve U06 and U08 boundary.

## Closure and limitations
Original 43 configuration IDs and 18 overlapping G14 work packages unchanged. Both U08 preference details resolved at static source level. Remaining 2,720 unattributed classes were screened but not individually reverse engineered; 13 second-hop candidates are not complete transitive coverage. Hardware offset/time/curve and positive events, firmware compatibility, vendor runtime, unspecified MPG basis and alternate provider semantics remain unresolved. No production integration changes, HA changes, new tracker calls, network activity or regression tests. Bluetooth reliability excluded.
