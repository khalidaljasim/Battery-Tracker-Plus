# RC7 authorization decision

[RC7 sync.6](RC7_RECONNECT.md) · The current candidate supports scoped reconnect. See the nine examples and simulated accepted, empty and refused runs. No physical authorization has been demonstrated.

[RC7 sync.5](RC7_VENDOR_CLIENT.md) · The new optional client binding supersedes the old internal approval callback. Without an external provider profile setup stays local.

[RC7 supported diagnostics](RC7_DIAGNOSTICS.md) · Use HA diagnostics for saved replies. The direct file approach below is superseded for this installation.

The supplied installation report identifies sync.4 on both entries. The earlier 710e42e candidate accepted an unrequested status after a clock write. Do not use it for profile setup.

## Enrollment and saved bikes

Android 1.4.4 build 29 calls the same vendor method in two contexts. The three sites below resolve to method 25124 in classes.dex. The vendor web check and the tracker's Bluetooth status D15502 are separate events.

| Trigger | Predicate and path | Decision |
|---|---|---|
| Tap a scanned device | 193e58:0021 checks local existence. A duplicate returns at 0031. A new address can reach checkMac at 0042. | The add callback 1948e4:00af–00b9 rejects the literal valid string `0`. |
| Enter a serial number | 41986c:0070 checks local existence. A duplicate returns at 0080. A new address can reach checkMac at 0090. | Same add callback. See [error handling](VENDOR_WORKFLOWS.md#checkmac-api-0). |
| Reconnect a saved bike | The service restores saved devices at 409370:000a–0012. Lrx.h 1f7a44:0021–0025 adds eligible addresses to Lrx.c. 408ec4:002d–004d schedules tag 9, which calls BleService.b at 19a258:00d1. The scan route also takes the **existing** address branch at 194118:0083 to 0094 and can reach the same connector at 018b. | After successful setup, 1c1024:03aa–03ad requests the version. With normal dispatch, D15501 enters 19a258:02d3. After version storage at 037b, both flag paths reach the network check at 03bb. Online execution can call checkMac at 03d6. The callback 1c3804 tests application code zero, independently of the enrollment field. |

This establishes a reachable saved-device path without an Add Device action. It cannot establish how often it executes on a phone, iOS behavior, or a firmware requirement. BleService.onBind (408e34) returns null, so that service exposes no Binder handoff for HA. The startup callback can attempt to change tracker lock state. Firmware enforcement remains unverified. An enrollment success, a version flag or an unsolicited status cannot stand in for a supported authorization provider.

## What the Android code establishes

The offline [branch probe](rc7_authorization_probe.py) checks the hash-pinned Android 1.4.4 classes.dex. It reads control flow and symbolic field references only. The [connected check](VENDOR_WORKFLOWS.md#checkmac-api-0) precedes one synchronization path. Its network decision is separate from the earlier version flag check. One path can request an unlock before a later refusal requests a lock. A positive status alone cannot prove which transaction completed.

| Question | Verified scope |
|---|---|
| Does a clock response enter the authorization branch? | No. With the three incoming transfer flags clear, 19a258 dispatches D15509 elsewhere. It dispatches D15502 to a separate status check. Only zero out of 256 possible status bytes enters profile submission. The phone code cannot prove what a tracker emits unsolicited. |
| Can authorization affect startup sync? | Yes. On this path the profile response must meet the continuation flag check before history starts. A missing authorization reply cannot advance this chain. |
| Is there a second authorization test before crank or charging? | No separate check in the examined handlers. 1c5f70 checks suppression and trip state. 297464 checks the connection object and readiness before the guided page. The three sends follow taps. Device firmware can impose further conditions. |
| Was the reported empty result a timeout? | Both supplied RC4 sanitized diagnostic snapshots record a matching header, one frame and no_data_candidate. The capture parser assigns that crank result on byte 3 equal to FF. Neither report supplies the raw session sequence. This rules out silence on those attempts only. It does not establish retention, deletion, lock state or the cause of the empty header. |

## HA behavior and checks

Without a supported vendor authorization provider, profile review is local and apply fails before Bluetooth or clock changes. A separate confirmed clock-only operation remains available. Normal sync and guided charging do not depend on setup. The dashboard and diagnostics separate the cached version flag from a session observation. Neither value grants permission. Offline simulated authorization covered success, refusal, missing reply, stale status and revocation between segments. No live account, radio, lock or unlock operations were performed.

Repository 61/61, simulated polling 18/18, Node 10/10 and packaged component 49/49 each on HA 2025.1.4 and 2026.12.2. Browser interactions and warm-cache isolation passed. Hardware 0/10. Legacy 155/176 and static 52.621% unchanged across all six categories.

## Paired authorization tests

The [offline DEX probe](rc7_authorization_probe.py) checks the refusal path against the saved Android resources. In 1c3804 the zero path returns at 0019. The nonzero path passes CMD_LOCK to the Bluetooth sender and loads device_notify and device_error_s at 002a and 003f. The latter is an anti-piracy warning. This establishes the Android action and message. It cannot establish successful delivery, lock duration, affected operations or recovery.

The [two-entry tests](../tests/test_rc7_startup.py) run the RC7 manager, setup, notification, archive and schedule code with synthetic transport and a simulated provider. Run with `python -B -m unittest discover -s tests -p test_rc7_startup.py`. The GitHub workflow discovers them without an APK.

| Controlled input | Observed offline |
|---|---|
| Early zero status, delayed provider refusal, simultaneous approval on the peer. Swap roles and cover both version flags. | The pending entry waits, then closes without profile, history or crank. The peer archives one synthetic event and receives live telemetry. Both release their connections and operation locks. |
| Same empty or positive crank reply with and without approved setup, for each flag | Both paths classify the supplied reply identically. Empty yields no archive, positive yields one record. Both receive live telemetry. |

The test holds the reply constant by design. Whether authorization changes the reply on real hardware is still open. There is no vendor client, lock command or network call in these fixtures. They neither install a provider nor assert that a status arriving during a request belongs to that request.

## Next evidence

The supplied sync.4 report already replayed both retained records. Use [fresh per-entry diagnostics](RC7_DIAGNOSTICS.md) for the next observation. Repeating the saved replay cannot identify a new session.

The decisive comparison requires a fresh recorded start, HA first with the vendor app closed, and a time-matched official-app observation. Log the preflight count, crank response, archive and live return. A later phone result can be cached. A confirmed authorization dependency requires evidence of how the same tracker handles equivalent retained events with and without the supported vendor transaction. Do not infer this from an old screen or a synthetic response.
