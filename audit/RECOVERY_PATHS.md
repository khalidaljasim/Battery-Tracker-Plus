# Phase 4 · Recovery after an application error

Android build 29, hexadecimal classes.dex code items and PCs. Follow-up
to [PATH-IDENTITY](ACTION_PATHS.md). This path requires an application
response code of 401 reaching 1b2c54. No evidence identifies such a
response on either owner's phone. A timeout, empty BLE reply or raw HTTP
status alone does not establish this path.

## PATH-CLEAR · Scope and failure

After the preference removals, 1b2c54:0036 calls 1f796c. For each
non-null handle it disposes p if present, invokes 1c1f78, removes queued
handler work when possible and finally clears the map. 1c1f78:0001–0022
removes message 6, requests GATT disconnect when available and disposes
any still-active subscription. This does not establish completion of a
physical disconnect or cancellation of all in-flight app work.

At 003d through 006e the callback invokes eight deleteAll methods and
ignores each return. The [probe](recovery_path_probe.py) maps those
calls to the following SQLite operations.

| Code items | Whole tables targeted |
|---|---|
| 40b228, 40bf10, 40c590 | battery_info_table, charge_test_table, crank_test_table |
| 40ccdc, 40d23c, 40d920 | GPSLocation_Table, History, HistoryUpload |
| 40dd1c, 40e970 | real_time_table, trip_table |

Each passes null selection and arguments at 000b–000c. A positive delete
count returns true. Each code item's sole catch covers the delete and
routes Exception to 0014, with logging and a false return at 0027.
There is no rollback across these calls in the handler. Record_Table,
Version_Table and Trip_Point_Table are outside this direct delete set.

In-memory SQLite replay used the existing 40ac14 DDL with two synthetic
addresses per table. All eight targets emptied and the other three
retained both rows. A second run aborted the crank deletion with a test
trigger, modeled the caught failure and continued. Both crank rows
survived while all seven other targets emptied. This demonstrates SQL
scope and a possible partial outcome. No Android runtime was executed.

## PATH-RECOVER · What reloads

* 1b2c54:007a–0095 posts 12 with false, then 13. At 2892d0:0004 event
  12 takes the onResume branch, bypassing the list reload at 000f.
  289310 reads language_code and updates text. 2969d0:0007–0008 forces
  false. Unless detached, 2969f8:0023–0037 selects page zero (Lre,
  2968a4:0005) and posts 32. No matching event 13 branch established
  among the 15 indexed onMsgEvent bodies examined. See [Phase 4](PHASE_4.md) for the wider signature set. The 13 constant at
  40967c:00ef is inside another branch, after type dispatch. Other
  dynamically registered or differently named subscribers remain open.
* 40967c:0018 routes 32 to 02b1. If Lrx.a is true and ready count
  equals one, stop scanning. Otherwise call 40a000, subject to the
  existing adapter, permission and timer gates. 1f784c counts non-null
  handles with d set. An empty map returns zero. A scan opportunity
  cannot by itself restore a deleted device row or a saved test.
* On reaching 41175c:00f3–0104, MainActivity checks hasBattery.
  411b2c posts event 37 with true for empty. 1b9f0c:0030–005b and
  2a6768:0107–012d show the empty controls and pass null to 1ba8a8
  and 2a6e8c respectively. The latter returns at 008b before chart
  setBatteryInfo at 009b. The false branches hide the controls.
  This is a resume path, with no guaranteed immediate resume on 401.
* The seven direct user_ssid literal sites in the saved application
  evidence include startup seed and removal plus five reads. With an
  empty preference, region entry 406f7c:0017–0019 exits, connectivity
  retry 19bd6c:005d–005f skips scheduling, disconnect 1c1024:043e–0442
  clears the held reading instead of saving and submitting it, and
  MainActivity 411538:008f–0091 bypasses list refresh. BaseBody
  415d58:003f–0045 copies the preference into a request. None writes
  it back. Startup alone with app_unique present skips reseeding.

## Reconciliation

No automatic restoration of identity, device rows or saved tests was
established in these callbacks. Neither the session reads nor the UI
events identify an email or code request (api-1/2/3). Neither scanner
activation nor empty controls bind listDevice, getShow or listShow
(api-4/9/10). Keep all six partial. A different writer or remote
restore still requires a specific invocation and a consumer.

HA should preserve both archives on connectivity or application errors.
Keep explicit removal scoped to an entry as described in STORAGE.md.
This phone-side deletion is independent of reading D15503. It provides
no evidence that a download consumes tracker data or that iOS uses this
cleanup path.
