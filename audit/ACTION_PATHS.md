# Phase 4 · From user actions to data sources

Android 1.4.4 build 29, hexadecimal classes.dex item and PC. Static results
apply to this build only. The path ends at an observable effect or a named
gap. A matching response type alone does not identify a vendor operation.

## PATH-TEST · Tap Cranking or Charging on the selected battery

1. 1b989c:0251–02a7 checks crank_test or charge_test and requires a selected
   BatteryInfo. It passes info to CrankActivity or ChargeActivity. Neither
   click branch checks Bluetooth readiness before navigation.
2. 41a9f4 and 41a378:0010 read BatteryInfoDao.getBatteryList. 40bb74:000d–002e
   queries battery_info_table in id descending order. Rows with StoredEnergy
   scene or nominal string 6 are filtered by the activities. Both build a
   fragment for each eligible address (param1), with nominal voltage in
   param2 on the crank page. Initial selection uses list.indexOf at 0103
   and 00fa. BatteryInfo.equals 411d50:0013–001f compares MAC ignoring case.
   A missing match yields -1 at the call boundary. [Pager trace](EVENT_PAGES.md) resolves the fallback to zero when eligible pages exist.
3. Page selection callbacks 1e9794 and 1d1238:0078–0092 look up Lrx.d
   and set an image's selected state from the handle's d flag. Event 6
   updates the matching selected device at 41ae28 and 41a798. This indicator
   is independent of the saved result. 297d44 and 2973e0 read the arguments.
4. The [resume and message paths](EVENT_DEPENDENCIES.md) respectively
   reuse a loaded bean or query the local DAO, and render newly delivered
   events 9 or 8 after matching the device. Their missing-row consumers
   do not switch to a remote fetch. These screen paths account for a
   visible result without any new Bluetooth or vendor request.
5. The crank page binds Lf4 tag 20 (297d44:0040–0045). 19256c:007c–008a
   opens CrankDesActivity and records a tip interaction. It does not issue
   D15503. The verified [automatic request](BLUETOOTH_DEPENDENCIES.md)
   instead follows conditional synchronization. Incoming data, phone
   persistence and subsequent upload are separate from opening the page.
6. 297464:0004–0015 opens charging help. reload_test at 0016 looks up the
   selected address. Missing or unready handles converge at 0059 on
   ble_not_connected. Only the ready path launches StepActivity with mac.
   The three timed stages in ALGORITHM_REFERENCE.md can advance without
   the final result. Only the stage 03 parser in this sequence stores it.

**Reconciliation.** api-22/23 are unnecessary for these demonstrated screen
routes. Neither is proven unused elsewhere. RC3 test_history reads its own
archive, and a separate request can acquire a crank candidate. RC3 does
not receive the phone database. Its final-charge import cannot perform
Android Recheck. Keep active tests disabled. EVENT-04 is independent of
why the tracker did or did not supply a record.

## PATH-PROFILE · Pick an application, chemistry and save

* 4174e8:0034–0046 binds Next to Lf4 selector 1. 417af0 stores the selected
  entity and broadcasts event 38. The saved tab/default analysis in
  WORKFLOWS.md applies. At 19256c:0209–0236 a non-null selection copies
  nominal voltage and scene. Null skips both writes. New devices continue
  to AddNo3 with info, while editing returns info with result -1.
* 418a4c:00c2–00ed assigns the MAC, type, lead type, SOC type, curve and
  firmware metadata. The two reset controls at 0170/017f call 417e60.
  They prepare local lists, not device writes. New entries proceed to
  AddBatteryActivity at 00f7. Edits return the model at 0107–0114.
* Returning to the editor uses Lb4 selector 1 (416648:0008–000c).
  190cb4:003c–009b requires result -1, a non-null intent and info before
  replacing the draft and updating the application/voltage and profile
  labels. Cancellation bypasses those updates. The final save still
  requires the editor action at 416ae0.
* For a new device, result -1 propagates up through 190cb4 selector 2,
  193420 and 193e24. Other results return without finishing those parents.
  BaseActivity 4108c4:0046,0104–010d binds the right toolbar control to Lmc tag 1. That tag falls through at 1b1004:0009 to m. The overrides AddNo2.m and AddNo3.m (417b64, 418ef8)
  explicitly set -1 and finish without a model. This is distinct from the left toolbar control. Visibility and system Back behavior are separate. A result code cannot establish a database commit.
* The editor chooses add or edit, as documented in VENDOR_WORKFLOWS.md.
  Add and edit callbacks attempt local replace at 192e50:0069/0027 and
  their transport error branches at 192c68:00d9/0011. Add assigns sequence
  1 when the DAO is empty. These paths do not test the replace boolean
  before the completion callback. A toast or closed screen alone proves
  neither a durable local save nor a successful server transaction.

**HA.** Keep independent entry identity and local profile confirmation.
app_options.py:53–96 uses a settings snapshot for basic edits. Advanced
review at lines 208–235 and advanced_toolkit/manager.py
lines 1287–1339 distinguish preview from commit and restore the previous
profile on a save exception. No Android activity result, vendor response
or sequence slot should authorize a tracker write.

## PATH-REGISTER · What happens after the editor closes

417160 always posts event 21. Only isScanDevice true and sequence above
zero also post event 43 with the address. The list tap 193e58:0033 sets
the flag. The manual handler 41986c:0083 calls setMac (4125b0), which
strips colons but does not reset that flag. The constructor 412390 defaults
it to false. Reuse after a cancelled list selection could therefore differ
from a fresh manual entry. No runtime reproduction or HA defect is claimed.

* MainActivity 411538:007a–00bb gates event 21 on nonempty user_ssid.
  Lpw selector 28 takes the default at 1f41c4:0005–0017, reads the local
  list and calls Lrx.h before delivery. 1f7a44:0015–0025 and 006a–0097
  select sequences 1 through 4, reuse eligible handles and admit missing
  entries. 00ae–00ef disconnects and removes dropped handles. A database
  row alone does not guarantee an active connection.
* A separate UI observer 2892d0:0006–0012 calls 288c0c, clears tabs and
  queries the same DAO via 2887b4:0004. 1bb030:0287–02d7 uses the first
  address and labels tabs from local names. No remote list is selected here.
* BleService 40967c:005f–007b checks for nonempty event 43 data and posts
  Lo7 selector 10 after 200 ms. 19a258:00aa–00ba formats the address and
  calls the connection routine. The delay does not ensure that async list
  refresh has finished or that the link succeeds.

**Reconciliation.** The local reads and registration path do not bind
api-4, api-9 or api-10. RC3 should preserve per-entry registration after
restart regardless of Android account, display order or enrollment source.

## PATH-IDENTITY · First run and application errors

### Identity evidence for the connected check

Android 1.4.4 build 29. The [identity checks](action_path_probe.py) reconcile INIT and api-0 using the saved method index and both pinned DEX files. No phone state, signing keys, request signatures or service responses were collected.

The existing privacy-approved startup worker at 263734:0220 calls 4071b0.
It exits when app_unique already exists. Otherwise it obtains a local value
from 252374 (platform inputs with UUID fallback) or a time/random fallback
and writes both app_unique and user_ssid. A nonempty preference can therefore
open the registration gate without an observed login response. No user data
was collected.

The named body M-classes.dex-24079 checks the preference at entry. A nonempty value branches to the return at 004c. With no value, the first local helper call tests availability. The nonempty branch calls that helper again at 0037, so the first and second results cannot be assumed identical. The fallback at 001a and second call at 0037 converge at 003b. Both preference writes receive the same result register. This method contains no server request. The helper references platform data and a UUID fallback. Neither the actual value nor the selected path on a particular phone is established.

The saved index contains seven methods with a direct installation-key literal. MyApp.a is the only writer among those seven. Five other methods in classes.dex read it (23825c, 263734, 247b50, 247bcc, 247d84). The seventh is the shared request interceptor in classes2.dex. The two preference reads there use the same key. The offline probe checks register continuity between them. No direct replacement by a vendor response was observed in these sites. This does not cover indirect keys, platform restore or data clearing outside these methods.

**Conclusion.** The client can initialize this identifier locally. This evidence does not establish that a separate API key, developer account, or third-party SDK is required. It also does not establish that this identifier alone authorizes a client, that the server accepts a different client or that firmware requires authorization to return a crank event. RC7 sync.5's external provider is a design choice in HA. It does not describe a proven Android dependency.

1b2c08 calls the specific response consumer before the generic failure
handler. An application response code 401 reaches 1b2c54, which removes
user_ssid, resets connection state and calls deleteAll on local tables
including battery, charge and crank. Its four direct preference removals
do not include app_unique. Re-running 4071b0 alone with app_unique present
will not restore the missing preference. Other recovery routes remain open.
This is a phone-side cleanup path, not evidence that downloading clears
a tracker. Do not copy it into HA or infer a raw HTTP 401 from the code.

**Reconciliation.** This establishes a local source of identity state.
No trigger for api-1, api-2 or api-3 is demonstrated by that state.

## Other Phase 3 comparisons

These use the existing evidence in VENDOR_WORKFLOWS.md and PHASE_3.md.

| User or background action | Observed operation | Still unresolved |
|---|---|---|
| Remove a display slot | 21c820 resets sequence and persists the row | api-7 remote deletion |
| Check firmware | 19256c, 2ac124 and 40967c select checkUpgrade | api-13 serial lookup |
| Read history and refresh telemetry | 1c5d78 reads the local history anchor. Upload paths submit data in the other direction | api-16/17/18/21 read and merge consumers |
| Browse trips | 298cc4 and 298c00 pass null page data | api-26/27/28 remote calculation and retrieval |
| View parking | 288330 derives a record from local battery and optional trip | api-30/31/33 remote retrieval and submission |

All 20 declarations remain in the ledger. An explained action is not a
proof of global unreachability. Keep per-row missing evidence and look
for new triggers, including recovery, rather than repeating name searches.
