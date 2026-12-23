# Phase 4 · Android enrollment and scanner dependencies

Build 29. Locations are classes.dex code items and hexadecimal PCs unless
specified. This extends WORKFLOWS.md rows 2 and 22. The probe records the
37 distinct resource IDs by call site and name, plus three model assets.
Those counts cover this path only. No device, Android runtime or vendor
service was exercised.

## P4-ENROLL · Camera input and manual entry

* AddNoActivity 419364 creates two lists, a BatteryInfo, initial scan flag
  true, timestamp zero and Lx4 selector zero. 419210 constructs the presenter.
  41922c binds activity_add_no and nine child IDs with a missing-view error
  path. 4193c4 binds four actions. 419414 registers a result launcher, binds
  empty and list views, copies seq (default zero), marks a new device,
  installs refresh handling, posts delayed work (300 ms) and registers for
  events. The first_add_no branch stores false and calls 419628, the same
  two-illustration help dialog as serial_number_tips. 419c60 finishes.
  419a38 dismisses a showing dialog and cleans up launcher and event registration.
* 41986c:0004–0022 requests CAMERA for add_battery_icon. Lbh0.g 22e24c
  tests the permission callback boolean. False shows no_camera_permission.
  True launches BarcodeScanningActivity for request 111. The manifest
  declares both activities and permission. This camera branch does not
  precede every enrollment.
* BarcodeScanningActivity 4161a4 delegates construction. 4161bc configures
  feedback after superclass setup. 4161ec adds a full-size ScanBar and
  registers it with the lifecycle. 428760/428784 delegate through 42881c
  to 4287a8. It inflates scan_layout, stores scanBar and binds back to
  Lze1 selector zero. 2835c8:0017–0022 finishes an AppCompatActivity
  without setting a scan result. 428840 animates translationY from zero
  to 60% of screen dimension index 1 over 5000 ms. 4288c8 cancels and
  clears the reference. These are display operations.
* 416258 returns the first validly formatted display value only if the
  **first** detection passes the existing twelve-hex-digit check. It does
  not search later items. 4197b4:0003–0045 tests request 111, extras,
  result_type 1 and nonempty result_string. It ignores the activity result
  code after the superclass call, uppercases the input and bounds the
  cursor at 12. Type 2 shows fail. This callback does not enroll a device.
* Next at 41986c:0026–009f validates the text independently and checks
  BatteryInfoDao.isExist with the colon-formatted address before checkMac.
  See VENDOR_WORKFLOWS.md for the existing request and error trace.
  419c0c branches to AddNo2Activity with info or the device_piracy message.
  Neither a barcode nor a cached address establishes ownership.

## P4-BLE-LIST · A listed device can be cached

419bd4 and 419b9c send event 39 with true on resume and false on pause.
40967c:0271–0279 stores that flag for forwarding. Refresh and event 14
lead to 419c78 with a 6000 ms guard. It stores the attempt time and resets
the list flag before testing adapter availability (2afb50), fine location
and on SDK 31+ BLUETOOTH_SCAN. Successful gating starts the refresh
animation and posts event 41. Failure paths show an error and end refresh.

40967c:024b–0270 compares wall time against service field e. Below 120000 ms
it first emits the serialized address list as event 42. Both age branches
call BleService.f (40a000). 1c6988:0041 resets d for a new scan. In the
service branch of 194118:0063–0078 the first eligible result clears the
cache and stamps e, then adds the address if absent, before the DAO check.
The timestamp belongs to the batch. No per-address recency follows.

419a8c:0037–007b accepts event 42 only for an empty list, strips colons and
creates rows with voltage sentinel -1. For event 40 it forwards available
results or failures to Lx4. The service emits 40 at 194118:002c–0044
when forwarding is enabled. The selector-zero branch at 019d–0262 clears
the UI lists once after refresh. For a matching advertisement (230af4)
it uses the block at offset 9, then plaintext bytes 6–7 divided by 100.
A missing match leaves the sentinel. Existing addresses update only for
positive voltage. New rows can have no measurement. This setup branch is
distinct from the service parser described in PROTOCOL_SPECIFICATION.md.

## P4-BAR · Bundled scanner across the managed and native boundary

1. 55bfc8 installs the analyzer and callback. 563db8 and 563dd0 reference
   ml_barcode_camera_scan and viewfinderView. 563d7c supplies format 0 and
   an empty additional array to 5651a4. 565168 selects the configured client.
   565734:0050 → 565110:0005 calls BarcodeScanner.process.
2. 5552b0 → 557a0c obtains a cached task and constructs zzh. Its process
   overloads 557ad4/557ab8 delegate to processBase. Factory 557dc4:0010–0033
   chooses zzo if a local module exists or Play services meets its version
   check, otherwise zzq. 558bf8 checks for a positive local version.
   Descriptor ordinal 3483 declares com.google.mlkit.dynamite.barcode
   version 10000. 558aac selects the local ThickBarcodeScannerCreator on
   that path. A separate remote module path exists. 558c20 loads and
   instantiates the selected creator. Actual module selection is unobserved.
3. Matching Binder descriptors link creator transaction 1 (4a5be0,
   4a83d0:0016) to 555464 and bundled zza. Scanner proxy 4a5b98, 4a5bbc
   and 4a5b38 use transactions 1, 2 and 3 respectively. Stub 4a8288
   dispatches to init at 006e, release at 0067 and recognition at 005c.
   558c9c:0015,0065 initializes and submits image data. 558e4c releases.
4. 556638 loads barhopper_v3 and opens three packaged TFLite assets at
   0065, 0071 and 007d. 4fcb74 creates the native handle with client
   options only when zero. 555634 → 555700 dispatches bitmap recognition
   via 4fc9e8 or buffer processing via 5554a4. Direct buffers use 4fcab4.
   An accessible zero-offset array or a copy of remaining bytes uses
   4fca68. 4fcb00 parses the response. 5568c8 → 4fcb48 closes a nonzero
   handle and zeros it. These five JNI calls match NATIVE_BINDINGS.md.
   No managed declaration for the other three exports was established.

## HA relevance

RC3 custom_components/bm7/config_flow.py:280–375 uses discovered Bluetooth
information, manifest matchers, known-address checks and entry unique IDs.
The setup value to retain is selection and duplicate prevention. Keep HA
discovery independent of Android camera, model and vendor dependencies.
Do not turn the setup list, a decoded address or a sentinel into a fresh
sensor state. No evidence in the traced scanner path retrieves stored
cranking or charging results. No permanent SDK exclusion follows.
