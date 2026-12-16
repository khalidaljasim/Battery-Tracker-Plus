# Beta 14 — ten-record preflight and history synchronization trigger

Source: original Battery Tracker Plus 1.4.4 split APK, reopened directly. Extracted classes.dex, classes2.dex and resources.arsc SHA256 checks match prior audit (06940009468eb2c9c3c984311a2ad1a2e20b2c6a705062349ae7055e7ed01c38, 82bbdf589e5d2a2e0c384b43d813521b85ca210319391da3892484dc44d238d6, e47c3490b6be29fa9e6d9ea29acd9f09c528dc48e072063bcb5b9bfbd915627c). Local Beta13 manager.py Git blob bc15f584701d95ed15894ea9d45735c38739880f matches GitHub at f2f08c16afe4a1c4f1373770e847ed4697533a20. DEX code-item offsets and 16-bit instruction positions below.

## Diagnostic preflight is not ordinary history import

The earlier audit identified Lbg.j as a ten-record test. The receiving-side state machine now establishes its separate purpose and continuation:

- Lbg.j (0x1c5ed0), 0000–0001 sets boolean field Lbg.j true, 0003 logs a ten-point test not saved to database; 000c–0044 constructs and dispatches a nine-byte history request using integer ten.
- Lo7.run (0x19a258), 0534–055e recognizes the history header and stores the quantity in Lbg.m. At 0582–0593 the positive-quantity branch tests Lbg.j; when set, clears that flag, sets separate Lbg.k boolean, resets the accumulator and skips the ordinary Lbg.i history-receiving branch.
- Lo7.run 0180–0197 checks Lbg.k, accumulates non-live data, checks for the end marker. At 0199–01c5 it clears Lbg.k, extracts the data before the marker and logs the test data and non-database completion. This path does not call the ordinary parser Lbg.d. At 01c8–01db it conditionally invokes Lbg.h or Lbg.i according to the saved mode Lbg.f. Do not assume every test capture is followed by full synchronization, or infer unobserved error handling.
- Ordinary history takes a different branch at 023a–02c3, where the end marker leads to Lbg.d with the saved reference. Lbg.d (0x1c4378) invokes HistoryDao.replaceAll at 053b–053f and later stores trip/event records. This establishes the source-level separation of diagnostic and ordinary storage paths; it does not prove the behavior of any specific device.

## Charging-state transition

Lbg.e (0x1c5754), 0106–0111 checks that an existing RealTimeBean is present, that its status is 2, and that the new status is not 2. The resulting branch logs the engine-off message, updates state/motion fields at 0113–0133, invokes RealDao.replace and Lbg.n at 0135–0140, dispatches a worker at 0145–014f, resets Lbg.d/e/f at 0152–0158, then calls Lbg.j at 015a. Status 2 is the charging display status; a transition away from charging is not independently established proof that a motorcycle engine has stopped. Do not fabricate an engine-stop record from it. The first-sample handling and other background triggers are not inferred from this branch alone.

## Beta13 gap and acceptance refinement

manager.py run() stores a clean ordinary history response in latest and last_candidate; a raw_offset_probe is handled separately before those assignments. Ordinary capture does not itself imply automatic archive import. There is no equivalent explicit diagnostic-preflight purpose in this capture API. The existing scheduled history and optional crank workflow (scheduled_crank_allowed and _scheduled_crank_after_history) is an HA-specific policy, not this APK transition path.

Extend G14-14 (pending evidence and retention) and G14-08 (journey reconciliation) rather than create a duplicate backlog item:
- distinguish diagnostic preflight, ordinary synchronization and offset observation in evidence provenance and review;
- preserve existing ordinary ten-record requests, which are not necessarily diagnostic;
- diagnostic-only results must not replace a pending ordinary candidate, create archived measurements or create journey markers by themselves;
- any subsequent synchronization is separately authorized, bounded and timestamp-evidence gated; retain existing scheduling defaults and no new automatic acquisition based on a charging transition;
- test diagnostic/ordinary separation, empty or incomplete preflight, failed persistence, overlapping captures, unsupported modes, entry isolation and status transitions including unknown state. No implicit history import or change to Bluetooth polling frequency.

No production changes, tracker requests, clock/configuration writes, HA restart or regression execution. This is static source evidence and an acceptance refinement, not completed implementation. Actual complete offset bodies, time provenance and positive hardware events remain necessary. Bluetooth reliability remains excluded.
