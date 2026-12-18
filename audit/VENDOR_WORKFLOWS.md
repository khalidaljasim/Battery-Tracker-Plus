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

## checkMac (api-0)

Method 25124 in classes.dex has three String parameters. The ApiStores annotation directory at 8536920 decimal declares POST and Query(mac), Query(method), Query(typeCode), in that order. Each has only its value element. In classes2.dex the Query annotation default for encoded is false (VALUE_BOOLEAN 0x1f). ParameterHandler.Query.apply 17414c skips null inputs and null conversions. RequestBuilder.addQueryParam 1749a0:0028–002e uses addQueryParameter for false. Thus these are URL query parameters on POST, not fields in a JSON body. All three callers pass the method label and a fixed type identifier. Do not copy credentials, identifiers, URLs or header values.

- 193e58:0033–004f supplies the scan object's raw MAC field. 41986c:0031–009d uses trimmed uppercase 12-character input. Colon formatting is for validation and DAO lookup, with the original normalized input passed to the interface. Both use Lfd.c from 1b2fac and selector zero of 1947ac. 1b300c schedules IO and observes on main. 1948e4:00af–00bd compares the literal string 0 to valid and negates the result. Only that exact value blocks. 419c0c opens AddNo2Activity on true and displays a message on false. 1947fc:0009–0017 invokes base error handling then passes true before separate diagnostic handling.
- 19a258:03a3–03ec is a separate connected-device workflow. It uses the device address and captures a response-field comparison via 1c37a0. 1c3e18 retries the observable once on error and uses IO for both subscription and observation. 1c3804 branches on application code zero versus nonzero, independently of valid. Nonzero invokes the device lock path and notification. Zero, offline and terminal error paths conditionally invoke the unlock path depending on the captured comparison (1c37c4 on error). This records Android side effects only. HA must not reproduce these controls.

Both use Led1.b (classes2.dex 8dbc0). The interceptor 8d768 adds metadata while retaining method and body, proceeds at 0130 and inspects the response. Gson and the observable adapter are registered in the builder. Factory 8ddf0 and adapter 8df64 select the body observer for this response type. In classes.dex 1c7b08 executes the cloned call, forwarding uncancelled failures. 1c7a48 delivers a successful HTTP response body via onNext, and unsuccessful HTTP via onError. 1c7a08 forwards upstream error before termination. 1b2bb4 logs and invokes the attached view error callback. A delivered application envelope instead enters 1b2c08, which dispatches the subclass before isSuccess (4137ac compares code to **200**). Failure then enters 1b2c54, including application code 401 cleanup. A raw HTTP 401 alone does not enter this envelope cleanup. No server behavior or device state was tested.

## emailLogin (api-1, partial)

The saved presenter trace in classes.dex shows Lfd.<init> 1b2fac:0005–001d passing the same ApiStores class to Retrofit.create twice. Led1.a supplies the proxy stored in field b and Led1.b supplies c. Neither assignment selects a service method. The saved caller and callback traces do not bind emailLogin to either field.

The single alternative was to follow the proxy itself in classes2.dex, using four existing code-item offsets.

- Retrofit.create 176b0c:0000–0014 validates the interface and installs Retrofit$1 through Proxy.newProxyInstance. The optional eager path in 177160:0050–007c loads eligible method metadata at 0076. It never invokes a service operation.
- Retrofit$1.invoke 1766d0 has six registers and four incoming words. The caller supplies the Method in v4. The reflective invoke at 0008 belongs to the Object branch. Default methods take 001c. For ordinary service calls, 0025 passes v4 to loadServiceMethod, then 0029 invokes the returned ServiceMethod with the proxy and argument array. This path consumes an already selected method. It provides no evidence that the app selected emailLogin.
- Retrofit.loadServiceMethod 177050:001d–0020 covers annotation parsing. Its catch-all target 002a removes the cache entry at 002d and rethrows at 0030. The proxy handler has no catch block. This is synchronous failure before an observable is returned.
- The saved classes.dex Lbd observer trace separates onError (1b2bb4:0019–001d calls the attached view if present) from response delivery (1b2c08:0009–001a dispatches the subclass before checking success). Application code 401 enters cleanup in 1b2c54. No subscription connects this observer to emailLogin in the supplied traces.

Missing evidence is an application call site or captured indirect invocation binding the emailLogin Method to an ApiStores receiver, followed by the result subscription and concrete failure handler. No login fallback, exclusion or reachability conclusion follows. The shared proxy cannot establish a caller for other account methods either.

## sendLoginAuthCodeMail (api-2, partial)

One targeted lookup in the saved AG_Master_Audit/method_evidence.jsonl matched mail and code-request terms against owners, methods, calls and strings. The saved parameter labels email and imei help distinguish candidates but identify no trigger. In the matched traces, 41c7a4:0047 checks a feedback address (see Feedback and diagnostics). 1b89fc:00d8 checks an address before addShow at 01ed. The log-mail string at 247838:0091 occurs on the file upload path at 014d. None binds a code request to an application event. The email field pair at 415694/41573c only reads and writes GrantsBean.email.

Missing evidence is a handler selecting sendLoginAuthCodeMail and the subscriber or continuation receiving its reply. Neither a send/resend action nor any result, cooldown or error UI is established. The shared api-1 observer cannot identify that recipient.

## signInThird (api-3, partial)

The next ready row was checked once in the same saved index using sign-in, provider and grant terms. Matched classes.dex bodies 4156ac/415754, 4156f4/4157b4 and 41588c/4158bc are field reads and writes for grantType, userKey and grants respectively. 57ef54:0002 delegates to the analytics overload at 57ef70, whose branches call the analytics component at 0029 or 003f. This does not establish a provider callback invoking signInThird.

Missing evidence is the provider result handler selecting this operation and its response consumer. Account persistence, failure handling and any link to emailLogin remain unresolved. These findings are limited to the preserved evidence and do not establish that either endpoint is unreachable.

### Device add/edit serialization and relevance

Targeted classes.dex trace 416ae0:007a–00a4 chooses by isNewDevice. Both paths obtain the profile list and reverse it for the request at 00b1–00b5 and 0176–017a. MAC loses colons. deviceName, batteryVolt, scene, type, leadType, firmwareVersion, firmwareType, socType, socVoltages, avgFuel, fuelPrice and seq accompany it. The three type integers are boxed, seq and fuelPrice go through String.valueOf, and the reversed list is itself Gson JSON embedded as a property. Never reverse the user's stored descending HA calibration curve for this remote representation.

At 0136/01fb the outer object is serialized. Liv1.n 2ae3fc:0002–0052 uses X.509 public key input, UTF-8 bytes and a platform RSA cipher with PKCS1 padding in 245-byte segments. Block outputs accumulate. An inner exception at 0039/004a leads through 004c to the accumulated output. The tail uses Llc encoding (1b0958 alphabet tables, 1b0cf8 bit packing) and UTF8 text. Exception path 00d0–00d4 returns the zero-initialized reference. This is static source interpretation only. No keys, identifiers, encoded requests or endpoint interactions are needed. 4083e0:0003 stores the result in RequestParam.jdata. The parameter annotation table 8536920 marks the sole parameter of both 25120 and 25126 as Body.

Local outcome follows 192e50/192c68 above. For edit, 1b9f0c:001a–001c routes event 26 to 005c. BatteryInfo.equals 411d50:0013–001f compares MAC ignoring case. Only a match updates the displayed device, including name, chemistry, curve, voltage and scene at 0070–00bc. HA uses a stable entry and registry identity with case-insensitive duplicate detection, without replacing a saved identifier. The remote envelope adds no required local representation. Keep vendor sync deferred. Server-side acceptance and unseen indirect subscribers are outside this client trace.

### Local device list and removal alternatives (api-4, api-7)

The confirmed list UI path in WORKFLOWS.md uses 1f7430:0011–0037, with Lpw selector 1 on IO and Lue selector 5 on main. The DEX switch at 1f41c4:0002 targets 0018 for selector 1. It reads BatteryInfoDao.getBatteryList, calls 1f7a44 and emits the list. At 1bb030:000c selector 5 targets 0587. A nonempty list is displayed via Lod.q and MainActivity.s(false). Empty input installs the empty view, clears the adapter list and calls s(true). The stored-session gate does not prove a request. The deletion confirmation 1a1548 → 1e7e68 → 1c2680 posts event 27 and reloads through that same local list. The other Main handler at 411538 also reads the DAO as described in WORKFLOWS.md. Neither path binds a Retrofit method to listDevice or remove. The missing links are a selected method, concrete subscriber and error route for each. Do not infer server deletion or a permanent exclusion.

### Crank and charge synchronization (api-24, api-25)

1c4080:00b9–0170 and 1c3e68:0076–0100 save the local event before attempting submission. Both send a compact address, status and timestamp. Crank includes voltage and duration with chartData in RequestMultiParam. Charge uses RequestParam with loadVolt, noloadVolt and rippleVolt. Service resubmissions use the same fields at 40a360 and 40a1b8. No credentials or requests are required for review.

1c3e18 subscribes and observes on IO with retry(1) on stream errors. 1c38e0 passes a null view. Lbd 1b2c08 dispatches a delivered response before its failure-code hook. Lyf selectors 0 and 1 at 1c3978:00ad and 0092 only mark uploaded and replace on success. Both resolve to the immediate return at 1c3940:0008 for a failure code (packed targets +6 from 0002). Inherited 1b2bb4 logs an exhausted stream error. Neither failure erases the local record.

Connectivity change at 19bd6c:0047–006b requires connected network and nonempty saved session. It submits Lw2 selector 6. The packed switch at 18e5fc:000a targets 0194. This is a recovery trigger independent of the immediate post. It loads the unsubmitted charge list into v1 and submits h only if nonempty. At 01be–01c8 the crank list is v2 but the size check reads v1 again. An empty charge list can therefore suppress a pending crank retry. The helper i also returns on an empty crank list. Do not couple these queues in HA.

409154 uses retry(3) on IO. Lvf 1c3308 selectors 3 and 4 mark, replace, remove and continue only on success. A missing owner takes the separate deletion path above. Failure codes terminate at 1c32f0. Exhausted transport errors log remaining work at 1c30dc, and caught synchronous errors return at 40a360:00d3 and 40a1b8:00ad. No guarantee of eventual delivery. HA keeps per-entry archives and independent event classes without remote replication or Android queue deletion.

### Display slot changes (api-8 and api-11)

The confirmation listeners at 1b989c:0210–0215 and 1bf808:00cc–00cf lead to 1b89fc:0143 and 1bacec:008f. Each takes the first checked BatteryInfo whose seq is nonpositive. With none there is no request. The first assigns 2, the second takes the chosen slot from Lse.b (1bacc4:0006). Both replace locally, post 36 and initialize real-time state. The first updates its parent, the second replaces the local slot. Both send a colon-stripped mac and seq to addShow at 01ed and 0137 respectively, then post event 47 with the original address after dispatch. Posting is independent of delivery.

1bfb68:0048–004e binds the removal dialog. Ler1.onClick 29f6bc:0007–001c has a dismiss-only route and another calling Ldr1.b after dismissal when attached. 21c820:0015–0065 resets seq to zero, replaces the row and counts positive sequences. Exactly one survivor is assigned 1 and triggers event 21. The handler posts 36, clears the slot at 007f and updates the view. At 00c9–00f2 it sends compact mac to removeShow. This removes a display selection while preserving the tracker record.

All three submit through 1b300c. 19321c captures the view and tag. Packed targets of 193238:0002 for tags 4, 2 and 3 are 0060, 0094 and 007a. They log isSuccess and return. The inherited 1b2c08, 1b2c54 and 1b2bb4 handle failure codes including 401 and transport errors as above, without undoing the slot write. Retain independent HA config entries and the registry. Do not delete a tracker to hide it or impose Android slot numbering. getShow and listShow have no observed dispatch on these saved load and edit paths. Their indirect callers and subscribers remain open.

### Firmware offer and device information (api-12 to api-15)

The saved ApiStores parameter metadata for checkUpgrade names mac, vflag, vm, method, typeCode and ptype. The three call sites use the same query operation and fixed product code. All check the float32 2.2 minimum and substitute a null flag for case-insensitive bm7plus. They differ in the source of vm.

- 19256c:000c–0059 uses UpgradeSingleActivity.m to look up the cached version. The cache gates the query but PC 0047 sets argument v8 to the literal string 1. There is no connection test inside this branch.
- 2ac124:0007–0067 requires a connected handle and a cached version, which it stringifies at 003f–004b. Both presenter paths use 1b300c. Both selectors at 2ac0b4 pass a non-null UpgradeBean and address to Lpi0.d. This occurs before the shared application error check. The single-screen handler 41eb34 rechecks connection, falling back to the stored display on disconnect. Empty data gives no offer. Transport errors use the inherited view error path.
- Event 7 at 40967c:0310–0369 uses the supplied VersionBean, including its version string, and 409154 retry(3). 1947d4 selects tag 1 with no view. 1947fc:0005 delegates the exhausted error to the base observer. In 1948e4:0007–00a8 non-null data is subject to the five-day guard described in PROTOCOL_SPECIFICATION.md. With Main on stack, post 28. Otherwise notify with ID 101 and a pending intent for the single or multi screen. These callbacks do not persist an installed version. See the separate post-transfer writers in STORAGE.md.

getVersion has serialNo query metadata. None of those paths binds that declaration. Keep api-13 open for an actual selected method and subscriber. Preserve the local observed version independently of any remote offer.

19a258:038f–039e and 03ec–03f9 reset location fields and submit separate tasks on the version path. Event 30 at 40967c:007f–0094 likewise resets service coordinates and submits the edit task before the separate connection check. These network workflows check connectivity before registering location listeners. The provider restrictions and possible missing callback at 21c4e8 are recorded in WORKFLOWS.md. Each callback calls 21cc6c and copies non-null coordinates. A null callback argument leaves the existing fields in use. A missing callback cannot be treated as delivery.

- api-14 uses Ltf 1c2890/1c28b4 and Lwf 1c3620/1c3644. At 0097 the query carries the method, supplied MAC, app version code, OS release, app version name, firmware float text, type code, brand/model, longitude, latitude, empty address and device prefix. It uses the secondary client, 1c3e18 retry(1) and Lk4 tag 6.
- api-15 uses Luf 1c2900/1c2924. Lo7 tag 6 dispatches Luf tag 0 at 023a. It looks up BatteryInfo by VersionBean address and returns if absent. It combines the device profile with version and flag from that observation. Lo7 tag 11 dispatches Luf tag 2 to 0043 with the edited BatteryInfo, including its saved firmware fields, battery voltage and scene. Shared data includes compact serial, type code, nickname, chemistry, lead and SOC types, serialized curve, Bluetooth name, phone metadata and coordinates. This is a profile submission. The two paths serialize JSON, transform via Liv1.n, wrap RequestParam and use the primary client. The edit branch calls uploadSoc at 01a4 via 409154 with tag 7. The version branch calls it at 03a6 via 1c3e18 with tag 5. Luf tag 1 instead branches to 01b3 and does not dispatch these submissions.

193238 selectors 5, 6 and 7 log non-null code-zero responses. Each has a null view. Failure code handling and exhausted transport errors follow 1b2c08, 1b2c54 and 1b2bb4. No branch establishes a tracker write or a successful profile readback. Keep local HA preferences and diagnostics independent of uploading identifiers, location and configuration. dispatch_probe.py checks the selected dispatcher targets, cross-queue register mismatch and literal vm operand against the original DEX.
