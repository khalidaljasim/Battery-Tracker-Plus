# Phase 3 — vendor workflow evidence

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
