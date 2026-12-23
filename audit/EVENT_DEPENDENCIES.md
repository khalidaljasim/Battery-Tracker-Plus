# Phase 2 · Where cranking and charging results come from

[Page identity and timing](EVENT_PAGES.md) covers initial fallback, restored positions, retained beans and late callbacks.

[Profile gate](REENROLLMENT.md) qualifies the positive save path below. Missing BatteryInfo can abort both Android saves before DAO replacement. No missing profile was observed on hardware.

Android 1.4.4 build 29. Hex classes.dex code item and PC. RC3 source at
089a76f. This review extends [Phase 1](BLUETOOTH_DEPENDENCIES.md) and
[storage](STORAGE.md). The installed HA backend and iOS internals are unknown.

## P2-01 · Last result on Android

The screen can show an event while disconnected. This is distinct from
the connection required to receive a new response.

| Path | Crank | Charge |
|---|---|---|
| Positive parse and local save | 1c4080:0055–0058 packet seconds × 1000, 00b9 replace | 1c3e68:005c–0064 phone clock truncated to seconds, 0076 replace after stage 03 |
| Incoming message | 297e48 event 9, address match → 0015 render | 29756c event 8, address match → 002e render |
| Resume with no loaded bean | 297e8c:0003–0036 selector 8 | 2975e8:0006–0038 selector 7 |
| Lqq.subscribe 1e7e68 | 000b CrankDao.getLast | 0024 ChargeDao.getLast |
| Phone query | 40c744, databean | 40bf9c, data |
| Main-thread success consumer | 297f38:0013–001d → 2978a4, timestamp 0042 | 2976fc:0014–001e → 296c1c, timestamp 0055 |

Both DAOs query by address descending test_time (001c–0023), take the
first row and deserialize the blob (0029–0041). No uploaded predicate.
The success selector is zero in each packed switch at 0002. Missing-row
errors reach the other branches. Crank returns without rendering and
charge passes null, which 296c1c:0006–000a stores then returns.
Charging resume also calls 297678, which checks readiness and changes
TextView selection at 001a or 0025. Both routes return to the local lookup.
An existing bean skips lookup. A screenshot does not date a BLE session.

## P2-02 · Persistence, sync and deletion

40ac14 creates separate unique (mac,test_time) keys. 40ca88 and 40c2c0
serialize and replace at 006c. The parser posts the event after the DAO
call, which returns void and catches errors. A rendered event alone cannot
prove a successful disk commit. 1b6d34:001b/0023 also reads both tables by
month (40c82c and 40c084:002c). 2200c0 formats yyyy-MM. The consumer reads
crank status, duration, voltage and time at 064e–0687 and charge status,
ripple, loaded and idle voltages and time at 06fc–0761.

Upload follows local save (1c4080:0167, 1c3e68:00f6). Success updates
isUpLoaded and replaces the phone row (1c3978:00a3–00a9, 00be–00c4).
Pending upload queries 40c17c and 40c924 filter isupload=0. 18e5fc:01ad,
01be feeds service retries. 1c3308:0058–0087 and 008d–00bc replace
on success, remove from the in-memory queue and advance. Losing a queue
entry is different from deleting its database row.

The missing-owner branches 40a1b8:0018–0026 and 40a360:001d–002b call
address-wide local delete (40be94, 40c514). Separate cleanup sites include
1e7e68:006b/0072 and 1b2c54:0044/004b. These are SQLite operations.
No tracker erase was established in the response or upload chain. This
does not settle firmware read side effects, overwriting, disconnected
capture, or repeatability. No verified remote last-result subscriber
(api-22/23). The local display route does not require those calls.

## P2-03 · RC3 capture to display

Paths relative to custom_components/bm7 except the web client.
www/bm7-console/battery.mjs:610–637 calls test_history with kind and
pagination. actions.py:106 → advanced_toolkit/manager.py:653 → result_archive.page
reads the entry archive by receipt time. No radio session. Skipped schedules
(manager.py:1593–1650) need separate evidence. An empty page alone proves
neither a failed request nor an FF reply. Active charging stages are blocked
(manager.py:376). import_charge at 610 requires a recorded D1550403 final
response and receipt time. No automatic phone database import.

The recorder saves the latest attempt separately. result_archive.candidate
requires a clean replay, supported status and positive crank measurements
including a curve. add distinguishes duplicates and capacity. A repeated
crank timestamp with different payload can remain a conflict. A later FF
does not erase prior candidates. See result_clock_probe.py for key tests.

## P2-04 · EVENT-04 reproduced offline

Synthetic FFF4 notifications through the component capture loop, in-memory
storage and mock client only. The last column counts stored crank records in
sequence. The second manager remained empty.

| Case | Capture | Published crank_result | Rows |
|---|---|---|---:|
| FF | no_data_candidate | not_positive_candidate | 0 |
| Silence | timeout | not_positive_candidate | 0 |
| Header only | timeout | not_positive_candidate | 0 |
| Lost link | remote_disconnect | not_positive_candidate | 0 |
| Complete | end_marker_candidate | archived_candidate | 1 |
| Replay | end_marker_candidate | duplicate | 1 |
| Later FF | no_data_candidate | not_positive_candidate | 1 |

manager.py:56 prioritizes test_archive_outcome once explicit error checks
pass. At 523–528 an ineligible row yields not_positive_candidate even
when capture.outcome is more specific. At 568 report_radio publishes it
through coordinator.py:85 and sensor.py:459. advanced.py:74 restores it
the same way. The UI reads crank_result. The separate scheduled result
can retain more detail. A raised session exception produced incomplete.
This explains ambiguous reporting, not why either physical tracker failed.

For a real case obtain only existing sanitized per-entry evidence if
available. Check backend revision, operation and schedule decision, receipt
time, capture outcome, frame count and header presence, completion markers,
session/transport/cleanup/decode errors, archive disposition and query kind.
Do not retry to manufacture evidence. No device action is part of this audit.
