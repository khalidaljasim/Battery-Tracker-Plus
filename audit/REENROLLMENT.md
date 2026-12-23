# Phase 4 · Same-address re-enrollment

Android 1.4.4 build 29. Hexadecimal classes.dex code items and PCs.
[Offline checks](reenrollment_probe.py) use existing DDL and synthetic
addresses. No phone or tracker was queried.

## PATH-READD · What can survive

1. Reuse the confirmation path in WORKFLOWS.md. 1e7e68:0004 selector 6
   enters 0039. 0054 formats each nonempty address through 2afff4.
   Charge and crank deletions at 006b/0072 and version and daily status
   deletions at 0095/009c all ignore their boolean results. DAO items
   40be94, 40c514, 4104c8 and 40e1a4 use mac=? and catch Exception
   at 0019, returning false at 002c. Later deletes can still proceed.
   Contrast the [application 401 route](RECOVERY_PATHS.md).
2. On adding a device, 192e50 or 192c68 can call BatteryInfoDao.replace.
   40b4c4:0004–003f checks existence, then updates or inserts. 40b01c:0007
   uses BatteryInfo.getMac. 4125b0 strips colons on input, while 412018
   and DayItemStatus 412d44 use 2afff4 for lookup or persistence. That
   helper inserts separators without case folding. The SQL comparisons
   are exact even where UI equality ignores case. A successful save
   alone does not recreate tests or refresh related tables.
3. 1ba8a8:0052–007d binds the selected MAC's cached version (4106cc,
   Float.parseFloat at 0045) or zero. The field feeds background and
   label selection at 1ba2a8:00cc,01af,01f5,0206. See ALGORITHM_REFERENCE.md
   for the 2.2 boundary. This is presentation state, not a new measurement.
   19a258:0363–037b submits a replacement before the readiness check
   at 037e–0380 gates event 7. 1b9f0c:0135–014f checks address before
   assigning the new field. Storage and UI can update at different times.
   Also preserve the alternate writers in STORAGE.md. Version_Table
   has no capture time or source column.
4. 4252fc:00b1–00be installs the selected address. The [month path](HISTORY_PICKER.md)
   filters Record_Table rows by address membership. Both 40a554 and
   1c6644 call 40e290 at 0092. Replacement affects one (mac,yyyyMMdd)
   pair, independent of other dates and raw History availability.
5. 40c744 and 40bf9c:001c–0023 filter by address and order by descending
   test_time. With no loaded bean, a surviving row can supply the first
   result if its blob is valid. The replay checks row selection only.
   It does not deserialize Java objects or prove a screen rendered.

| Synthetic scenario after re-adding A | A version and daily flags | A crank and charge | B |
|---|---|---|---|
| Successful explicit removal | Both absent | Both absent | Preserved |
| Successful application 401 cleanup | Both retained | Both absent | Profile and tests removed, version and flags retained |
| One failed explicit deletion, four separate runs | Only a failed version or flag delete preserves that category | Only a failed test delete preserves its latest row | Preserved |

Each run seeds two dates and two test times per address. A subsequent
version replacement and one day update leave the other day and B's
cache unchanged. Different case or compact lookup did not match the
formatted key. These are SQL fixtures, not evidence of real failed
deletes or address mismatches. Re-add after 401 assumes enrollment
becomes possible again. No automatic restoration was established.

## PATH-PROFILE-GATE · A result arriving without a local profile

40b7a0:0004–0031 returns null when the exact BatteryInfo lookup has
no row. Crank 1c4080 and charge 1c3e68 both look up Lbg.b at 0004–0009.
Their save paths dereference this result for nominal voltage and type
at 00a9/00af and 0066/006c respectively, before replace at 00b9 and
0076. A missing profile can therefore prevent persistence even with
a delivered response. The parsers have no local catch. The two dispatch
calls at 19a258:0229 and 052f fall within the Exception handler covering
[01e6,0630). It prints the exception at 0633 and returns at 0636.
For a crank failure here the follow-up after 0229 is also skipped.

This is a conditional Android failure path. No concurrent deletion,
profile miss or consumed tracker record was observed. A different HA
implementation must be evaluated from its own capture evidence.

## Reconciliation

No bound api-7 remote removal or api-22/23 remote retrieval is established.
HA __init__.py:115 scopes explicit removal to two entry stores.
advanced_toolkit/manager.py:_restore_version checks retained capture
evidence. Keep that provenance requirement. Do not inherit old flags
or event results by address alone. A missing historical profile should
leave derived interpretation unknown while retaining attributable
measurements. EVENT-04 remains separate. No RC3 change or hardware sign-off.
