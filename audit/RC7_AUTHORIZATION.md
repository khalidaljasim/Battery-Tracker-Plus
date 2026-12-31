# RC7 authorization decision

[RC7 supported diagnostics](RC7_DIAGNOSTICS.md) · Use HA diagnostics for saved replies. The direct file approach below is superseded for this installation.

Source `fcab35354cc93fda578432cf6670c53afc2c03f5` and TG2 `95074d22d9912ec9` supersede 710e42e. Hold publication and installation. The earlier candidate accepted an unrequested status after a clock write. Do not use it for profile setup.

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

## Next evidence

Use [the read-only checker](rc7_saved_reply_check.py) from this repository against existing copies of each bike's HA advanced store. Run from a Python environment with the component dependencies using `python -B audit/rc7_saved_reply_check.py <one-store-copy>`. It replays saved frames and outputs fixed labels only. A version flag is a branch input, never a lock verdict. The records can come from different sessions.

The decisive comparison requires a fresh recorded start, HA first with the vendor app closed, and a time-matched official-app observation. Log the preflight count, crank response, archive and live return. A later phone result can be cached. A confirmed authorization dependency requires evidence of how the same tracker handles equivalent retained events with and without the supported vendor transaction. Do not infer this from an old screen or a synthetic response.
