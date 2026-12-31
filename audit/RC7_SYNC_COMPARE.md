# RC7.2 synchronization comparison · 8aa61c1

Run `python audit/rc7_sync_compare.py PRIVATE_EVIDENCE_ROOT` with the
existing private apk-audit directory under that root. This checks selected
hash-verified Android 1.4.4 DEX operands and reuses Device.history_exit and
Device.synchronize from event_sequence_probe.py. See [routes](EVENT_ROUTES.md)
for offsets. The model uses the existing planner with the cap set to 51,840
and checks against explicit expected counts. The scheduler runs real manager
and capture code against synthetic notifications, with no HA or radio.
The comparison starts at mode 1 preflight after initialization with flags
clear and ends at crank dispatch. It does not execute the Android runtime.

| History header and local state | Android model | RC7.2 rolling sync | Result |
|---|---|---|---|
| Zero | H10 → crank | H10 → crank | Match through dispatch |
| Two, no anchor | H10 → H51840 → crank | H10 → crank | Missing transfer |
| Two, latest 30 minutes before reference | H10 → H25 → crank | H10 → crank | Missing transfer |
| Two, latest at reference | H10 → H10 → crank | H10 → crank | Missing transfer |

H denotes a history request and its requested count. The latter two use
synthetic anchored calendar rows. The scheduler never consults these rows
in rolling mode. The largest count was calculated only. No large transfer
was attempted. Do not translate the maximum directly into a live read.

Eight fresh chart/trip/count combinations and two retained suppression
cases checked the Android model. The direct empty branch bypasses copying
the chart flag. Retained suppression wins over pending trip work. The HA
scheduler has no corresponding chart or trip inputs. These are unpaired
model cases. The app's FF path returns to live mode. HA closes the session
after the read and leaves ordinary polling independent.

Six portable tests in tests/test_rc7_sync.py characterize current behavior.
They deliberately pin the missing second read so the expectations need to
change with a fix. Successful test execution confers no parity credit.
For two identical valid crank responses the archive retained one result.
Synthetic ordinary samples were two minutes apart under an explicit
reference. They were not automatically dated in the HA calendar.
Repeated subscriptions, stale callbacks, write failure, subscription and
cleanup failure, over-limit count, cancellation and accelerated write
timeout were exercised. A synthetic waiter on the same lock waited during
a stalled write. A second manager completed its cycle. Cancellation freed
the lock and a separate timeout scenario recovered on the next cycle.
This does not identify the cause of any physical outage.

Next RC7 task: separate preflight from ordinary transfer in an offline
state machine. Exercise positive, empty, busy and interrupted second
transfers including suppression before any production change. Resolve
trusted time sources and transfer bounds before enabling automatic import.
No hardware, release readiness or APK audit credit added.
