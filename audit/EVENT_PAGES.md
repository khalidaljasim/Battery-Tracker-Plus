# Phase 4 · Which tracker owns a test page?

Android build 29. Hexadecimal classes.dex item and PC. The
[offline probe](event_page_probe.py) follows only the bundled pager code
used by these two screens. No Android recreation or race was executed.

## PATH-PAGER · Selection and restoration

The [home action](ACTION_PATHS.md) supplies a battery, while each activity
rebuilds its own filtered list. The following resolves the earlier missing
index question.

* Crank 41a9f4:00bf–0107 and charge 41a378:00b6–00fe attach fragment
  arguments, install Lkz0 and pass the fragment count as offscreen limit.
  Zero reaches 3c46e4:0007–0009 then 1ad2a0 throws IllegalArgumentException.
  This precedes index selection. Actual entry with zero eligible rows
  remains unobserved.
* For positive count, indexOf feeds ViewPager2.d, then 3c4520:0004 calls
  3c4540. PCs 0013–0025 clamp the requested position to [0,count−1].
  Missing selection (-1) thus requests page zero. If A is absent and B
  is first, B can be selected. This does not copy B's result into A.
* 263dc4 selects tag zero. 263ccc:0010–0012 returns a fragment by list
  index. 3c31e4:0031–004a widens position to a long key, reuses an
  existing fragment when present and otherwise calls the adapter and
  applies initial saved state. 3c39a0 saves f# and s# keys.
  3c4358:0011–0015 retains pending position and state. 3c3e18:0027
  and 3c446c:0028 enter 3c43e0, which conditionally restores via 3c3700.
  Fragment lookup at 0050 and saved-state admission at 0074 use numeric
  keys. 3c2e6c bounds the key against item count.
* 1e9794 and 1d1238:0004–000a use the current list for activity selection.
  The event 6 indicator at 41ae28 and 41a798 checks that selected MAC.
  Each fragment reads its own param1 at 297d44 or 2973e0:000a–0010.
  The examined restore path has no MAC comparison against the rebuilt
  list. A changed order with restored fragments could separate header
  and content identity. View state availability and this outcome need
  runtime evidence. Ordinary switching alone does not establish it.

## PATH-LATE · Loaded results and competing callbacks

1. 297e8c:0003–0005 and 2975e8:0006–0008 return on a non-null bean.
   Charging refreshes readiness first. The [DAO routes](EVENT_DEPENDENCIES.md)
   run on IO and deliver on main. Success callbacks 297f38:0013–001d
   and 2976fc:0014–001e call the renderer directly. They do not compare
   the returned timestamp with an intervening live result.
2. Event 9 (297e48:000f–0015) and event 8 (29756c:0012–002e) require
   the event MAC to match the fragment argument ignoring case. The
   comparison does not identify the active page or order two results
   for one address. Crank stores the rendered bean at 2978a4:003a.
   Charge stores at 296c1c:0006 even before the null check.
3. 297e20 and 297544 unregister on view teardown. Neither clears the
   bean there. Subscriptions join a composite at 297e8c:003a and
   2975e8:003c. Fragment destruction 2636c0:0007 reaches 1b3058:0002
   clear. A view teardown is a distinct callback. No automatic refresh
   on deletion was established. A late older DAO result arriving after
   a new event could replace it. This ordering has not been reproduced.

## HA reconciliation and acceptance

Keep api-22/23 partial. These are local page and event consumers.
RC3 www/bm7-console/battery.mjs:100–149 checks selected entry, connected
panel and pending job around each response. Lines 626–650 use the entry's
archive and explicit event kind. Keep missing tracker selection explicit
and preserve event provenance. No live RC3 result was inspected.

For runtime validation, use two distinct fixture addresses and timestamps.
Switch A to B while A's read is delayed, then recreate with reversed
list order, missing A and zero eligible devices. Compare header, fragment
argument, event address and displayed result independently. Deliver a
newer A event before the older A query completes. Verify HA never
renders an A response in B or treats an old result as fresh. Do not
assume the Android risks are HA defects.
