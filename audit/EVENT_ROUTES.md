# Android 1.4.4 build 29 · cranking and charging

Phases 3–6, scoped to the local paths. Addresses are classes.dex code item
and hex instruction PC. [Probe](event_routes_probe.py) uses the original
hash-pinned DEX and synthetic input. No device, vendor service or app runtime.
RC6 comparison uses the component and web trees at 31e5b9b.

## 3 · Initialization and conditional history

Follow [lifecycle](BLUETOOTH_DEPENDENCIES.md) and
[connected checkMac](VENDOR_WORKFLOWS.md#checkmac-api-0). This is an app
control-flow trace, not a set of operations to perform on a tracker.

1. 1c1024:0332–03ad prepares FFF4/FFF3, sets ready and clears h/i/k/j/w/v.
   D15501 starts the version path. 19a258:02eb–035b submits clock data,
   parses version and requests MTU on the non-null handle. The 100 ms
   sleep is no proof of acknowledgement. At 03a1–03ec byte 5 equal to zero
   triggers an immediate authorization action. Connectivity is tested
   independently. Online checkMac can change device state asynchronously
   (1c3804, error 1c37c4). Offline the other byte case takes the alternate
   authorization branch. No history call directly follows version parsing.
2. In ordinary dispatch only D15502 status zero reaches 0468–046a, clearing
   p before profile submission. 1c6338 reads the address's BatteryInfo.
   Ordinary submission sets p before send at 00de. The extended path sends
   without waiting at 0160. Only a true return schedules the 500 ms callback
   (0164–0179, 1c2680:003c–0048 sets p and sends the follow-up).
   D15508 checks p at 041e, not a successful synchronization flag. False
   exits. True sets d=-1, e=false, f=1 and calls preflight. Do not generalize
   this path to every device or duplicate clock, authorization or profile writes.
3. All four direct preflight callers in the saved index set mode 1.
   Chart refresh 4250d4:0039 and selection 4252fc:00f1 set e=true.
   Live transition from 2 to another status (1c5754:0106–015a) arms w
   for trip backfill on its stop path. See [picker operands](HISTORY_PICKER.md).
   None of these four calls is a click on the cranking page.
4. 1c5ed0 sets j and requests ten points. At 19a258:0584 a nonpositive
   history count branches straight to k() without clearing j or copying e.
   A positive count with j clears j and sets the **field** k for preflight.
   At its terminator, mode 1 calls 1c5d78. If already busy it returns.
   Otherwise it copies e to v. Its second request uses the later of d and
   latest saved history time. Zero selects 51,840 records. Otherwise take
   the difference from the most recent odd minute boundary, divide by
   120,000 ms with Java truncation, add ten and cap above at 51,840.
   The separate mode 2 handler exists but no initiating writer is established.
5. Ordinary history completion via 1c4378:002c/08e2 or the direct empty
   branch calls **method** 1c5f70 k(). v wins, clears itself and returns.
   Otherwise w takes backfill and returns. Only both clear reaches the
   D15503 request. Thus an empty preflight can reach cranking even if a
   positive chart preflight would later suppress it. Prior flag state matters.

## 4 · Delivery, retries and cancellation

- 1c19b0:0018–0044 rejects missing GATT, readiness or characteristic.
  In wait mode 0075–0090 replaces write acceptance with a pre-decremented
  100 counter, at most 99 sleeps of 10 ms per attempt. From m=0, silence
  permits three recursive retries then disconnect at 00ad. The outer call
  ignores the nested return at 00c5. The FFF4 callback clears n after
  enqueue (1c1fe8:002a–002e), before any guaranteed matching parse. An
  unrelated notification can end the wait. No-wait charging skips this loop.
- After conversion, 19a258:0180–02c8 prioritizes preflight k, crank h,
  then ordinary history i. Live D15507 bypasses all three. D15505 bypasses
  h only. A D1550403 notification during any active accumulator can enter
  that buffer instead of reaching 052f. A second D15503 during h can also
  enter the curve. This is a routing observation, not evidence of actual
  overlap. Keep operations serialized through terminal response or cleanup.
- In normal dispatch FF at 0493 goes directly to live request 04bc.
  No crank retry, save or explicit erase here. Otherwise arm h, clear and
  seed the buffer. The continuation checks both marker strings at 0211–0221,
  clears h, calls the parser and then requests live data on normal return.
  No positive record follows merely from a transport wakeup.
- [Charging controls](WORKFLOWS.md#charging-page-triggers--android-144-build-29)
  require three individual taps. 293394:0090/0061/0032 advances or
  finishes on timer zero. Event 6 changes styling. Stop unregisters,
  view destruction disposes the current observer. Neither implies device
  cancellation or revocation of a queued final reply. Stages 1/2 log only.
  Stage 3 is independently dispatched to 1c3e68 without a prior-stage
  receipt check here. A rendered result cannot certify the physical steps.

## 5 · Local results and replay

The existing linked-method index contains one direct call each to Lbg.c
and Lbg.b at 19a258:0229/052f. Advertisement voltage/status is a separate
summary path. [Local lookup](EVENT_DEPENDENCIES.md), upload, database
replacement and visible events must be distinguished. [Profile dependency](REENROLLMENT.md)
still applies. No proof of tracker read side effects, retention duration,
disconnected capture, iOS internals, reflective callers or the unbound
remote last-result workflows. See [named bodies](NAMED_METHODS.md).

Run python audit/event_routes_probe.py with the private files root. It
interprets selected prefix and branch opcodes until a handler is reached,
for nine inputs and eight flag assignments including defensive combinations.
It also pins transition sites and compares five RC6 request encodings.
It does not execute a complete Android process or model radio timing.

## 6 · RC6 differences and acceptance

| RC6 path | Finding and required check |
|---|---|
| advanced_toolkit/manager.py:453,1634–1681,1751–1785 | Separate run contexts, alert and schedule gates, bounded history. Compare independent and serialized same-session captures under equal conditions. Preserve explicit consent. Distinguish empty history from failed history. Keep a second bike independent. |
| advanced_toolkit/capture.py:141–190 | Synthetic interleaving reproduced. Live/history frames bypass a crank payload while a final charging frame is appended. Do not run stages concurrently or promote partial records. No evidence this caused Ducati FF. |
| sensor.py passive callback | Records sightings and RSSI. Android advertisement status cannot substitute for a timestamped curve. |
| manager.py:395,631 and result_archive.py:55 | Active charging disabled. Import requires an existing final response. Retain replay validation. Test cancellation, missing final and late final independently before any future supervised feature. |
| www/bm7-console/battery.mjs:683–775 | Archive ordered by receipt, explicit Show events and Show voltage curve. Android queries latest test time by address. Auto-display should keep receipt, device time and unknown order distinct, avoid new radio work and reject stale cross-bike callbacks. |

Next physical discriminator, only under separate authorization, is a fresh
known start for each comparison arm with other clients excluded. Record
history count, connection continuity, response header/status, delimiters,
archive disposition and independent app event time. Repeating reads on
one record alone confounds sequencing with possible consumption. No active
charging test or tracker configuration operation is implied.
