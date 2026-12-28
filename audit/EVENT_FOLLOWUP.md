# Android 1.4.4 event follow-up against RC6

Scope is the pinned Android build 29 and the offline integration. The user's
phone screenshots establish displayed records only. They cannot establish
an iOS request sequence, read order or the physical tracker's retention policy.

## A · Request and memory checks

1. Timing. The [send trace](EVENT_ROUTES.md) shows a 50 ms delay and conditional
   waits for traffic, not a guarantee that the intended reply arrived.
   A crank FF and a timeout are different outcomes.
2. Prerequisites. Five direct writes of Lbg.f in the indexed code select
   mode 1 (constructor 1c1e40, 19a258, 1c5754, 4250d4, 4252fc).
   No direct mode 2 writer surfaced. The four p stores are at 19a258+468,
   1c2680+3d, 1c6338+de and 40967c+b1. Keep the conditional synchronization
   and history branches in EVENT_ROUTES. No justification for copying setup writes.
3. Consumption. The sender probe resolves 77 selected references across the
   two DEX inputs using saved code boundaries. Direct GATT writes occur at
   1c19b0+71 and upgrade 1c1b74+32. CMD_START_DATA loads at 1c5f70+1d3.
   Neither completed crank nor FF shows an explicit erase or record acknowledgement.
   CMD_REAL_DATA resumes live traffic. CMD_HISTORY_END has no direct static
   object load in this lookup. Commands can also be assembled dynamically.
4. Passive delivery. [Routing](EVENT_REVIEW.md) can process a matching
   notification without a page open. It cannot show whether firmware emits it
   unsolicited. Android can request later without checking for a connection
   at engine start. Receiving a fresh BLE reply still needs a working session.
5. Version. All 19 direct VersionBean.getVersion calls and four Lre.j reads
   are pinned. Cache, metadata (1c2924+30c), [display](REENROLLMENT.md)
   and upgrade decisions include version use. No direct version-specific
   crank selector or alternate charging download emerged. Preserve the 2.2
   presentation distinction and keep physical firmware effects open.
6. Memory. The 51,840 cap concerns ordinary history. No event queue depth,
   erase-on-read rule or guarantee of later retrieval follows. Phone queries
   select a saved record by address and test time even after a later empty reply.

## B · Other possible sources

7. Background. Manifest BleService has stopWithTask false and foreground type
   24. 4090e0 allocates subscriptions and callbacks. 408e34 returns no binder.
   409370 restores saved entries and registers the receiver. 409f3c selects
   foreground handling by SDK with failure handling. 408ec4 checks permissions,
   staggers saved addresses by two seconds and delegates the start result.
   40a000 gates scan subscription on adapter, permissions and existing work,
   initially immediate then every 12 seconds. This is a scan opportunity.
   409198 uses direct LE connection with an eight-second watchdog. 409154
   retries an observable three times, insufficient to infer three crank reads.
   40946c clears subscriptions, receiver, connections and foreground state.
   Leaving the screen and force-stopping Android have different effects.
8. Native. Reused [JNI review](NATIVE_BINDINGS.md). No literal event command
   prefixes D15503/D15504, CMD_START_DATA, CrankVoltBean, ChargeBean or
   BluetoothGatt strings matched the six libraries. This weak negative check
   cannot rule out indirect or binary behavior.
9. Remote. [api-22 and api-23](PHASE_3.md) declare last-result endpoints.
   No established consumer ties them to the observed local detail pages.
   A declaration alone does not establish cloud retrieval.
10. Charging. The three loads at 293664, 293968 and 293c38 (+f each) are
    user stages. [Timer cancellation and late final](EVENT_REVIEW.md) are
    independent. Closing the page can stop progression while an incoming
    final response can still reach persistence.
11. Firmware. Base and eight splits contain eleven assets/raw files including
    barcode models, serialized region data and audio. DebugProbesKt.bin has
    JVM class magic. No identifiable bundled tracker image in these checks.
    VersionDao holder 410490 and accessor 4106b0 share an instance.
    4104c8 deletes by address and 410544 clears the version table. 4106cc
    reads address, version, flag and product type. 4105b4 replaces metadata
    with failure handling. This cache cannot establish event retention.

## C · APK-12 offline comparison

Run event_comparison_probe.py with the private files root. Reconstructed
Android uses the DEX parser and in-memory SQLite with simulated prerequisites.
RC6 uses its actual manager and capture code with simulated BLE and storage.
Each bracket denotes one HA connection context. History returns empty.

| Case | Android after eligible preflight | RC6 observed requests | HA records |
|---|---|---|---|
| Both options on, FF | crank then live | [D15505] [D15503] | 0 |
| Both on, complete | crank then live | [D15505] [D15503] | 1 |
| Alerts off, scheduled reads opted in | crank eligible | [D15505] | 0 |
| Manual with alerts off | same parser reference | [D15503] | 1 |

The positive synthetic record agrees on 9 V, 300 ms, status 1, two samples
and timestamp conversion. No physical timestamp validation. RC6 refuses
all three active charging stages before connection. Existing final-frame
import remains separate. Separate connections and the notification gate
are confirmed differences. Neither explains a specific physical FF by itself.

Next evidence for the manual case is a time-ordered, same-device trace
of an existing HA attempt and corresponding app acquisition, separating
cached display, request, FF, incomplete frames and actual new archive rows.
Do not retry to establish consumption. A first read could change the evidence.
No radio operations, configuration changes or releases in this review.
