# Phase 1 · Bluetooth lifecycle and communication dependencies

Android 1.4.4 build 29, pinned DEX pair in COVERAGE.json. Hex locations are
classes.dex code item and instruction PC (16-bit units). The HA comparison uses
repository revision 1503bb5. Installed backend revision is unconfirmed.

**Finding.** The app must have a ready connection when it requests cranking
data. The request path has no condition requiring a phone connection at engine
start. That does not tell us whether the firmware records an unattended start.
A previously saved phone result and an empty HA archive can coexist. Neither
establishes what a tracker returned or whether it retained the event.

## P1-01 · Device lifecycle

[RC7 saved bikes](RC7_AUTHORIZATION.md#enrollment-and-saved-bikes) links the restored list and scan paths to the connected version check. Enrollment and reconnect use separate callback decisions.

BleService 409370 restores saved addresses via Lrx.h. 408ec4 schedules Lo7
tag 9 attempts 2 s apart. 40a000:0028–005c starts a periodic scan opportunity
immediately and every 12 s, with a 6 s stop timer in 1c6988. A known sighting
can reach connect at 194118:017c–018b. 409198 checks pending and active entries,
adds the pending address at 0074, constructs Lnf at 0079, registers at 00a4,
calls connectGatt (LE, autoConnect false) at 00ae and sets an 8 s watchdog
at 00b7. 1f7c8c:0004–0021 checks registration and adapter state before
map insertion. 1c1e40:0047–0073 gives each connection its own Lbg and buffers.

See PROTOCOL_SPECIFICATION.md steps 1–3 for 1c2330 → 1c1024 → 1c23d0.
Connected state 2 leads to service discovery, then optional FEE0 and normal
FFF0 setup. 1c1024:0332–0388 subscribes FFF4, assigns FFF3 and signals ready
(d and event 100) without requiring both characteristics or a descriptor
acknowledgement. At 0394–039e the handler clears h/i/k/j/w/v before the
version request at 03aa–03ad. Do not assume every flag resets here.

The watchdog repeats disconnect attempts. Message 1 at 041b–0464 cleans
pending and live state, clears readiness and posts -1. Service event 6
(40967c:036a–0455) can resume scanning below its single/multiple limits
(1/4), stopping at capacity or when all are connected. Adapter state 10
stops and disconnects, 12 restarts (19bd6c). 40946c covers teardown.

## P1-02 · Dispatch, concurrency and reception

Lrx.g 1f79f4:0000–001c delegates from the main thread via Lqx
1f76ac:002b or calls inline. Lrx.f 1f77a8:0000–002d checks address,
payload and current ready entry (1f7728:0002 map lookup) before Lnf.g.
1c19b0:0066–00cb uses write acceptance or waits on n with bounded retries.
The outer call discards the recursive return. See protocol steps 4–5.

FFF4 at 1c1fe8:0017–002e queues Lo7 tag 5 with this connection's Lbg.
Leg.g at 1c6ad0:0000–0026 shares a single-thread executor (0017).
Thus devices have separate buffers but share decoder scheduling. The callback
clears n after enqueue without waiting for parsing or matching the command.
Successful write callback 1c230c clears o separately. None of these signals
alone proves a complete result or a new reading. No measured queue delay
or cross-device corruption is established.

## P1-03 · Which sync paths reach cranking

1. Version D15501 (19a258:02c8) enters the clock and conditional authorization
   paths documented in PROTOCOL_SPECIFICATION.md and VENDOR_WORKFLOWS.md.
   On the D15502 path (045a–046a) only zero status resets p and calls
   1c6338. Ordinary profile submission sets p at 00de before sending at
   00e7. Extended submission uses 0160 then 1c2680:003d–0048. A separate
   manual path clears p (40967c:00b1). D15508 at 041e gates on p before
   setting d=-1, e=false, f=1 and starting preflight at 042d–0435.
   This is one observed route. It does not prove a device requires these
   writes. Keep these operations out of automatic HA reads. The separate
   [RC7 setup](RC7_STARTUP.md) excludes vendor lock and unlock commands.
2. 1c5ed0:0001–0044 arms j and requests ten preflight points. Header
   19a258:055e–05a9 takes a nonpositive count straight to Lbg.k, before
   copying any later suppression flag. With positive count and j, it clears
   j and sets k. FFFEFE at 0199 clears k. Mode 1 at 01d7–01db enters
   1c5d78, which when idle copies e to v (0010) and sends (00a0).
   Mode 2 at 01d2 enters date-range 1c5b84, setting v (00e2, send 00ed). See [caller operands](HISTORY_PICKER.md).
   Ordinary positive history sets i (0593) and finishes via 02a6–02c3
   into 1c4378. Both empty body (002c) and normal completion (08e2)
   can call Lbg.k. Positive historical samples are therefore unnecessary
   for the app to issue a request.
3. Lbg.k 1c5f70 checks these conditions in order.

| State at entry | Effect | PC |
|---|---|---|
| v set, regardless of w | Clear v and return, leaving w for later | 0004–000b |
| v clear, w set | Run trip backfill path, clear w and return | 000c–01ce |
| Both clear | Send CMD_START_DATA (D15503) via Lrx.f with wait | 01cf–01d8 |

Chart routes 4250d4:003b–0040 and 4252fc:00f3–00f7 set e=true, f=1.
Suppression depends on reaching the copy into v. The live transition from
status 2 to a different status arms w (1c5754:0106–0111) and starts preflight
(012b, 0152–015a). The trip path therefore matters even if trip presentation
is deferred. A chart refresh or engine-stop sync need not request cranking.

The targeted direct references were three calls to Lbg.k above and one
CMD_START_DATA read. No forced reconnect occurs at the history boundary.
Follow-ups resolve the current address again without comparing GATT identity.
The app can continue on the existing connection. Firmware acceptance on
a separate connection remains unknown.

## P1-04 · What a response establishes

19a258:046f–04c6 treats FF as an empty candidate and requests live data
at 04b7–04bc. Otherwise it starts accumulation. At 01e0–0229 it diverts
D15507/05 and requires both delimiters before decoding, then requests live
data at 0230–0235. There is no explicit request ID check at this branch.
Handling a delivered notification does not establish unsolicited transmission.

1c4080:00b9 replaces a phone CrankDao row. The upload observer (0070,
016d, constructor 1c38e0) selects case zero in 1c3978 (0005 plus 00a8
from switch 00c8). Success marks uploaded at 00be and replaces the row
at 00c4. No explicit tracker erase was found in this callback or the two
live follow-ups. Firmware read effects, rollover and replay remain unknown.
Charging has a separate ready check (297464) and staged sends via Lrx.g
without response wait (293664, 293968, 293c38 at 000f–0012, timing 293394).
The final response at 19a258:052f enters its parser. A saved charging
screen does not establish a retrievable charging archive on the tracker.

## Scope and continuation

The offline probe checks pinned instruction sites. The branch analysis also
uses the saved traces. Direct references cannot exclude constructed commands,
dynamic dispatch or other builds. These findings apply to Android. Equivalent
iOS internals have not been inspected. No live calls or device access.

Phase 2 starts at 1c4080 and the charging parser. Trace persistence, query,
deduplication, synchronization and display independently. Compare with
HA capture, result archive and query behavior. Keep device retention separate.
