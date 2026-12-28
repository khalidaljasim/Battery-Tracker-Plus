# Cranking and charging · Android 1.4.4 build 29

## Decision and evidence boundary

The local Android request, parse, alert, persistence and screen review is
closed for the addressable paths below. This is a static review with
synthetic replay. It does not sign off device firmware, iOS, a running
Android process or HA. The [ordered branch trace](EVENT_ROUTES.md) remains
part of this specification. All item and PC references are hexadecimal,
classes.dex. The private DEX is hash checked against COVERAGE.json.

The [scope check](event_scope_probe.py) reconciles the saved application
index with instruction references. It checks all 60 named bodies across
the 15 explicitly listed event classes and all 57 indexed bodies of the
six associated fragment/observer classes. Thirteen methods outside the
named classes call into them directly in that index. Two of those are
the renderers in the 57. Do not add these counts or extrapolate to every
APK method. Shared services, adapters and external SDKs are accounted for
at the relevant branch boundaries. No blanket absence claim about indirect
dispatch, reflection or code outside the application index follows.

## Entry and transfer contract

- [Initialization and history](EVENT_ROUTES.md#3--initialization-and-conditional-history)
  covers the version, clock, conditional online/offline authorization,
  profile transfer, delayed extended continuation, ten-point preflight,
  ordinary transfer and suppression predicates. The normal path to
  D15503 is conditional on state at completion. It does not test the
  abnormal-alert toggle. The Android code does not require that the
  phone was connected at engine start. Recording while disconnected is
  a firmware question. A request being sent does not establish receipt.
- 1c19b0:0000–0009 also sleeps 50 ms before preparing each send.
  The 99 waits of 10 ms are additional and conditional. The shared
  FFF4 callback releases the wait after enqueue. Even unrelated traffic
  can wake it. A delivered FF is a terminal no-record branch for this
  attempt, with live follow-up. Silence, partial transfer and malformed
  positive data take different paths. 1c1024:0394–039e clears h/i/k/j/w/v
  on setup. Reconnection cannot be assumed to resume a partial waveform.
- 194118:007b–0177 gates passive processing on an existing battery,
  scan data, format, exact profile string and positive battery voltage.
  [Advertisement decoding](PROTOCOL_SPECIFICATION.md) supplies status
  and crank voltage to 231b5c, without supplying a waveform or inserting
  a test. The case mismatch for profiles containing a–e can suppress
  this path. The full parser calls the same alert helper after the DAO
  at 1c4080:00c8, before event 9. The preference, status 2, inclusive
  6–18 V and strict elapsed-hour gate in [alerts](ALGORITHM_REFERENCE.md)
  affect notification delivery. Do not infer an archive from an alert.
- [Charging controls](WORKFLOWS.md#charging-page-triggers--android-144-build-29)
  describe prompts and commands. 297464:0028–002c rejects missing/unready
  connections. 297678 sets TextView selected false when ready and true
  otherwise. This is styling. The click path independently checks readiness.
  There is no verified equivalent stored-charge download in these paths.
- Page creation alone does not send. A click requires an attached activity,
  dispatches with wait false and swaps the button for countdown content.
  The send helper still checks connection state. The countdown can run
  after a failed dispatch. At 2934dc each observer stores its disposable
  and seeds 6. 1c2734 maps seven emissions to 6 through 0.
  293394 selects the next page or finishes. Each new stage waits for a
  separate tap. 293328 and 29337c read the selector then return without
  retry, result or recovery. The other six empty observer methods return.
  View destruction disposes the current subscription. Leaving the view
  does not revoke pending service notifications. A final packet can reach
  the parser after exit, without an active page or proof of stages 1/2.

## Independent parser and failure checks

[event_parser_probe.py](event_parser_probe.py) executes selected DEX opcodes
from PC 0011 through the field calculations, stopping before battery lookup.
Java string operations, collection operations, boxed values, phone time and
the array before JSON serialization are modeled. Synthetic plaintext is
provided after transport. No real captures or decryption are claimed.

- 1c4080:0048–0058 uses Java Integer.valueOf in radix 16, then widens and
  multiplies by 1000. 80000000 fails at 004c. An unsigned decoder can
  produce a date where Android throws. Zero is arithmetically accepted,
  with no guarantee of a valid clock.
- The parser takes the first occurrence of **each** hex marker independently
  across the entire assembled string (005a–0067). A marker in a header or
  reversed markers can make substring fail. The dispatcher checks presence,
  not order. It clears h at 0223 before invoking c at 0229. A parser exception
  jumps to 0631, prints and returns at 0636, skipping the normal 0235 live
  request. It does not take the FF path. An empty bounded region produces
  an empty list. Integer division ignores one or two residual hex digits.
  The parser removes one zero, and 412bcc removes one more on each fresh
  JSON read. 262a64 maps positions to the app's plot scale.
- 1c3e68 reads status and two centivolt words plus raw ripple. A short
  final body can fail at 004d. The phone clock is truncated to seconds.
  Both parser calls share the typed Exception handler in 19a258. The
  parser methods have no local catch. Missing BatteryInfo can prevent
  persistence in either case. Exception-table checks cover the two calls,
  advertisement handling and both DAO read/write pairs.
- Preserve safer RC6 rejection of ambiguous data and independent raw
  provenance. Do not imitate Android's unbounded marker search, infer
  engine speed from UI progression or present a receipt as a test time.

## Method accounting and local storage

[Named method ledger](NAMED_METHODS.tsv) now includes 37 newly traced
methods, nine previously open and 28 previously citation-only. Prior
[step and DAO checks](NAMED_METHODS.md#event-routes) remain in force.

| Items | Purpose and decision |
|---|---|
| 40ab00/18, 40be44/5c/7c, 40c2a8, 40bf80, 40c4c4/dc/fc, 40ca70, 40c728 | Table shells and object constructors, singleton initialization, holder reads and getInstance. No radio action or per-tracker cache in these accessors. |
| 40be94/40c514, 40bf10/40c590 | Address delete versus unfiltered deleteAll. Positive deleted count returns true. Zero and handled failure return false. Only local tables are targeted. |
| 40c084/40c82c | Empty MAC or zero date yields an empty list. Otherwise use the formatted month and MAC, newest first. Deserialize data/databean. A caught row decode failure logs and continues. |
| 40c17c/40c924, 40c600 | Pending queries filter upload flag zero across owners and accumulate decoded beans. Crank existence query is inclusive ±5 milliseconds, with no directly established caller. It is not a BLE duplicate test. |
| 40c3fc/40cbc4 | Null/empty batches return. Otherwise transaction, replace each bean, mark success and end. Caught exceptions log and return without a finally cleanup on that branch. A single replace can absorb an IOException. Do not assume batch atomicity from the API surface. |
| 40bf9c/40c744, 40c2c0/40ca88 | Latest by address and test time, single-row replacement. Same address and same second can overwrite a charge row. SQLite return ignored. An observed UI event does not prove durable storage. |
| 4129c4/412c2c, 412984/412b8c, 4129a4/412bac, 412b2c/412bcc | Bean construction, MAC and month keys, Gson list token and reconstruction. Null list becomes empty. No local JSON parse catch. |
| 412848/4128bc/41291c/412b44 | Loaded, idle, ripple and crank arithmetic. See [thresholds](ALGORITHM_REFERENCE.md#charge-and-crank-results) and gauge_probe.py for independent opcode comparisons. |
| 41a350/41a9cc, 41a218/41a894, 41a378/41a9f4 | Allocate page lists, bind views and exclude StoredEnergy and nominal 6. Pass address to both page types and nominal voltage to crank. See [identity and restoration](EVENT_PAGES.md). |
| 41a5c0/41ac4c, 41a798/41ae28, 41a770/41ae00 | Back finishes, selector opens chooser. Matching address event 6 selects the icon only for value 100. Destruction unregisters. No read issued by these methods. |
| 41a854/41af10, 41a808/41ae98, 41a86c/41af28 | Help activities construct, inflate and set titles. The crank layout also looks up a required view. No test start here. |
| 41b27c/41b208/41b2a4 | Build step list, bind pager, disable swipe, retain selected MAC. |

Lsn1 and Lvn1 bind result layouts, initialize thresholds, create presenters,
read arguments and register callbacks. Lun1 and Lxn1 have no own executable
bodies in the saved class inventory. Charge null clears the retained bean,
crank null returns before assignment. Resume can reuse an existing bean.
[Event pages](EVENT_PAGES.md) covers callback ordering, per-address guards
and disposal. Lql1/Lrl1/Lsl1 bind stage layouts, listeners, ready styling,
registration, click and destruction. Lpl1 owns the timer callbacks above.
The shared paths in [storage](EVENT_DEPENDENCIES.md), [recovery](RECOVERY_PATHS.md)
and [dispatch](EVENT_ROUTES.md) cover the 13 direct callers. No new
standalone HA control follows from singleton, popup or lifecycle plumbing.

## Verification and outstanding evidence

Run the scope, parser and sequence probes with the private files root.
The sequence probe combines interpreted DEX dispatch, parser arithmetic,
branch operands and original SQLite table definitions in memory. Synthetic
states model initialization outcomes, timers, disconnect, view destruction
and late delivery. JSON stands in for Java object serialization. It does
not run Android, a BLE stack or a vendor endpoint. No Android hardware
observations are inferred from iOS screenshots.

The [vendor boundary](PHASE_3.md) still applies to api-22/23 and related
record declarations. No verified binding to these page requests or fallback
on an empty local lookup. Reopen with a concrete triggering receiver and
result/error consumer. Native/dynamic behavior outside the saved index
is not certified. Firmware retention, destructive reads, same-session
necessity, successful unattended capture and physical conditions require
independent evidence. A matched primary record and packet sequence are
required before diagnosing Ducati FF. No additional live action authorized.
