# Phase 4 · Cranking and charging record identity

Android build 29, classes.dex hexadecimal item and PC. This extends
[P2-02](EVENT_DEPENDENCIES.md) and the [profile gate](REENROLLMENT.md).

## PATH-ACK · What an acknowledgement changes

* Crank 40ca88 and charge 40c2c0 serialize the supplied object at 000d,
  use mac, test_time, blob and isupload at 0022–004c, then call SQLite
  replace at 006c. The return value is discarded at 006f. Both tables
  constrain (mac,test_time), with no payload digest or record revision.
  The crank timestamp comes from packet seconds and charge from phone
  seconds. These are separate keys even if timestamps coincide.
* Immediate callbacks 1c3978 selectors 0/1 use the captured bean.
  Success at 00af/0094 sets its uploaded flag at 00be/00a3 and writes
  the whole bean at 00c4/00a9. There is no intervening current-row check.
  A callback can write a previously unsaved result if storage recovers.
* Connectivity replay 18e5fc uses 40c924 and 40c17c. Both query
  isupload=0 and deserialize stored beans at 0039/003c. This is an
  in-memory list of earlier values. In 40a360:001d–0031 and
  40a1b8:0018–002c a false BatteryInfoDao.isExist deletes the entire
  address's corresponding test history, including uploaded rows,
  removes one pending item and continues. 40b3f8:002f–0043 also
  returns false on caught lookup failure. Actual deletion still
  depends on a working database. Other addresses have separate keys.
* Service acknowledgement 1c3308 selectors 3/4 checks application
  success at 008d/0058. It marks the captured object, replaces at
  0099/0064, removes from the list at 009c/0067 and advances at
  00bc/0087. A failed local replacement can still leave a pending
  database row after the list advances. Non-success skips that chain.
  See VENDOR_WORKFLOWS.md for the separate transport retry limits.

## Replay and HA comparison

[Offline probe](upload_identity_probe.py) uses the APK schema and opaque
fixture blobs. For each family a later payload replaces the first at
the same key. Delivering the earlier success last restores its payload
with flag 1. Repeating the initial save with flag 0 makes it pending
again. An injected acknowledgement write failure preserves that pending
row. An address purge leaves a peer intact. A subsequent unguarded
replacement can recreate a purged key. These are possible SQLite
interleavings, without evidence that a real callback survived cleanup.

RC3 advanced_toolkit/result_archive.py:101–109,140–149,231–246 uses
nonzero raw crank time and payload hash for identity, otherwise receipt
time and payload hash. Duplicate IDs preserve the existing row. Distinct
payloads sharing an event key can be flagged as conflicts. Preserve
that distinction and per-entry scope. Do not mirror the Android owner
purge or treat phone upload success as a tracker acknowledgement.
No firmware read side effect, repeatability or remote retrieval
(api-22/23) follows from the upload callbacks.

### P9-DISPOSE working notes (pending final cross-check)

40a360:cb–cf and 40a1b8:a5–a9 construct Lvf selectors 3 and 4.
409154:16–19 subscribes then returns. Lbd.onSubscribe 1b2da8:4–18 disposes
on offline detection and returns directly when online. The inspected path
does not retain the disposable in the composites cleared by 40946c:5,19.
1b2c08:9 delegates to the callback before the base success check.
40946c:4c calls closeDb. At 40af58:2–12 only a decrement to zero closes
the handle and the normal return clears the field. Both replace paths
40c2c0 and 40ca88 call getDb at 65. 40ae88:0–17 rechecks a null handle
under a monitor. 40af90:2–12 can reopen when the increment reaches one.
This makes closure alone insufficient to prove late writes impossible.
Check service list ownership and cancellation before final classification.
No late delivery on an actual phone was observed.
