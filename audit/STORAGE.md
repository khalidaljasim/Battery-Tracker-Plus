# Local persistence

DBHelper 40abf0 opens version 10. 40ac14 creates the following tables. 40ac94 loops from old to new version, incrementing after each switch. 40ad2c through 40ae4c add battery type (default 1), firmware type (default A), firmware version, lead and SOC types (default 1), SOC voltages, version product type (default batterymonitor6), daily records, trip points, GPS address list, battery voltage and scene, sequence and device name, then type and voltage on each test table. Defaults in migration statements need separate checks against newly created and populated installations.

Row | DAO code items | Observed behavior | Remaining check
---|---|---|---
0 | 40ca88,40cbc4,40c600,40c744,40c82c,40c924,40c514,40c590 | Serialized crank databean replaced per MAC and test_time. Separate existence query includes both ends of ±5 stored units. | Prove units and callers before applying a tolerance to HA.
1 | 40c2c0,40c3fc,40bf9c,40c084,40c17c,40be94,40bf10 | Serialized charge data replaced per MAC and test_time. | Confirm timestamp origin and charge completion trigger.
2 | 40e074,40dda8,40df10,40dca0,40dd1c | Null or unknown battery skips write. One serialized live row per MAC. Pending query uses isupload 0. | Check HA restore behavior after removal and restart.
3 | 40b3f8,40b4c4,40bd7c,40bb74,40b298 | Unique MAC, existence-based update or insert, list by id descending, delete by MAC. | Compare migration and cleanup of associated data with config entries.
4 | 40d848,40d9ac,40da24,40daf4,40db68,40d8a4 | Replace by MAC and time. Status 1 reads as uploaded, 0 selected for upload. | Distinguish server acknowledgement from local HA history sync.
5 | 40d104,40d388,40d43c,40d4b0,40d5a8,40d68c,40d710,40d1c0 | Replace by MAC and timeline. Day and inclusive range ascending on text timeline. Latest casts to LONG. Month walks calendar days. | Test sparse history, time shifts and endpoint handling.
6 | 40f53c,40f78c,40f8d4,40fca4,40e698,40eb00,40f6a4,40e8f4 | Unique MAC and startTime. Page by MAC/type, start ≥ lower and stall strictly below cursor or end, descending start, limit 20. Proximity queries use inclusive ±120000 around start or stall. Non-GPS update omits GPS JSON. | Compare journey_archive.py merges, incomplete trips and pagination.
7 | 40cd4c,40ce6c,40ccdc | GPS rows have no unique time key. Inclusive time search skips empty address lists and requires substring containment. Stores position and speed. | Check consent and retention. Avoid importing personal location data.
8 | 4105b4,4106cc,4104c8,410544 | Replace flag, product type and version by unique MAC. | Trace firmware cache invalidation without device writes.
9 | 40e290,40e454,40e570,40e1a4 | Replace per MAC and day with temperature and voltage status. Calendar query selects by date then filters devices. | Verify extrema flags across missing days.
10 | 410028,4101e8,4102e0,4103a0,40ff3c | Replace per MAC and time with mark and rapid acceleration/deceleration. Latest orders time descending. | Reconcile journey event identity and thresholds.

Both test tables also store date string, upload state, type and nominal voltage. Latest is selected by MAC descending test time. Date lists also constrain test_time_cn. Pending selects upload marker 0. Per-device and whole-table deletes exist. Bulk replace iterates inside a transaction, but inner writes catch exceptions, so assess partial failure before asserting atomicity. The existence helper alone does not imply fuzzy deduplication in replace.

HistoryDao 40d5a8 allocates 720 × days placeholders with all three values −1001. It computes a signed integer index by subtracting range start from sample time then dividing successively by 1000, 60 and 2. Negative indices skip. A later row overwrites the same slot. No upper guard precedes set at 0046. The exception path logs and returns the accumulated list. Chart endpoint labels therefore cannot be used to infer an extra sample. Verify caller-supplied end before concluding an overflow occurs.

### Chart range endpoints

424954 passes x as lower bound and w + 86,399,000 ms as upper bound with 2C+1 days through 22d288/22d2b4 to 40d5a8 per address. 23825c selector 19 dispatches the resulting list to 4249e0 and the three series. 40d4b0 uses inclusive text comparisons. For a normal fixed-length window this ends at the last second, excluding the following 999 ms, with maximum slot 720 × days − 1. Multi-day windows spanning a fall clock change can exceed the fixed allocation. A single DST transition day can include next-day data or lose an hour.

At 425930 changing C (0/1/2) sets x to w minus 2C calendar days. Same choice just dismisses. 42517c sets both to the supplied epoch then advances w or backs up x. 4242f0/424418 shift both by one day. In contrast 4247d8 resets w to local midnight, copies to x and **adds** 2C days at 0057. Operand da010002 at 003d is positive, with no negation before add. This inverts the query for nonzero C when reached. 4250d4 with a battery replaces the first address, requests ten history points via 1c5ed0 for connected entries, then calls that reset and queries. No evidence here that every entry to this path has nonzero C. Keep browsing HA archives free of implicit BLE reads.

### Trip pages and totals

2a6c04 renders year or month using 220034/220070 and initializes three type tabs via 298ba0, zero cursor. 2a66ac uses last start or zero. 298d24 year branch sets January 1, zeros hours through seconds, advances a calendar year and subtracts 1000 ms. Milliseconds are not explicitly cleared there. Month starts at the supplied time and adds days in month × 86400000 minus 1000 ms. 298cc4 calls 40f53c for one type with strict stall bound and 40f410 for all types by inclusive start range. 1bb030 selector 14 delivers the pair to 2984c8. Fewer than 20 ends pagination. Adjacent stalls equal to cursor and trips crossing the end can contribute to totals while absent from pages. Unique MAC/start precludes distinct stored rows for the same key.

0140–018e counts types 0/1/2 across all local rows and sums mileage and parsed fees only for the active type. With a non-null TripPageBean, 0195–01bd takes independent maxima of local and supplied totals and counts. This does not imply that every query receives remote data. 2a6abc refresh invokes 4250d4 and the trip query. 2a6648 unregisters and dismisses the popup.

### Test clocks, local retention and lifecycle

1c4080:0055–0058 multiplies the parsed crank seconds by 1000. 40ca88:002b–0033 stores that long unchanged. 40c600 therefore compares ±5 **milliseconds** for these rows. No direct caller found by direct_sites.py. Do not import this tolerance. 19a258 dispatches final charging 0403 to 1c3e68:005c–0076, which uses phone currentTimeMillis divided then multiplied by 1000, independently of the countdown. 40c2c0 stores this unchanged. Same-second acquisitions for a MAC can overwrite one another. 1c5754:009b–00a3 independently timestamps live data with the same truncation. 40e074 requires a known battery and writes data and isupload. 412600 restores voltage, temperature, SOC, status, chart and sync time from RealDao. This does not prove a live connection.

The MAC-specific predicates in removal_probe.py cover tables 0–6 and 8–10. The application 401 branch at 1b2c54:003d–006e instead invokes whole-table deletion for 0–7, without 8–10. Treat both as explicit call paths, not global guarantees that no other writes or deletion can occur. Device data must never be discarded by HA on an upstream error.

Staged result_archive.py retains 256 rows or 16 MiB maximum, reserves 2 MiB for capture and rejects over-capacity additions. Nonzero crank times use event timestamp and payload hash in the kind-specific key. Otherwise it uses UTC receipt and hash. Same timestamp with a different crank payload remains visible as a conflict. Only clean replay candidates with known status are eligible. manager.py:121–152 separates latest, last candidate, validated test archive, schedule and history candidates. It preserves malformed test archives for review and can migrate retained positive legacy captures without assigning current chemistry to past events. History candidate restore here only bounds dictionary size.

Staged __init__.py:61–120 loads polling state and advanced manager, forwards platforms and restores timers. Unload closes the manager before platform unload. When refused or interrupted, reopen restores parking but leaves the stopped history schedule inactive. Store removal is per entry and separate from unload. Production __init__.py lacks these experimental hooks.

### Calendar delivery and upload state

40d848 writes MAC, record date and boolean status. 40d9ac reads textual 1. 18e5fc retrieves pending rows. 1c3bc0 and 1c3308 mark upload success as described in VENDOR_WORKFLOWS.md. HistoryUpload is separate from the daily indicator table. 22d418 sends selector 0 to 22d378:0017, then 40e454 walks every day of the supplied month, selecting by yyyyMMdd and filtering by address membership. Only nonempty lists are inserted. 1bb030:055a–057a updates the dialog only while showing. 1ebf70 returns −1 for absent data, 1 for any selected device with either flag equal to 1, otherwise 0. 194cec:0359–0392 hides zero date and missing status, and sets selected true only for status 0. These display states do not establish a low-voltage interpretation.

### Version, location and event records

19a258:030f–037b combines major and minor/10 and supplies constant flag B and product bm7plus. 18d230 and 2abe8c also write version records from UpgradeBean fields, so cache alone cannot establish observed firmware. 4105b4 replaces by MAC, 4106cc reads it, 1ba8a8 uses zero when missing and 1e7e68 removes via 4104c8. There is no direct 401 purge here. Keep observed responses and offer metadata distinct.

4095cc skips a null fix and either coordinate equal to zero. It serializes Lrx.b addresses, phone epoch seconds and speed truncated after multiplication by 3.6. 40ce6c checks substring containment on serialized text. The device deletion path does not clear this shared table. 1b2c54 does. No collection or external transfer belongs in HA by default.

1c4378:0275–04de emits mark 1 for 0010 and mark 2 for 0100 with two 16-bit motion values from the next word. 0001 and 0011 assign mark 3. 0101 reads epoch then two motion words (16 bits each). At 0496 first <500 selects mark 2 and consumes the motion extension, otherwise mark 3 and the word is reconsidered at the next record. This is a framing threshold. Epoch extensions use signed radix-16 parsing, truncate to minutes, compare to wall time and subtract one minute for even local minutes on the earlier-time path. 03c6 and 045b have fallback time paths. Preserve uncertain anchors.

0564 reverses the points. 0592 onward tracks mark 1 time, consumes motion counts at mark 2 and resets pairing state at mark 3. Without an in-batch start the stop path queries 4102e0. In descending time order a mark 2 or 3 ends search with −1, mark 1 returns its time. 1c5f70 also uses this lookup. 0636–065c normalizes against 40f78c then 40f8d4 (latest start among inclusive ±120000 ms start and stall matches respectively), then 40e9e0 checks existing start < candidate <= stall. 0823 persists point list. Do not infer an actual start from a missing timestamp.

### Production lifecycle

The earlier lifecycle comparison predates patch 01. The production hook snapshots a running timer, closes the manager, then restores it only on refusal or exception. On explicit removal HA deletes only bm7.advanced and bm7.poll_stats scoped by entry ID. HA manages entity and recorder retention. The source removal path is WORKFLOWS.md 1e7e68. No account or deletion of unrelated location records is required by that path.

### Latest event selection

40c744 and 40bf9c at 001c–0048 filter by mac, order test_time DESC and deserialize the first matching crank or charge object. For crank the stored time comes from the payload. Charge time comes from the phone. Keep the HA archive browser ordered by receipt for ingestion review. For crank sensors, prefer the latest positive Android-range event timestamp no later than its receipt. Where no such time exists, label the selection as received_at. If two payloads disagree at the newest plausible time show unknown with a conflict flag until a later unambiguous event is available. Preserve both recordings and this behavior on reload. This is an intentional conservative adaptation of Android replacement semantics.

Phase 3 provenance correction. Both observed TripListAllBean constructors supply a null page summary. See [argument and field evidence](PHASE_3.md). The maxima branch is conditional. The two traced inputs cannot supply remote totals.
