# Beta 11 milestone — single resume checklist

Scope: experimental branch only; no new beta, production deployment, automatic gap filling or tracker writes.

Baseline f1ccbcd: both CI suites passed. Red commit 42f7aec: core passed; experimental run 49461758148 ran 150 tests with exactly three errors, all in test_skipped_history.py: missing _history_tick, unsupported through argument, and missing scheduled_attempts. Remote HEAD verified. Available container inspected: no local repository checkout; uncommitted work on HA or another machine cannot be inspected. No local files overwritten. Existing audit and captures are the source evidence.

- [ ] H11 — skipped scheduled history acquisition and uncovered tail. Evidence: APK Lbg.i at 0x1c5d78 (120000 ms cadence, ten-record overlap, 51840 cap); Lbg.d units 011f–0124 (timestamp positions); Lbg.j ten-record diagnostic. Baseline only stores busy_skipped as last_result; a subsequent tick overwrites it. Red established above. Preserve bounded acquisition windows independently of archive coverage; no fabricated records or additional BLE on skips.
- [ ] H12 — test no-data, transport failure, cancellation, bounded ledger and restart; expose persistence failure. Existing explicit experimental import option must not be enabled by this milestone.
- [ ] H13 — expose coverage through an optional timezone-aware endpoint in HA service; check schema and packaging.
- [ ] P11 — build pinned experimental ZIP from actual checkout, record commit/hash, verify compile and ZIP integrity. Distinguish artifact from temporary test ZIP.
- [ ] Runtime — HA load/unload, registered actions, actual TG2 registry and layout, installed commit, runtime logs. No live HA access.
- [ ] Trackers — both devices: real history ordering/time and missed-window recovery; Lbg.h at 0x1c5b84 nonzero-offset capture; Lbg.c at 0x1c4080 positive cranking transfer; Lbg.b charging stages; Lx4.onScanResult at 0x194118 fresh profile observation. Lo7.run units 03fe–0438 do not establish dedicated GATT profile or curve readback. Prior real-time and ordinary-history captures and no-data crank response are not proof of positive-event handling. Do not perform writes to prove behavior.

Offline: red confirmed, green pending. HA runtime: not run. Tracker: not run. Next action: implement history evidence and run the affected regression tests. Update this same checklist rather than starting another audit.
