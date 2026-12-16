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

## Response dispatcher and command chains

Offsets below refer to Lo7.run 19a258 case 5. Lrx.g 1f79f4 offloads from main thread and otherwise calls f. Lrx.f 1f77a8 requires address, non-null bytes, connection object and d true, then returns Lnf.g result. No result here proves persistent configuration.

- 02c8–035b D15501 triggers D15509 plus four bytes of currentTimeMillis divided by 1000 and narrowed to int. Llv1.l 2afbf8 shifts 24,16,8,0 (big endian). Version uses hex bytes 3 and 4 as integer plus tenths. Requests MTU 247 on non-null GATT then sleeps 100 ms. 03a1–03fc branches on byte 5 and network state into vendor-related paths. Do not synthesize vendor authorization.
- 043a–046d D15502 byte 3 equal to zero clears p and calls Lbg.l 1c6338. D15508 plus profile byte uses one write for low digits 1,2,5,8,9,12, setting p true. Others append 01 then six curve points or 02 then remaining points and literal 000. Each point is float32 times 100 truncated to integer and converted to unpadded hex (3ded68). First segment calls f without waiting. Only a true result schedules 500 ms timer. Lqf.accept 1c2680 case 0 sets p true and sends the second segment with waiting. 03fe–0438 D15508 response when p false skips sync. Otherwise d becomes −1, e false, f 1, and j starts. No success-byte test in this branch.
- 1c5ed0 sets j true and requests ten records (D15505, three zero bytes, 00000a). D15505 dispatcher 0534–05ac reads count bytes 3–4. Positive with j sets j false and k true for test accumulation. Positive otherwise sets i and posts event 20. Nonpositive calls Lbg.k. Test completion at 01c8 branches on f, 1 invokes i(d,e), 2 invokes h(0,0). Ordinary i-state frames except D15507 skip FEFEFE-containing data and finish at FFFEFE, calling d with saved g (023a–02c6).
- Lbg.i 1c5d78 rejects overlapping i. Latest time is max of caller and DAO. g is current minute floor minus one minute if local minute even. Latest zero requests 51840. Else min(51840, trunc((g−latest)/120000)+10). No lower clamp here. Encodes last three bytes after three zero offset bytes. Lbg.h 1c5b84 instead requires real-time state, aligns both times and computes offset in two-minute units. For nonnegative offset the second field is offset plus 720 times requested days. Future start resets offset and reduces span, with fallback when reduced span is nonpositive. Verify physical offset interpretation separately.
- 046f–04c9 D15503 byte 3 FF bypasses positive accumulation. Otherwise h true captures subsequent non-realtime, non-history frames until both FFFFFE and FFFEFE occur. Lbg.c 1c4080 reads status byte 3, voltage bytes 4–5 /100, duration bytes 6–7, seconds bytes 8–11 times 1000. Triplets of hex between markers divide by 100. ArrayList.remove(Float(0)) removes only the first zero. Stores chart JSON with battery context via CrankDao.replace.
- 04cb–0533 D1550401/02 log intermediate results, 03 calls Lbg.b 1c3e68. Status byte 4, unloaded and loaded big-endian words at 5 and 7 divided by 100, ripple word at 9 retained as float without scaling. Local time truncated to seconds, battery voltage class and type copied, ChargeDao then uploadCharge path. Unit labeling needs separate evidence. D15506 at 05ae–05ce has no matching final-charge parse.
- Lnf.c 1c2420 launches Lw2 tag 5. At 18e5fc 01ee–01fb sleeps 2000 ms then sends UTF-8 text D1550F without waiting. ConvertUtils 3de4e0, 3de500 and 3dece0 select UTF-8 for empty charset. Six text bytes differ from three decoded hex bytes. Do not conflate with normal telemetry requests.

Constants 4129dc array payloads 0058,0076,007c,0082,0088,008e,0094,009a directly confirm version, crank, three charge stages, history header, D15506 end command and D15507 live. D15506 is distinct from the FFFEFE in-stream delimiter. Lbg.k 1c5f70 clears v and returns when set. Otherwise w selects the stop backfill workflow, with the non-w branch at 01cf requesting CMD_START_DATA.

## Advertisement

Lx4 194118 calls Lyh0.I 230af4, which requires at least nine bytes and 11 FF at offsets 7–8. The caller searches first 11FF in hex and decrypts the next 16 bytes. At 0112–0173 zero-based plaintext bytes 6–7 encode centivolts, 8 power, 9 state, 10 profile, 11–12 cranking centivolts, 13 cranking state. Only a matching BleService.c profile string and positive voltage lead to Lyh0.k. The check is String.equals. Confirm hex letter case for profiles A–E. Do not use the marker for authentication. Staged configuration.raw_profile instead parses bounded AD structures and validates values. Check reconstructed manufacturer bytes and profile context on real devices.

### Case-sensitive advertisement comparison

194118 at 00f3 uses one-argument bytes2HexString. 3debd8 passes true and 3debf4 selects HEX_DIGITS_UPPER. BleService.c 408f8c 0081–00a0 uses lowercase Integer.toHexString without normalization. Therefore equal numeric profiles with low digits a–e fail String.equals at 0165. Preserve numeric comparison in HA as a deliberate correction and verify per-device context separately.

### Upgrade state and cancellation

Lnf.e 1c24c4 stores Ltg0 in q and r, starts phase 1 and submits a 20-byte request via h. Read callback 1c205c clears o before validation, discards null/empty values, checks FEE1 and matching address, branches on Ltg0.f. Phase 1 requires length 20 for the information object, otherwise passes null to b. Ltg0.b 22c3b4 checks regular file, hex or HEX suffix, size and record syntax. At 054a transitions to 2 before the next request. Phase 2 starts Lw1 tag 13. At 18c34c 0104–01e6 program and verify loops check cancellation, compare returned write length to requested size, report progress and set phase 3. Ltg0.a 22c388 reports cancellation when g is set. Lnf.a 1c1f3c sets g, clears q, disposes p and drops r.

In phase 3 a nonzero first byte goes to failure callback. Zero submits the final frame at 00b7 and proceeds to success without checking the returned byte count. The app then attempts to delete the local regular file. This cannot certify installed firmware. Do not reproduce unchecked success or deletion in HA. File normalization and verification details still require review.

The three manual charge steps in WORKFLOWS.md rows 9–11 use an immediate Rx tick then one per second, taking seven. 1c2734 computes 6 minus tick. At zero 293394 uses tags 0/1/2 to advance or finish without an intermediate acknowledgement prerequisite. UI progression is insufficient evidence of a successful device test.

### Firmware offer versus transfer

41e82c routes address-matched events 6 (refresh connection) and 7 (version, ignored during active transfer). Luu1.c 2ac124 requires a connected entry, a cached VersionBean and version ≥ float32 2.2 before requesting checkUpgrade. Case-insensitive bm7plus passes a null character argument, others use the saved flag. 2ac0b4 forwards a non-null UpgradeBean to d. This is a distinct presenter path from BleService 40967c.

41eb34 checks connection again. Disconnected state uses the stored version display. Connected state sets the offer view. File type hex enables each radio according to the corresponding V1.7 or V1.8 file's existence in the external Documents Update folder. Other types disable both. File existence alone does not establish compatibility. 41ed9c rechecks the Lnf handle and d, submits the file with Lnq1, then sets busy. While busy 41e56c consumes touch and shows a toast. 29d624 and 29d5bc call Lnf.c then post UI work, 29d5f4 posts progress work. Trace posted branches before assigning success or retry. No requests or writes were made.

### Firmware callback reconciliation

2280f4 applies throttleFirst 500 ms. 1bb030 02ec–046b ignores already selected actions and uses 2afacc, a shared ≤200 ms check that updates the timestamp even on rejection. Missing offer triggers failure UI. Single-device online and multi-device paths use 1b81a8 selectors 16 and 15 respectively. 2afd44 removes an existing target, performs GET with 10000 ms connect and 5000 ms read limits and expects status 200. Both paths compare 2212e4 (32-bit sum of unsigned file bytes) with hex-decoded dataSum. This establishes no authentication. The local 1.7 and 1.8 branches instead require hex type and call 41ed9c directly. These controls remain outside HA writes.

- Single device. 2ac224 routes a downloaded file to 41ed9c. 29d5f4 → 1ca1e8 updates progress and percentage. Success 29d624 and failure 29d5bc both call 1c2420 (delayed D1550F described above). Success posts 18d230 selector 27 PC 0020. With offer and connection it caches address, first flag character, parsed version and product type, then clears offer and busy state. Failure posts 263734 selector 14 PC 0010, refreshes connection UI and clears busy. Both release the back handler. 41e7ec clears subscriptions, invokes 1c1f3c if attached and unregisters. Displayed success is not device readback.
- Multiple devices. 41dbb0 skips nonpositive sequence then writes address at sequence minus one before dispatching slots 1–4. No local upper guard before that write. A duplicate sequence replaces the earlier address. 41e1a0 uses indexOf and ignores unmatched results. 42b5ac resets progress and clears work on disconnect. 2abd84 rechecks connection, invokes transfer, adds address to the active set and enables the back handler. Llz0 selector 24 uses 264710 for progress, 264788 for success (event 46) and 264680 for failure. Both terminal paths schedule 1c2420 and 2abe8c. Success caches version, failure skips that write. Both remove the address and derive the back guard from remaining membership. 41dfb8 and 42b580 clear slot work and cancel attached transfers.

### Main firmware prompt

1948e4 compares elapsed time since a per-address preference against 432000000 ms, strictly greater. With Main on the stack it can post event 28. 411538 handles it only in single mode, showing or updating the offer. Both 2ab474 button paths record the current time and dismiss. 2ab298 selector 0 checks connection, dispatches 212190 when connected and otherwise posts 2ab57c after 500 ms. The latter schedules six ticks one second apart starting immediately. 262a64 and 1e9608 map them to 5 minus tick. 2ab524 disposes a live interval on cancellation.

212190 uses 1b81a8 selector 7, comparing the file sum to the decoded offer sum at 019d–01bc. Success crosses into classes2.dex 7b620 and calls Lci0.b with address and file. 2ab8d8 rechecks connection before invoking Lnf.e. 186edc 003b sends errors to Lci0.a. This is a distinct route from the single-device settings screen. Do not trigger firmware or maintenance traffic in HA.
