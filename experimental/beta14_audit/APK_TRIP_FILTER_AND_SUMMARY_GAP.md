# Beta 14 — trip filtering and aggregate summaries

Source: directly reopened Battery Tracker Plus 1.4.4 base.apk. SHA256 classes.dex 06940009468eb2c9c3c984311a2ad1a2e20b2c6a705062349ae7055e7ed01c38, classes2.dex 82bbdf589e5d2a2e0c384b43d813521b85ca210319391da3892484dc44d238d6, resources.arsc e47c3490b6be29fa9e6d9ea29acd9f09c528dc48e072063bcb5b9bfbd915627c all match prior audit. Reopened GitHub app_records.py (blob a32368a3231a8e8930aaa46f03fcaacf4e7bc881) and TG2 detail.mjs (blob 6aba61315e9791fcdbe415ce0a3d1354cd515a95) at c186f0fbf90a9970968de909132ea019393d1c0c. Static DEX code-item inspection; offsets are 16-bit instruction positions.

## G14-15 — classification-filtered journey list and aggregate statistics

APK evidence:
- TripDao.lookUpAll 0x40f304, 000d–002b queries trip_table by MAC, formatted start day and type, descending startTime.
- TripDao.lookUpAll20 0x40f53c, 001a–005a queries by MAC, startTime>=?, stallTime<? and type=?, descending startTime, limit 20. This establishes filtered bounded list retrieval; exact UI pagination continuation contract not fully traced.
- Lco1.subscribe 0x298cc4, 0000–0024 invokes lookUpAll20 and a separate lookUpAll, constructs TripListAllBean. List presentation and broader local summary dataset are distinct.
- Lbo1.s 0x2984c8, 0140–018e iterates getAllLocalList, counts trip types 0,1,2; sums getMileage and parsed getTotalFee for the selected type. At 018f–01bd it retrieves optional TripPageBean, and takes Math.max of local and provided total mileage, fee and three counts. At 01be–0236 it passes counts to parent fragment and renders formatted mileage and currency-prefixed total fee.
- This verifies the app's classification counts and mileage/cost aggregation, not that remote maxima represent a correct deduplicated merge. No server response or live APK execution. Do not reproduce remote-max behavior as a local reconciliation algorithm.

Current Beta13: app_records.trip_rows has date bounds and per-row metadata/cost, ascending stable ordering and offset paging; no classification parameter or aggregate totals. report exports selected history/journeys, not aggregate statistics. TG2 exportRun and exportParams expose date and data kind, not classification-aware trip summary. G14-07 calendar/day navigation and G14-09 workbook are prerequisites or related features, but neither specifies aggregate counts by type across the full filtered set.

Acceptance:
- Add explicit All/Unsorted/Personal/Business trip filters and local date range, keeping existing per-trip and export contracts unchanged. Treat absent classification as explicitly unclassified/Unsorted with transparent provenance.
- Aggregate counts by type over the full eligible local dataset independently of list pagination, with matching count for selected filter. Calculate distance and cost summaries only from eligible recorded values. Normalize km/mi for display; never sum currencies together or silently convert currency. Separate totals by currency, show known vs missing values and record count, distinguish zero from unavailable and partial sums from complete totals.
- Respect candidate timestamp provenance, device isolation and G14-08 metadata reconciliation; detached or ambiguous records must not inflate totals. Provide consistent snapshot/revision behavior for paging and summary. Do not use max(local,remote) or connect to manufacturer services.
- Integrate into TG2 journey section and optional workbook summary, preserving existing MiCasa layout and charts. No Bluetooth requests on browsing.
- Test three classifications and missing metadata; multiple pages; mixed currencies and distance units; explicit zero vs missing expenses; candidate/ambiguous journeys; duplicate IDs; inclusive local date boundaries; cross-midnight allocation by documented start-date convention; empty archive; two devices; changed revision and storage migration. These are acceptance requirements, not executed tests.

## Scope
One additional concrete software requirement, G14-15. This is an expansion of trip management, not a new APK configuration ID. No production changes, HA operations, tracker access, cloud requests or regression tests. Bluetooth remains excluded. Existing audit gaps and hardware prerequisites remain unchanged.
