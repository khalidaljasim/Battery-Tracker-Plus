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
