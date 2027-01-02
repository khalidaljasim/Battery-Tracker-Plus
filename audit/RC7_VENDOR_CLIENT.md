# RC7 sync.5 vendor client support

[RC7 sync.6](RC7_RECONNECT.md) · The following sync.5 account is historical. A provider can now explicitly authorize reconnects for a saved profile. Without that scope the one-time behavior below remains unchanged.

[Independent connected check](RC7_VENDOR_CHECK.md) · The independent checker can record a server response without a provider binding. Device authorization remains separate.

[Connected client dependencies](VENDOR_WORKFLOWS.md#connected-client-dependencies) · The Android service location is bundled. The region-entry session check does not prove a separate account requirement. This build still needs a registered client to perform authorization.

Source `0e4c3c024f8dc77c190bbe514bdf37eb95f539bd`, dashboard `bb2d32383031fa6d`. This is an offline candidate. The last reported installation remains sync.4. Installing this branch alone cannot authorize either tracker.

[Android identity](ACTION_PATHS.md#identity-evidence-for-the-connected-check) · The vendor binding described below is a requirement of the HA implementation. The APK does not establish that the manufacturer requires a separate client registration, developer account or API key.

## What changed

The previous internal approval callback accepted a Boolean and armed the reply window before the network decision. The new startup path uses the connected-device [checkMac contract](VENDOR_WORKFLOWS.md#checkmac-api-0). It separates the vendor decision, the adapter call and the tracker's reply. The [Android evidence](RC7_AUTHORIZATION.md#enrollment-and-saved-bikes) distinguishes enrollment from reconnect. A local profile review, a successful normal poll and a cached version response grant no permission.

| Stage | RC7 behavior |
|---|---|
| Registration | Trusted HA integration code can bind a client to one loaded entry. Without it, review stays local and apply stops before Bluetooth. No client ships with this build. |
| User review | Profile apply requires the existing administrator review and one-time confirmation. The dashboard explains address disclosure and clock changes. Removing the binding invalidates pending reviews. |
| Connected check | Require a fresh version on the same connection and a matching entry address. Set the clock once. Perform the authenticated HTTPS POST with mac, method and typeCode as query parameters. One transport retry is allowed within five seconds. Redirects are disabled. |
| Decision | Only a successful HTTP response with integer application code zero advances. The enrollment valid field has no role here. Refusal, missing code, unavailable service or an invalid reply withholds the profile. The clock may already have changed. |
| Device decision | Pass the connected client and fresh version flag to the vendor adapter. Require adapter acceptance and a zero D15502 during this stage. An earlier zero while waiting for the server cannot release the profile. The protocol has no verified transaction identifier, so a delayed response during this stage cannot be attributed with certainty. |
| Continuation | Retain existing profile response, history preflight, crank capture, archive and return to live checks. A profile reply cannot establish applied settings. |

## Client binding required by this HA build

The Python registration point is `custom_components.bm7.advanced.register_vendor_client(entry, *, session, endpoint, type_code, authorize_device)`. It returns a removal callback. The supplying integration owns its authenticated, signing-capable HTTP client and closes it after removal. The client must support asynchronous POST context management and JSON responses. The HA binding takes an endpoint and product type from its caller. The asynchronous device adapter receives the current Bluetooth client and the observed version flag. It must use the existing notification subscription and return true only after submitting the authorized transaction. The tracker status must arrive through the normal Bluetooth notification path. HA action arguments cannot supply clients, credentials, endpoints, status or raw commands.

There is no verified manufacturer client, signing provision or supported device adapter in the available artifacts. No application credentials, private signing material, lock or unlock commands are bundled. The Android early action, offline fallback and refusal side effects are excluded. Scheduled and manual reads do not initiate setup. There is no new vendor request on a normal poll. No claim of automatic startup parity, firmware acceptance or cranking recovery follows from this work.

## Independent verification

The next dependency is an authenticated manufacturer integration for the connected check and device operation. Verify its request and device behavior in a vendor test environment before enabling it on either motorcycle. Keep authorization, physical event retrieval and charging acceptance separate. No HA installation is recommended for this change alone.

## Offline results

The package and sync.4 upgrade rehearsals passed on HA 2025.1.4 and 2026.12.2. The rehearsals preserved all 24 sensor IDs per entry. The existing unsafe source-only downgrade remains reproducible. Restore matching storage, configuration and code together if recovery is needed.

Repository tests 71/71 including 17 startup tests, simulated polling 18/18, component tests 51 per environment, Node 10/10 and the nine-action browser check passed. The vendor endpoint was mocked. Physical results remain 0/10. Legacy workflow coverage stays at 155/176 and the static audit at 52.621% with all six category deltas zero.
