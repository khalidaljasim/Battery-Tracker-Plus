# RC7 predeployment reconciliation

Candidate `07b57c33abeedd2042fedc5ebe4d1ecbbbaffa2d` contains 72 backend files and
five web assets. The web cache key is `aca88fb0145896d9`. Several commits share
`1.0.5-rc.7+sync.4`. Use the package inventory to distinguish them.

## Startup and session boundaries

The primary Android 1.4.4 evidence is indexed in [EVENT_ROUTES](EVENT_ROUTES.md),
[BLUETOOTH_DEPENDENCIES](BLUETOOTH_DEPENDENCIES.md) and
[PROTOCOL_SPECIFICATION](PROTOCOL_SPECIFICATION.md). The current code assumes
a tracker that already works with HA. It does not provision a tracker.

| Decision | Android | Current HA behaviour and release impact |
|---|---|---|
| Initial connection | 1c1024 sets up FFF4/FFF3, resets state and sends D15501. | A new per-entry session subscribes once and waits for the version response. |
| Setup | 19a258 at 02eb–03fc submits time, requests MTU when possible and uses byte 5 and connectivity for authorization. | HA leaves MTU negotiation to its Bluetooth stack. No clock or account changes or vendor calls. |
| Start history | D15502 status zero enters profile submission. 1c6338 sets p on the ordinary path or schedules an extended follow-up after 500 ms on acceptance. At 19a258 +041e, D15508 tests p before preflight. Chart and trip callers are separate. | HA starts its requested sync after the version reply. HA does not submit a local battery profile to the tracker. Four matching sync traces begin at preflight and cannot establish startup parity. |
| Crank and recovery | D15503 can follow clean history. Lo7.run +0230/+0235 and +04b7/+04bc request D15507 after a parsed waveform or FF. | Both routes request live data. RC7 now waits for a fresh decodable positive-voltage frame. Earlier telemetry, a zero-filled echo, FF, invalid SOC and unrelated notifications cannot satisfy the check. A failure is reported independently. The existing scheduled poll remains the source for HA readings. HA releases the connection after this check. |
| Charging | Three taps and independent D1550403 dispatch. Stage countdown alone proves no result. | The archive and TG2 distinguish a final received during the guided ripple step, a passive receipt and a manual import. Receipt time is local. No assertion about test completion or correlation of a delayed packet to a particular engine operation. |
| Contention | Android history uses a busy flag. | Shared operation lock serializes one tracker. A large transfer or guided test can defer the same bike's poll. The simulated peer continues. No physical throughput guarantee. The [mixed-history fix](RC7_EVENTS.md) eliminates the demonstrated repeated maximum request for a recognized mixed transfer. |

## Decision

Use this candidate for a separately authorized, controlled evaluation on
already provisioned trackers only. Production sign-off and exact APK parity
remain open. No established vendor setup transaction can be assumed to have
succeeded based on a version reply. Changing the clock or saved battery
profile during every read would alter device state. No such change was made.

Verify the actual installed revision and schedule on each entry before
activation. Existing stopped schedules remain stopped. The backend is shared
even when only TG2's three iframe URLs are updated. Preserve matching stores
and configuration with the backup. Older installation prompts point to
different assets. Do not downgrade the component alone.

The next discriminating check is a per-bike trace of version, history count,
crank status, archive outcome, live return and elapsed time against an
independent fresh event. Verify the three charging measurements separately.
Keep empty, failed, missing and positive results distinct. A deployment,
tracker operation or change of saved settings needs separate authorization.

## Final isolated checks

At 07b57c3 all 51 repository tests, 18 simulated polling tests, 10 Node tests
and 47 packaged integration tests in each HA environment passed. All four
upgrade rehearsals from RC7 and sync.2 preserved tested sensor IDs. The
disconnect exception in the log is the deliberate lost-link fixture. Chromium
exercised all eight actions and verified the guided label and warm cache.
The full-size simulation and both 100-cycle runs passed. The pinned DEX
checks covered six commands, 17 call sites, 72 dispatch combinations, four
history decisions, three charge statuses and 21 countdown values. Verified
both ZIP files and the inventory against SHA-256. No GitHub CI or hardware
credit. Physical checks remain 0/10.
