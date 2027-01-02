# RC7 independent connected-device check

For a saved motorcycle, does a single HTTPS request from an independent client return the application code the Android connected callback expects? This standalone diagnostic can record that result. It does not install an integration, bind a sync.5 provider, open Bluetooth, authorize the tracker, set its clock, submit its profile or collect events.

## Android evidence and limits

* [Connected caller and client](VENDOR_WORKFLOWS.md#connected-client-dependencies) in Android 1.4.4 build 29. The service takes the online path at 19a258 +03bb through +03d8 after a version reply. The check uses the address from BluetoothDevice.getAddress at 1c1e40 +0037 through +006f and the connected call's method and product literals. Retrofit method 25124 declares POST with mac, method and typeCode in the query. Configuration comes from 263e34 and classes2.dex 8dbc0.
* [Enrollment and reconnect](RC7_AUTHORIZATION.md#enrollment-and-saved-bikes) have distinct callbacks. The connected check tests application code zero. Enrollment's valid field cannot substitute.
* This diagnostic substitutes an explicit user action and owned tracker address for the Bluetooth trigger. It identifies as a Home Assistant compatibility checker and omits Android identity, application signing, retries and device side effects. A different client can get a different result. No evidence establishes how the server enforces identity. The APK offline branch and refusal actions are never performed here.

## Offline preview and optional use

Use a trusted local copy of the audited APKS or its base APK. The loader verifies the package digest before reading fixed metadata. It accepts no URL override. No structural scan is needed.

```sh
python3 -B audit/rc7_vendor_check.py "$PACKAGE"
python3 -B audit/build_rc7_check.py "$PACKAGE" /tmp/RC7-check.pyz
python3 -I -B /tmp/RC7-check.pyz
```

The portable file includes the Python sources and resolved service location and product parameter. Keep it private and outside Git. It contains no APK, device identifiers or signing material. Verify its SHA-256 when transferring it. The preview makes no network request.

Sending is optional. It discloses the selected Bluetooth address and source IP to the manufacturer. The address may appear in server logs. Server-side effects are unknown. Use only with consent for an owned tracker. Run once per bike and enter its verified Bluetooth address privately at the prompt. A noninteractive caller can supply the address as a single line on standard input. Keep it out of arguments, logs and chat.

```sh
python3 -I -B /tmp/RC7-check.pyz --send-once
```

| Output | Interpretation |
|---|---|
| connected_code_zero | HTTP success with integer code zero for this independent request. No proof of a device decision. |
| connected_code_nonzero | A different integer code. The cause is unknown. |
| http_access_refused | HTTP 401 or 403. No application decision inferred. |
| inconclusive | Other HTTP failure, redirect, or unusable response. |
| transport_inconclusive | Connection, TLS or protocol failure. The server may have received the request. |

Record each bike's label, time and sanitized result separately. Exit 0 means preview succeeded or code zero, 1 covers other observations and 2 indicates invalid inputs. Never retry automatically. No result here proves a lock, an unlock, a D15502 reply or a successful crank download. The [integration requirements](RC7_VENDOR_CLIENT.md) remain open.

## Verification

The pinned APKS loaded offline. Six unittest cases cover simulated outcomes for two addresses, preview and input validation, privacy, ambiguous bodies, transport failures, redirects and portable packaging. Separate isolated runs of the portable file used simulated zero and nonzero replies. No vendor or hardware result was obtained.
