# Android subscriber paths and error attribution

Build 29, hexadecimal code item and instruction offsets in classes.dex.
D2 denotes classes2.dex. Run `python -B audit/subscriber_probe.py "$SOURCE"`
against the retained handover files. The probe joins existing evidence and
checks selected instructions in both hash-pinned DEX files. It makes no
request, runs no native library and does not rebuild the method index.

## P9-SUB · Which operations reach the observers?

Starting from the response side, the existing class index has ten direct
Lbd subclasses and no further indexed subclasses. All ten lack a class
annotation directory, so a retained generic subclass signature cannot
identify a missing subscription here. In the linked method evidence 33
constructor sites for these classes pair with ApiStores results. The probe
checks the move-result-object register and constructor receiver against the
arguments to each helper, including range calls and the observer constructed
before checkMac at 19a258. These are local operand checks, not general alias
analysis. The grouping is by call site, not by number of requests at runtime.

| Count | Subscription route | Behavior checked |
|---:|---|---|
| 8 | Lbg.a 1c3e18 | retry(1) at 0–2, IO subscription and observation, subscribe at 16 |
| 7 | BleService.a 409154 | retry(3) at 0–2, IO subscription and observation, subscribe at 16 |
| 17 | Lfd.a 1b300c | IO to main, doOnSubscribe at 16, subscribe at 1a |
| 1 | 192c68:99–c5 | checkLog, observable v7, observer v8, 100 ms delay and main delivery |
| 1 | 1c2734:43–55 | Returns uploadSync to flatMap, explicit success consumer only |
| 1 | 1bb030:4c0–4eb | Accumulates checkLog streams for zip, separate success and error consumers |

The first two retry operators apply to upstream stream errors. A delivered
application failure code alone is not a transport retry trigger. The 35
operations by site map to exactly the 17 verified API names in the ledger.
This supplements the [proxy-side comparison](PHASE_3.md) without treating
missing callers as proof of dead code.

| Open row | Similar immediate and replay paths | Missing distinction |
|---|---|---|
| api-22 | 1c4080:167 → Lyf → Lbg and 40a360:c5 → Lvf → BleService both uploadCrank | A selection of 25132 returning a crank bean to a consumer |
| api-23 | 1c3e68:f6 → Lyf → Lbg and 40a1b8:9f → Lvf → BleService both uploadCharge | A selection of 25131 returning a charge bean to a consumer |
| api-17 | 1c6644:11f → Lag → Lbg and 40a554:121 → Lvf → BleService both uploadHistory | A selection of 25133 with range, dataflag and returned map handling |
| api-18 | 1c2734:51 → flatMap and 40a800:aa → Lvf → BleService both uploadSync | A selection of 25137 with returned syncTimestamp units and application |

For each row require the triggering action, selected receiver, subscription
and both success and failure branches. The [phone DAO paths](EVENT_DEPENDENCIES.md)
already explain offline display. No tracker retention, erasure or iOS behavior
can be deduced from these subscriptions.

D2 8daa0 and 8dbc0 construct the no-argument Retrofit builder at 44 and
configure base URL, converter, adapter and client at 55, 62, 6b and 6f.
176a14 initializes the factory lists and leaves the eager flag at its Java
default false. 176798:5d–60 passes the flag as v9, stored at 177118:18.
177160:50–52 branches to 7c when false, past getDeclaredMethods at 56.
Thus normal construction on these paths does not even require eager
enumeration of all operations. Metadata parsing and invocation remain
distinct. Runtime modification outside these paths is untested.

## P9-ERROR · Which tracker owns an error?

1. At 1c68ec the live upload uses Lrf selector 0 through flatMap at 13.
   The Lue selector 4 subscription at 2d receives successes on main. Its
   1bb030:5ff–61b path updates the live bean only on application success.
   D2 a795c supplies ON_ERROR_MISSING to the four-argument subscribe
   overload. D2 a79d4:14–19 constructs LambdaObserver. Its ad610:0–10
   marks disposal and calls the error consumer. Already disposed errors go
   to the plugin at 22. Functions initialization 5d8cf0:23–28 binds the
   missing handler. 5d872c → 5d8748 wraps the throwable and invokes
   RxJavaPlugins.onError. This is distinct from Lbd application-code cleanup.
2. The diagnostic zip uses Lrf selector 1 and two Lss0 consumers. Its
   error selector 1 routes to 24a11c:28–31 and removes the diagnostic
   preference. It does not remove a saved event. The same class also
   implements the process-wide handler under a different selector.
3. The startup worker 263734 selects 162 for tag zero. v1 holds 2 at 2.
   201–206 constructs Lss0(2) and installs it before the privacy preference
   check at 218–21e. D2 110ed8 writes the handler unless locked down.
   D2 110d8c:18–1d invokes an installed handler. Its absent-handler path
   at 25–28 prints and delegates to the thread handler via 1112f8.
   This is conditional on startup timing, installation and later overrides.
4. The Lss0 switch at 24a11c:4 has cases 0 and 1. Selector 2 takes the
   default at 7, prints the stack and logs the message through Lsr0.a
   at 24. 247ed0 initializes a debug flag and single-thread executor.
   247efc sends debug messages to LogUtils.e or calls 248038 otherwise.
   That path attempts a general file write via 247f24 and then obtains
   the ready list via 1f78b8. Each non-null Lnf with d true contributes
   field f, populated from BluetoothDevice.getAddress at 1c1e40:24–28.
5. 248038:18–33 iterates those addresses and submits Lfl0 selector 7
   with the same message array for each. 23825c:17 dispatches to 1aa.
   For a non-null address, 1e3–212 builds a dated filename with colons
   removed. 229–264 opens for append, writes and closes. File creation,
   executor completion and the ready set on a particular device are unknown.

**Hardware evidence rule.** When both devices are ready, a single shared
failure can appear in both Android log files. An address in a filename
identifies a logging destination. Require operation-level correlation
before attributing the error to a bike. This does not show cross-device
corruption of battery records. Keep logs private and retain HA per-entry
attempt metadata. Do not add retries or vendor requests on this evidence.

## P9-ZIP · Diagnostic responses without a success

When all inputs supply a response and none has code 200, 1c2734:31–42
returns null. The Iterable overload at 1bb030:4cd constructs ObservableZip
(D2 a7050:14, fb590:40). In D2 fb054 the try range [5e,6e) covers apply
at 64 and requireNonNull at 6a. The helper ab9d4:0–3 calls classes.dex
263004, which throws NullPointerException. The catch-all at 76 checks
fatality, cancels sources via faf98 and calls onError at 7d. No null
onNext reaches the success consumer. With an active subscription the
diagnostic error arm described above removes the preference. A source
that never emits a response cannot by itself demonstrate this branch.
No deletion of event records or Bluetooth commands occurs in this path.
