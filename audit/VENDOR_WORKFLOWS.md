# Android account and synchronization workflows

All references are classes.dex code items. Calls were traced offline. Neither the availability of a remote service nor its implementation follows from these observations.

## Feedback and diagnostics

41c610 defaults category to 4. 41c7a4 maps the four options to strings 1–4. Ordinary submit rejects empty trimmed content, empty trimmed email and a failed isEmail check. It removes one empty placeholder from the photo list. 41c768 reads images only for result −1 and request 1. 211400 constructs multipart feedback with category, application and OS context, content, email and two address lists (devices with positive sequence and all devices, including those already in the first list). Empty image strings are skipped. A content URI goes through uri2File, other paths through File. Parts use the photos field. The received-response branch 1c3978 0020–0061 shows success or failure. Only success posts event 29 with the activity email text and finishes.

The category 2 diagnosis prompt enters 186850. It appends device brand, model, Android version, account ID and diagnosis time. It checks fine location. 1c1024 selector 1 on the main looper uses the inner switch at 004b. Steps 1–4 check background location, location service, selected/all devices and adapter state. 5 branches on the adapter result. 6 checks SCAN from API 31 via 224810 and lists connected devices if permitted. Disabled Bluetooth or missing permission goes to completion. 7 starts a nearby scan and schedules 8 after 8000 ms. 8 stops it and checks for Battery Tracker+ ignoring case. 9 presents the report. 41cad4 handles CONNECT, duplicate filtering, device name, address and RSSI. 41ca58 removes callbacks and conditionally stops scanning. 19256c 0195 copies the report to the clipboard. 1b89fc 00c6 validates the dialog email and calls the same feedback presenter with report text and null image list.

Event 29 is not just a screen notification. 40967c 0205–0235 checks connectivity and calls checkLog. 1c3978 default dispatches successful replies to 23825c 026d onward. Non-null data with status string 1 selects vendor file transfer settings and prepares a renamed dated log for transfer. Separately 247838 walks batteries, checks connectivity and log file presence and prepares multipart upload with device and application context, current time and timezone. 193238 default logs response success. Other checkLog call sites include 192c68, 1bb030 and 1947fc. Keep origins and failure paths separate.

## Device writes and queues

416ae0 uses Lh4 selectors 0 for add and 1 for edit. 192e50 0058–009b assigns sequence 1 when the local DAO is empty, replaces the device and returns through AddBatteryActivity.s before checking response success for an error toast. The edit branch logs success and also replaces locally, posting events 26 and 30. 192c68 has local writes in both error paths. Thus local persistence alone cannot establish remote success. Generic Lfd scheduling at 1b300c subscribes on IO and observes on main. 1b3058 clears subscriptions. See WORKFLOWS.md for callback ordering and application error handling.

The service processes the first item in each pending list. The missing-device branch deletes associated pending data by address, removes the current entry and continues. In 1c3308 success is required to mark the item uploaded, replace locally, remove it and call the next service step. Failure does not advance here. 1c30dc logs remaining work on error. This does not prove when another scheduler retries.

Operation | Request | 1c3308 success branch | Payload and effects
---|---|---|---
uploadCharge | 40a1b8 | 0056, selector 4 | Address without colons, test timestamp, loaded and unloaded voltages, ripple and status. Continues h.
uploadCrank | 40a360 | 008b, selector 3 | Address, voltage, duration, test timestamp and status. Continues i.
uploadHistory | 40a554 | 00c0, selector 2 | Day record and data. Continues j. See ALGORITHM_REFERENCE.md.
uploadSync | 40a800 | 00f6, selector 1 | Address, sync timestamp, voltage, SOC, temperature and status. Continues k.
uploadTrip | 40a9c0 | 000c, default | Travel data including GPS handling. Returned trip ID and map image stored before replacement. Continues l.

Lbg paths differ. 1c3e68 and 1c4080 save charge and crank locally before upload. 1c3978 0092 and 00ad mark successful items uploaded and replace them. 1c6644 uses 1c3bc0 for successful history replacement, removal and continuation, with error handling at 1c3b5c. 1c5a5c trip queue uses 1c3308 selector 0. Direct trip edit 41f544 calls uploadTrip in two branches. 2a5bf0 returns result −1 and finishes on either delivered callback without its own success test. Do not translate that into confirmed remote persistence.

## Direct caller verification

direct_sites.py uses Androguard 4.1.3 and saved offsets to check only candidate instruction boundaries. All 35 direct ApiStores interface calls across 17 methods match the preserved register. Twenty declarations have no direct interface call. The apparent getVersion match at 35b078+0061 is inside sget-object at 0060 in a camera library. The second DEX has no matching method IDs. No direct virtual call to 40c600 was found. Do not adopt its ±5 query as a general deduplication rule. No exact literal name of the 20 uncalled methods appeared among linked methods with reflection lookup calls. Computed names, external payloads and native dispatch remain separate questions. A declaration alone creates no HA networking requirement.

The ApiStores annotation directory in classes.dex at decimal offset 8536920 has GET for listDevice and listShow. All other declarations use POST. Only feedback, upload and uploadParkImg are annotated Multipart. These are declaration facts only.
