# Protocol Specification

Reported literals from workflow_register.json. References alone establish neither direction nor authorization to send.

- D15501 — Version response; local candidate decoder
- D15502 — Vendor authenticity/authorization-write response; no automatic writes
- D15503 — Stored cranking; FF no-data candidate; positive data pending
- D1550401 — Charging stage 1 response; explicit supervised action
- D1550402 — Charging stage 2 response; explicit supervised action
- D1550403 — Charging stage 3/result; positive evidence pending
- D15505 — History data/range; header used for progress; complete offset body missing
- D15506 — Stop-reading-history response; not an authorized new transmission
- D15507 — Real-time data
- D15507FF — Special real-time result/status branch; do not create telemetry from sentinel
- D15508 — Battery type/configuration write response; not full curve readback
- D15509 — Clock-related follow-up in version branch, uses currentTimeMillis; no automatic clock changes
- D1550F — Maintenance path, effect unverified, disabled

## Direct DEX evidence

Lnf 1c1e40 creates Lmf on main looper with discriminator zero. Handler 1c1024 switch 000f selects 02c5. Do not apply the other message switch at 004b to this device.

1. Connection callback 1c2330 removes watchdogs 6 and 7. New state 2 posts message 2 after 200 ms independently of status. Other states attempt close and post 1. At 0406–0414 discovery requires a GATT object and successful discoverServices call or disconnect. Discovery callback 1c23d0 removes pending address, disconnects on failure or posts 4 after 200 ms.
2. Message 4 at 03b2 probes FEE0 and FEE1, subscribes and stores the latter in h when found. Message 5 follows after 100 ms, even if FEE0 absent. At 0332–0380 missing FFF0 jumps to exit. FFF4 subscribes and FFF3 populates g. The loop sets d true after iteration without testing both fields. Subscription 1c2450 requires local notification enablement and writes ENABLE_NOTIFICATION_VALUE to each descriptor. HA should use managed subscription and explicitly require the correct characteristics.
3. Timeout message 6 at 031f schedules 7 after 1500 ms, calls b and zeros j. Message 7 at 02e7 posts callback i at j equal to 3 or if adapter disabled. Otherwise schedules another 7 after 1500 ms, increments j and disconnects. Lnf.b 1c1f78 removes 6, disconnects and disposes active p. Lh2.run 18d230 0390–0394 re-enters connection callback. These are disconnect attempts, not three new connections.
4. Command g 1c19b0 sleeps 50 ms and encrypts via Lne0.s 21fd44. Rejects missing GATT, false d or missing g. At 0065–0075 sets n true, assigns encrypted bytes and writes. Without waiting it returns write acceptance. With waiting it replaces that result with a pre-decrement counter from 100, sleeping 10 ms up to 99 times while n remains set. Timeout retries recursively up to three times via m before reset and disconnect. At 00c5–00cb the recursive result is discarded. A later success need not change the outer false result.
5. FFF4 callback 1c1fe8 dispatches to Lo7 tag 5 and clears n immediately after queuing. No command correlation here. Successful write callback 1c230c instead clears o. Upgrade h 1c1b74 uses the FEE1 path and an independent 10-count loop with 10 ms sleeps. Lnf.f 1c1c98 chunks by k (initial 20, MTU minus 3 in 1c23b4), with 20 ms failure pause and 500 failure threshold on full chunks. Do not apply upgrade retry limits to telemetry.
6. Lne0.s/q 21fd44/21fcec use AES CBC NoPadding with fresh zero IV and the same 16-byte material as HA (verified privately at 220378 payload 0046). Outgoing short commands are zero-filled to 16. Longer data goes directly to doFinal. Lo7.run 19a258 011e–015f divides length by 16. For quotient above one each full block decrypts separately, concatenating hex. Otherwise passes whole input. This differs from a single chained CBC decryption. Do not assume malformed lengths are valid.
7. Lo7 0180–01e0 diverts non-D15507 frames during test history into an accumulator through first FFFEFE. At 05cf–060c D15507FF prefix clears point lists across mapped connections. Other D15507 calls Lbg.e. Preserve device isolation in HA and test nonzero suffixes separately.
