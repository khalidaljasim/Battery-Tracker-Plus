# Phase 4 · History dates and acquisition

Android 1.4.4 build 29, classes.dex code items and hexadecimal PCs.
The offline [probe](history_picker_probe.py) checks selected operands and calls.
No runtime traffic or phone database was captured.

## PATH-DATE · From a tap to a local query

1. The selected battery at 1b989c:02ea–02fd reaches HistoryActivity.
   41b07c:000b supplies it to SingleSelectChart. Distinguish opening this
   screen (which can initiate preflight) from changing its dates.
2. 28cca4:0002–0006 maps tag 1 to 00fb (x, true) and 2 to 00ed (w, false).
   424f4c:000c–0032 creates the dialog calendar, copies the endpoint
   epoch and stores it for highlighting. 1ec1d0:0014–004d sets day one,
   prefixes weekday minus one zero-time cells, then sets each calendar
   day through the actual month maximum. No separate UTC conversion here.
   412ea4 compares formatted dates, while 412e70 tests epoch <= now
   for the label enabled state at 194cec:03cb–03cf.
3. Dialog adapter 1ec0e0:0062–0067 binds tag 13. 190e3c:0026–0057 skips a
   zero timestamp without dismissing, otherwise dismisses and forwards
   time and endpoint through the callback when present. This handler
   does not itself repeat the future-date check. Whether a disabled
   label's parent accepts a tap was not exercised.
4. 42517c:0000–004d sets both endpoints, then advances w by 2C calendar
   days for a start tap or moves x back by 2C for an end tap. PCs
   0061–0094 disable forward navigation when w is later than now or
   on today's date. They do not clamp w. For example, selecting today
   as start with C=1 gives an end two days ahead. The query at 00b4
   still runs. Arrows 4242f0:0088 and 424418:0087 and changed range
   425930:00bf converge on getHistory. See [storage](STORAGE.md) for
   DAO bounds, the separate reset inversion and DST limitations.

## PATH-MONTH · Indicators and asynchronous delivery

424f4c:0034–003e passes the selected address list and calendar time to
Lah0.c when available. 1ec004:000a–0025 moves back a month, rebuilds
the grid and conditionally reloads. 002c–0062 compares formatted months,
returns on the current month, otherwise advances and uses the same path.
The grid changes the day field while iterating. 40e454:0009–0019 resets
it to one before walking that month.

22d418:0005–0021 schedules selector 0 on IO and consumer 8 on main.
22d378:0017–0021 uses RecordDao, bypassing the adjacent TripDao branch.
40e454:0048–0072 reads Record_Table by date, then tests address list
membership before grouping. See STORAGE.md for missing versus zero flags.
1bb030:055a–057a checks that the current dialog is showing before
assigning its map and refreshing. No month or generation comparison
appears there. A late result could replace a newer map and leave dates
without markers. This is a static risk, with no reproduced race or
evidence of deleted samples.

## PATH-PREFLIGHT · Which action requests data

The existing method evidence lists four direct Lbg.j calls. Chart refresh
4250d4:003e, battery selection 4252fc:00f5, status transition 1c5754:0158
and notification 19a258:0433 assign f=1 immediately before calling.
See [conditions and suppression](BLUETOOTH_DEPENDENCIES.md). These
assignments do not guarantee the flag survives until the reply.

At 19a258:01c8–01db, f=2 selects a different call. v2 is zero and
01d0 sets v0:v1 to zero. The invoke at 01d2 uses v4,v2,v0,v1, without
passing a picker date or day count. 1c5b84 first checks real-time data
and busy state. 006b loads true into a register, 00e2 stores it into v
and 00ed invokes Lrx.f. No selector-2 writer is established here. Do
not infer support for requesting arbitrary dates from a chart control.

## Reconciliation

| Declaration | Actual source on these paths | Still needed |
|---|---|---|
| api-16 getAllData | ShareActivity uses a separate month and single address, then four local queries. See CONFIGURATION_REFERENCE.md U01–02 and WORKFLOWS.md Month export. | Bound invocation and ShareData consumer |
| api-17 getMoreHistory | Chart queries local history by window. Preflight is separate. | Remote paging trigger, dataflag and merge |
| api-18 getSyncTimestamp | 1c5d78 uses the caller and local DAO anchor. Picker time selects display bounds. | Remote timestamp delivery and precedence |
| api-21 getBatchStatus | RecordDao supplies monthly flags | Remote subscriber, flag mapping and conflict handling |

No network fallback is shown for these queries. Keep all four partial.
A phone export cannot establish tracker retention or the contents of HA.

RC3 www/bm7-console/battery.mjs:536–585 requests one HA-local date and
series with a pagination cursor. actions.py:92 and advanced_toolkit/manager.py:1414
read the selected entry's candidate snapshot under lock. history_view.py:86–157
groups offset-aware keys by ZoneInfo local date and returns UTC points.
Keep explicit reads separate from browsing. Preserve missing flags and
per-entry isolation. Multi-day Android display and workbook export remain
distinct from this HA day view. Passing synthetic boundary tests does
not establish that the original sample clock was accurate.
