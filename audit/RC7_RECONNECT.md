# RC7 sync.6 saved-bike reconnect examples

Source `a93c188`. The last user report shows sync.4 installed on Ducati and Honda. Sync.5 added a provider for one-time setup. The standalone checker is separate. Sync.6 extends the integration to run startup before history during manual and scheduled cranking sync when a trusted provider is authorized for that bike and profile. No provider ships with this branch. Installing it by itself leaves sync read-only.

## Nine examples

The Android column describes static paths in Android 1.4.4 build 29. The HA examples use simulated inputs. Neither column is a recording of a motorcycle.

| Step | Android example | HA sync.6 example |
|---|---|---|
| Version | A version response reports 2.1 and a zero flag. The app also has a nonzero branch. | A fresh reply supplies the flag on this connection. Both flag cases reached the online check in tests. |
| Clock | Version handling sends the phone's current Unix time. | A scoped reconnect sends HA time once, even after a retry of the server check. A response cannot prove the time was applied. |
| Installation identity | First launch can create a local identifier. Later launches can reuse it. | The mock session belongs to one HA entry. A tracker address identifies the bike, not the Android installation. No Android identity is cloned. |
| Request metadata and signing | A shared interceptor adds metadata and reads the local identifier. The evidence does not establish which server checks are mandatory. | The registered HTTP client handles authentication. The simulated client uses no signing keys. Signing acceptance remains untested. |
| Connected request | After a saved bike reconnects online, checkMac receives the connected address, method and product type as POST query parameters. | A simulated HTTP 503 followed by HTTP 200 makes two HTTP attempts with one clock submission. The independent checker remains a separate single request. |
| Server decision | Application code 0 takes the connected success branch. The enrollment valid field has a different purpose. | A simulated code 0 with valid equal to string 0 proceeds. Code 1 with valid equal to string 1 stops before device authorization. |
| Device authorization | The Android callback can change device lock state. A zero device status routes to the profile step. | An authorized adapter and a fresh zero status are both required. A missing status stops the session even after server approval. No lock commands are provided. |
| Offline or terminal error | The app takes conditional fallback branches based on earlier state. A transport error differs from an application refusal. | Two simulated network errors yield authorization_unavailable. The session stops before profile and history. No offline grant or refusal side effects are reproduced. |
| Profile and sync | A profile response with the continuation flag leads to history on this path. | For a saved 12 V LiFePO4 profile, the response releases history, cranking and live telemetry on the same subscription. A profile response cannot establish readback. |

## Reconnect ordering

The [Android probe](rc7_authorization_probe.py) traces the version comparison into the connected callback and checks both of its readers. The address captured by the callback is also the address sent to the service. The observable at 19a258 +03d6 and that callback reach the same subscription through 1c3e18, which schedules work and delivery on IO and allows one upstream retry. The saved Boolean and the returned application code are distinct inputs. Enrollment uses a different callback.

Android can initiate a device action before the web result. The notification handler processes a device status separately. There is no single guaranteed arrival order across the network and Bluetooth. Static control flow does not establish that either tracker sent an early response. Sync.6 deliberately opens the device reply window after the web decision. Unsolicited statuses cannot authorize a profile write.

[One controlled regression](../tests/test_rc7_startup.py) runs both version cases with a scoped simulated provider. It suppresses all default status fixtures, holds the web approval and synthetic crank constant, and moves exactly one device reply. Each run starts with an empty archive.

| Reply arrival in HA simulation | Status observed | Setup result | Stored crank events |
|---|---|---|---|
| During the pending web request | zero | authorization_missing | 0 |
| After web approval and adapter submission | zero | profile_response | 1 |

The first row stops before a crank request. It cannot directly explain the earlier sync.4 reports of empty crank headers, which required a crank response. The second row demonstrates the synthetic success path. It does not establish server acceptance. To compare a physical session, correlate the order of the version, web decision, device request and response, profile response and crank read on the same connection. Raw identifiers and credentials are unnecessary.

## Simulated HA action results

The packaged [component test](ha_component_probe.py) calls the registered read_tracker action three times in sequence with a fake authenticated session, simulated adapter and Bluetooth replies. The first two attempts use the same approval and profile response.

| Input | Result | Saved count after attempt |
|---|---|---|
| Empty crank reply | no_data_candidate, live request issued | 0 |
| Positive synthetic crank, 11.00 V and 300 ms | end_marker_candidate, fresh live measurement received | 1 |
| Application refusal | authorization_denied, no profile or crank request | 1 |

The [two-entry tests](../tests/test_rc7_startup.py) separately exercise repeated scheduled reconnects for both version flags, simultaneous refusal and peer success, stale status, changed profile, client removal, timeouts and transport errors. The voltage and duration are synthetic. The positive input is supplied by the test. This does not show that authorization changes a real empty reply.

## Scope and limitations

A trusted integration can bind a provider via [register_vendor_client](../custom_components/bm7/advanced.py). Only supply reconnect_profile_sha256 after approval for repeated address disclosure and clock and profile submissions on that entry. It is a fingerprint of the approved profile, never an authentication credential. A changed profile blocks that scoped sync before clock or HTTP. Removing the runtime binding restores read-only sync. Existing bindings without the new parameter retain one-time setup behavior. Ordinary polling and guided charging are unchanged. Each sync holds the entry lock and starts a new subscription. The connected call can retry once on HTTP, transport or JSON decoding error within the existing five-second budget. No device change is retried in the session. The clock may already have changed on refusal.

See the [saved-bike path](RC7_AUTHORIZATION.md#enrollment-and-saved-bikes), [installation identity](ACTION_PATHS.md#identity-evidence-for-the-connected-check), [Retrofit and retry branches](VENDOR_WORKFLOWS.md#checkmac-api-0), [startup ordering](RC7_STARTUP.md) and [sync.4 installation evidence](RC7_DIAGNOSTICS.md). The reconnect binding is an HA design decision. No separate developer account requirement is established. A working client and authorized adapter are still missing. Server acceptance, physical status delivery and availability of a stored crank remain unverified. No installation is recommended on these simulations alone.

## Offline validation

Repository tests passed 88/88, including 28 startup cases. The packaged component passed 52/52 in each of HA 2025.1.4 and 2026.12.2. The Android static score remains 52.664% with zero change in all six categories. The separate legacy workflow ledger remains 155/176. Physical acceptance remains 0/10.
