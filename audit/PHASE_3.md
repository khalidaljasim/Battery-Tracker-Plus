# Phase 3 — vendor workflow evidence

## P10-SERVICE · Static implementation boundary

The saved method index records zero code offsets. [Targeted metadata check](static_scope_probe.py) additionally verifies the interface flag and individual abstract flags, compares all 20 pending operation IDs with the 37 declarations and checks interface lists across both pinned DEX files. No packaged class implements or extends ApiStores. No method body exists at these declarations to follow. Retrofit dynamically creates the interface proxy. P9 accounts for the ordinary indexed calls to it. Runtime selection of any remaining declaration is unproven. The contract table and P9 results stand independently of runtime validation. Further static audit of other code requires no phone or emulator.

[P9-REFLECT](REFLECTION_BOUNDARY.md) resolves three getVersion name matches to SDK consumers. api-13 remains partial.

[Recovery comparison](RECOVERY_PATHS.md) leaves api-1/2/3/4/9/10 partial. Session gates and empty UI state establish no login, account recovery or remote list consumer.

[History action comparison](HISTORY_PICKER.md) identifies local sources for chart samples, month flags and export. api-16/17/18/21 still need bound callers and result consumers.

[Phase 4 comparison](ACTION_PATHS.md) reconciles the 20 outstanding declarations with observed actions. Local identity seeding, list refresh and test display do not establish vendor method invocation. All remain partial.

## Follow-up after the event trace

The available additions are Android local consumer evidence and owner screenshots of iOS results and HA archives. No new matched Android runtime invocation or alternative application build was supplied. The identity row api-1 still lacks the triggering handler, bound method 25127 and subscriber. For api-22 and api-23, selectors 8 and 7 in 1e7e68 dispatch to phone DAOs. Success branches 297f38:001d and 2976fc:001e bind to local rendering. They do not select methods 25132 or 25131. See [Phase 2](EVENT_DEPENDENCIES.md).

All six groups retain their existing per-operation blockers in AUDIT_TASKS.json. The offline gate checks the 20 exact method identities against the saved groups and nonempty blocker fields. It does not infer an unused endpoint or prove cloud independence. Reopen only on new evidence connecting a triggering handler to a selected receiver and result/error consumer. Record offsets or sanitized control flow only.

## Contract boundaries

This is a static check of Android 1.4.4. All 20 rows remain partial. Decimal method IDs identify the exact service operation a future trace must select. The [existing caller register](VENDOR_WORKFLOWS.md) covers the direct calls and earlier presenter searches. No new receiver, invocation or recorded transaction was supplied for emailLogin. We compared return types to the application's response reads without repeating the caller search.

The table uses the classes.dex ApiStores annotation directory at decimal 8536920. Inputs are in argument order. Unless marked Body or Part, named inputs are query parameters. The final column is the generic data type inside the observable HttpResponse. A raw envelope has no declared payload type and may still carry data. No defaults, server behavior, clock units, valid ranges or runtime selection follow from this metadata.

| Row | Method ID | Operation | Transport | Inputs | Data |
|---|---:|---|---|---|---|
| api-1 | 25127 | emailLogin | POST | email String, authCode String, imei String, token String | `UserInfo` |
| api-2 | 25144 | sendLoginAuthCodeMail | POST | email String, imei String | `raw` |
| api-3 | 25145 | signInThird | POST | userKey String, idToken String, grantType String, tokenSecret String, name String, token String | `UserInfo` |
| api-4 | 25140 | listDevice | GET | none | `List<BatteryInfo>` |
| api-7 | 25142 | remove | POST | Body RequestParam | `raw` |
| api-9 | 25136 | getShow | POST | mac String | `ShowBean` |
| api-10 | 25141 | listShow | GET | none | `List<BatteryInfo>` |
| api-13 | 25139 | getVersion | POST | serialNo String | `VersionNet` |
| api-16 | 25129 | getAllData | POST | mac String, startTimestamp long, endTimestamp long | `ShareData` |
| api-17 | 25133 | getMoreHistory | POST | mac String, startTimestamp long, endTimestamp long, dataflag int | `HashMap<String,List<HistoryBeanNet>>` |
| api-18 | 25137 | getSyncTimestamp | POST | mac String | `HistorySyncTime` |
| api-21 | 25130 | getBatchStatus | POST | mac String, startTimestamp long, endTimestamp long, dataflag int | `HashMap<String,List<DayItemStatus>>` |
| api-22 | 25132 | getLastCrank | POST | mac String | `CrankVoltBean` |
| api-23 | 25131 | getLastCharge | POST | mac String | `ChargeBean` |
| api-26 | 25122 | calTrip | POST | mac String, year String | `List<MonthItemStatus>` |
| api-27 | 25138 | getTrip | POST | tripId String | `TravelBean` |
| api-28 | 25134 | getPage | POST | mac String, startTimestamp long, endTimestamp long, nodeTimestamp long, tripType String, pageSize String | `TripPageBean` |
| api-30 | 25135 | getParkByMac | POST | mac String | `ParkBean` |
| api-31 | 25151 | uploadPark | POST | mac String, longitude double, latitude double, parkTimestamp long | `raw` |
| api-33 | 25153 | uploadParkImg | POST multipart | Part parkId RequestBody, Part MultipartBody$Part | `raw` |

All 20 verb and path pairs are distinct from the other interface declarations. None of their complete path literals occurs as a substring of a saved linked-method string. This comparison covers only preserved strings. It cannot detect constructed paths, external data or a selection made directly from method metadata. We do not publish endpoint locations or request values.

## Payload readers

The existing 6,376 linked-method records contain ten calls to HttpResponse.getData across seven methods. The getter at 4137e8 returns the data field as Object. The consuming branches disambiguate lookalike results.

* Diagnostic transfers — `192fc4:000f` and `192fc4:0040` follow code 200 tests and cast to FtpBean at 0013 and 0044. `23825c:0271` casts to FtpBean at 0275. `24a11c:003a` serializes the value, then the log path schedules Lfl0 at 0067–006a. Its established source is the checkLog sequence in 1bb030:04c0–04e8. No grant, login or parking response is established by this generic serialization.
* Firmware offers — `1948e4:0009`, `2ac0b4:0009` and `2ac0b4:0019` cast to UpgradeBean four code units later. getVersion instead declares VersionNet. A remote offer cannot set installed firmware.
* Journey uploads — `1c3308:0014`, `1c3308:0135` and `1c3978:006a` cast to TripResult four units later. These read upload acknowledgements, distinct from the page, detail and calendar types.

The counts concern indexed getter calls. They do not cover direct field reads, reflective consumers, discarded bodies, dynamically loaded code or runtime dispatch. Absence of a matching reader cannot justify removing a workflow.

## Verification

Run `python audit/vendor_contract_probe.py "$SOURCE"` with the existing private evidence directory. The probe verifies the DEX hash, signatures, parameter annotations, route comparisons and exact indexed getter locations. No account, network or BLE session is involved.

## Receiver and reflection checks

The handover's beta14-systematic-audit/native_and_reference_audit.json adds evidence independent of matching method names. Its 5,895 type and field records contain 55 ApiStores references. The probe pairs the recorded sources with known calls and checks register operands at those locations. It does not recreate the bytecode inventory.

| Evidence | Count | Interpretation |
|---|---:|---|
| ApiStores class constants | 17 | One shared by the two Lfd proxies and 16 used for inline creation |
| ApiStores casts | 18 | Two at 1b2fac, 16 following inline Retrofit.create |
| Lfd field stores | 2 | b and c at 1b2fac |
| Lfd field loads | 18 | Eight b and ten c |
| Receiver sources at use sites | 34 | 16 inline casts and 18 field loads across 31 methods |
| Matched interface calls | 35 | One field load serves two alternatives |

The extra call is explained by 41f544:0113. The presenter loads b into v4. The test at 0120 selects a path with uploadTrip at 014b or 0190. Both use v4. In 40967c the 033b proxy moves from v1 to v3 at 035c before the range invocation. In 247838 the loaded value is saved from v3 to v17 at 0114 and restored at 014a for the upload. In 1c3644 the Retrofit result moves from v15 to v1 before the cast at 0022. All recorded receiver sources have a known use. The pairing does not prove that no other use or alias exists.

Joining the indexed receiver, external HttpResponse reference and payload-reader methods (41 distinct items) to platform_call_sites.tsv yields two Method.invoke sites. Both occur in Lw1 at 18c34c. The packed switch at 000a targets 0508 for selector 3. Calls 0518 and 0524 read Ld3.d/e at 050c and 051c. The initializer at 18f2d0 resolves android.app.ActivityThread at 000e–0016 and performStopActivity at 0039, with distinct lookups at 0045 and 0058 stored at 004c and 005f. The upload is selector 6 at 0498, ending in uploadTrip at 04d1. These two reflective calls are activity lifecycle work. They cannot supply an emailLogin or trip-query binding.

Both DEX files use format 037. Neither map lists a call_site_id_item or method_handle_item section. This closes that specific metadata lead. Reflection outside the join, runtime aliases, downloaded code and native dispatch remain outside this check. No general unreachability conclusion follows.

## Shared response and failure behavior

References below use classes2.dex for the Retrofit builder, adapter factory and request/response parser. The obfuscated observable and observer, Gson converter and application models are in classes.dex.

1. Both 8daa0 and 8dbc0 install Gson and Lwd1 at 0059–006b. Query arguments follow the existing [checkMac trace](VENDOR_WORKFLOWS.md). 17463c:002a–0031 supplies an empty request body when one is required and no explicit body or form exists. For remove, 17382c:0001–000b converts a supplied body and sets it, with a null argument taking the parameter error at 0036. For uploadParkImg, 173e18:0000–0010 and 1741dc:0000–0005 skip null parts individually. A non-null named part passes through the converter and a non-null raw part is added directly. This does not establish acceptance of an empty multipart request.
2. The declared types select the Observable test at 8ddf0:002d–003b. Its upper bound at 006f is the application HttpResponse, distinct from both special wrapper branches at 0077 and 008f. At 00a7–00ad the body flag is set. 8e014 stores it in c. 8df64 builds Lng selector 2 for execution and selector 0 for body delivery. Construction alone does not subscribe.
3. At 1c7b08 selector 2 takes the default arm, clones the call, signals subscription and executes it. Cancellation checks at 001a and 0026 gate delivery and completion. Uncancelled upstream errors reach onError at 0041. Selector 0 enters 0061 and subscribes through Lmg.
4. OkHttpCall.parseResponse 173430:001d–005f treats HTTP 200 through 299 as successful. 204 and 205 close the body and return success with null body. Other successful responses enter conversion. 5dafd0 reads through the Gson adapter and checks END_DOCUMENT, throwing for trailing input. The converter closes the body on normal return and its cleanup path. Other HTTP statuses produce a buffered error response. Lmg at 1c7a48 forwards the successful body to onNext, or records termination and delivers an exception through onError. 1c79e4 suppresses later completion after termination. No safe app handling of a null response follows from transport success.
5. HttpResponse.isSuccess at 4137ac compares the **application code** with 200. When Lbd is actually subscribed, 1b2c08 dispatches to the subclass before testing success. Application code 401 can reach the preference and DAO cleanup in 1b2c54. HTTP 401 follows the transport error branch. Lbd.onError at 1b2bb4 does not itself invoke that cleanup. No specific subscriber or override is established for these 20 operations. HA must preserve local settings and archives across network failures.

## Six evidence groups and HA implications

Each row retains its own trigger, selection, subscriber and failure requirements in AUDIT_TASKS.json. These are constraints on interpretation of known data. Final relevance decisions for the unbound workflows remain open.

* **Identity (api-1, 2, 3).** Both sign-in methods declare UserInfo. The code request declares a raw envelope. In the saved type/field index no reference to UserInfo outside its model establishes a consumer. The only direct accesses to HttpResponse.data are its own getter and setter. Even the generic reader at 24a11c deserializes FtpBean at 004e–0054. Look for a specific event selecting 25127, 25144 or 25145, then a subscription with account effects. Keep credentials out of local setup.
* **Devices (api-4, 7, 9, 10).** The two list methods take no arguments and have identical result types. The observed DAO list cannot distinguish them. Both external ShowBean type operands are local allocations (411b64:000b and 1ba8a8:00e9). getShow and the established addShow share a result type. The raw remove envelope gives no deletion semantics. Require an actual operation selection and observe slot, device and data persistence separately. Keep HA visibility and removal separate.
* **Firmware (api-13).** VersionNet stores serial number, firmware type and firmware version. 415a6c returns zero for an empty version string and otherwise calls Float.parseFloat with no local catch. There is no external VersionNet type or field use in this index. Require evidence of a serial-bound request and a consumer before interpreting a response as installed firmware. Never convert a missing observed tracker version to a zero reading.
* **Records (api-16, 17, 18, 21, 22, 23).** ShareData field signatures distinguish lists of ChargeBean, CrankVoltBean, HistoryBeanNet and TravelBean (class ordinal 2711, getters 414480–4144c8). The history map contains HistoryBeanNet objects. At 413410:0000–0024 empty chartData returns null. Nonempty data is decoded by Gson using the class-2699 token for a list of HistoryBean, with no local catch. Existing voltage and power fallback rules apply to those model getters. Equality at 413514 compares voltage, power and temperature after identity and class checks. It omits sample time and device address. DayItemStatus compares recordDate at 412ca8. Do not deduplicate HA archives with either equality test. HistorySyncTime (2701) holds a MAC and a long syncTimestamp. No external type/field references to ShareData, HistoryBeanNet or HistorySyncTime were recorded. The two last-test lookups remain local (1e7e68). Establish flag meanings, map keys, units, timestamp provenance, merge order and errors from an actual consumer before any import. No evidence authorizes using syncTimestamp as a tracker clock anchor.
* **Journeys (api-26, 27, 28).** The two saved TripListAllBean construction paths pass null for TripPageBean. 298cc4:0020–0021 supplies zero in v2 between the local DAO lists. 298c00:000f–0010 supplies zero in v3 between two empty lists. 415208:0005 stores the argument and 4151c0 returns it. 2984c8:018f–0193 skips the maxima branch on null. The non-null logic is real, but these inputs cannot exercise it. The saved external TripPageBean references are precisely that field write and read. Require a populated producer plus a bound subscriber to attribute any totals to getPage. Keep calendar, detail and page requests distinct.
* **Parking (api-30, 31, 33).** 288330 constructs a ParkBean from the battery record and optional last trip, independently of the declared lookup. Neither the local coordinates nor an uploadParkClock action proves a location or image submission. Require three distinct request selections and their respective results. No implicit permission to acquire or transmit position or images follows.

Run `python audit/vendor_dispatch_probe.py "$SOURCE"` to check the saved references, switch and register operands, error branches, response casts and selected model data directly against the two verified DEX files. These are static probes. Neither the Android runtime nor any server was exercised.

## P9 evidence stop · Android 1.4.4

**P9-OBSERVER.** At 1d64a8:6f–79 the reflective lifecycle registrar requires
a runtime Lv21 annotation. The observer caches class metadata at 3a3c7c,
then 3a3cc8 dispatches the specific event followed by ON_ANY. The saved
linked set contains 490 classes and 904 method annotation entries. Only
BannerViewPager matches. ON_DESTROY (49509) and ON_PAUSE (49512) call h
which conditionally removes a handler callback and clears the flag at
5d5f5c. ON_RESUME (49514) calls g at 5d5ecc which checks attachment,
item count and state before posting the delayed task and setting the flag.
These are UI timer operations. No HA equivalent needed. This check does
not cover unindexed parents or prove that any callback ran on a device.
Replay with observer_probe.py.

**P9-PROXY.** The earlier register pairs left aliasing open. The new
proxy_flow_probe.py follows each indexed source across normal, switch
and conservative handler edges, including copies, overwrites, branches,
argument positions, object stores, throws and returns. In 247838 the
wide result at 119 replaces v2 and v3 before the timezone call. The v17
copy still reaches the upload. Across 32 code items the 17 class constants
supply 18 create calls. Two results are stored in Lfd.b/c. The other 16
and 18 field reads supply 35 receiver calls to 17 distinct methods.
No additional argument, return or storage path emerged. The invoked ID
set is disjoint from all 20 partial declarations. This bounds ordinary
register flow from these indexed sources. Reflective field access,
runtime-generated selection and other unindexed sources remain outside it.

**Reopen by evidence only.** For any of the six groups above, accept a
previously unseen source path or a sanitized same-build Android trace that
links the triggering action, ApiStores operation ID or exact signature,
argument roles, subscriber and success/error effects. Record only control
flow, never payloads, tokens or identifiers. One trace can cover several
operations if each binding is explicit. A matching unbound method name,
an HA diagnostic, or another general reflection pass cannot resolve them.
Do not classify these as unused or complete. FINAL remains gated.
