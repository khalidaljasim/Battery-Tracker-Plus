# RC7 dependency gate · RC6 baseline dc59fe0

Audit only. [Original behavior](EVENT_REVIEW.md), [send and receive paths](EVENT_ROUTES.md),
[prior comparison](EVENT_FOLLOWUP.md) and [RC6 display](RC6.md) remain the evidence.
This crosswalk indexes the existing 110 adaptation rows in AUDIT_TASKS.json by
primary area. For each ID retain its source evidence, behavior, related IDs,
HA equivalent, limitations and acceptance. Phase 6 is a historical comparison.
Use the later event and RC6 findings here for changed behavior.

## Event decisions

| Boundary | APK behavior | RC6 difference and acceptance gate |
|---|---|---|
| Connection | 1c1024 resets accumulators on setup. 1c5f70 takes address b, 1f77a8+9 looks up the current client via 1f7728 HashMap.get, checks readiness and sends via 1c19b0. | Android looks up the active client by address at send time. This does not enforce identity with an earlier history handle. RC6 opens separate contexts. Reject stale callbacks. No evidence to mandate a shared session. |
| Initialization | [Version, authorization, profile](EVENT_ROUTES.md) include independent online and byte branches, status zero, profile p and a conditional 500 ms continuation. D15508 tests p. | No blind reproduction of vendor setup writes. Direct manual read skips initialization. Hardware necessity unresolved. |
| History | Ten-record preflight. Positive count can cause a second ordinary transfer, zero can go directly to completion. v suppresses and w redirects before D15503. | RC6 uses bounded history, a running schedule, opt-in, eligible or unknown profile, no guided test and clean response. Distinguish zero count from bounds violation and failed cleanup. |
| Alert gate | 1c4080 calls alert helper after DAO processing. 194118 can also supply an advertisement alert without an archive. | RC6 notifications.settings rejects reads with alerts off and manager.scheduled_crank_allowed checks both. The earlier injected configuration was unreachable through normal validation. Test rejection independently. Future separation is an HA policy decision and must preserve opt-in. |
| Delivery | 1c19b0 wait mode may repeat on silence. FFF4 can wake an unrelated wait. 19a258+493 FF returns to live without another crank read. | Do not retry FF or turn a timeout into FF. RC6 captures one request. Distinguish no reply, partial, link loss, invalid, duplicate and storage failure. Keep the previous result. |
| Payload | Two delimiters, voltage, duration, device time and packed curve. Live and history headers bypass the crank accumulator. A charging final can contaminate it. | Serialize reads. END alone cannot prove a valid record. Explicitly test interleaving and malformed order. Do not infer destructive reads from an empty archive. |
| Charging | [Three user actions](WORKFLOWS.md#charging-page-triggers--android-144-build-29) send D1550401, 02, 03 separately. Countdown 6 through 0 advances UI even on failed delivery. 1c3e68 can process a late final independently. | Active stages blocked. Test no dispatch, import of existing final only, and no archive on timer alone. No established automatic charge download. |
| Rendering | [Gauges and curve](ALGORITHM_REFERENCE.md#charge-and-crank-results) use profile bounds, raw ripple progress before clamping, two zero removals and (index+1) × 0.01 display spacing. | RC6 has graphs and gauges. Verify gaps, no-profile fallback, archived versus temporary profile and receipt versus event ordering. No inferred sample clock or historical reconstruction from phone screenshots. |
| Version and storage | [Version metadata](EVENT_FOLLOWUP.md) and [identity](UPLOAD_IDENTITY.md) distinguish cache, local results and remote declarations. | No proven version-specific alternative command. No proven erase. Keep data per entry and require independent physical evidence for retention. |

## Local crosswalk

### [cranking](PHASE_6.md#cranking) · 8

Manual and scheduled reads → verify header, waveform, duplicate and later FF separately. No stale event may migrate between bikes.

activities-11, activities-20, fragments-14, database-0, api-24, protocol-2, G14-01, G14-02

### [charging](PHASE_6.md#charging) · 11

Taps and late final → verify rejection of active stages and correct idle, loaded and ripple display for existing records.

activities-10, activities-18, activities-19, fragments-9, fragments-10, fragments-11, fragments-13, database-1, api-25, protocol-5, G14-03

### [history](PHASE_6.md#history) · 15

History response → preserve two-minute slots and barriers, reject conflicting anchors and events after receipt.

HIST, activities-5, activities-9, database-4, database-5, database-6, database-10, api-19, protocol-6, protocol-7, existing_configuration_catalog-35, existing_configuration_catalog-36, G14-08, G14-09, G14-14

### [daily](PHASE_6.md#daily) · 11

Local day → check cutoff equality, temperature above 100, tied extrema, timezone boundary and empty day.

activities-17, fragments-4, fragments-8, fragments-17, fragments-19, database-9, existing_configuration_catalog-37, existing_configuration_catalog-38, G14-06, G14-10, G14-13

### [live](PHASE_6.md#live) · 6

Poll → require a valid post-request sample, reject version-only or stale traffic and preserve last success.

activities-14, fragments-3, database-2, api-20, protocol-8, protocol-9

### [motion](PHASE_6.md#motion) · 2

Asymmetric A/B → check acceleration and deceleration separately from historical markers. Physical units remain open.

G14-04, G14-18

### [firmware](PHASE_6.md#firmware) · 5

Version reply → reload per entry. Never replace observed version with an offer.

activities-6, activities-7, database-8, api-12, protocol-0

### [lifecycle](PHASE_6.md#lifecycle) · 20

Discover, reload, unload → preserve entry identity, release subscriptions and isolate the other bike.

START, INIT, activities-2, activities-22, activities-25, fragments-5, fragments-12, database-3, api-0, api-5, api-6, api-8, api-11, existing_configuration_catalog-0, existing_configuration_catalog-1, existing_configuration_catalog-11, existing_configuration_catalog-12, existing_configuration_catalog-28, G14-05, G14-16

### [recovery](PHASE_6.md#recovery) · 4

Failed subscription or late callback → check bounded cleanup and next poll with peer still available.

BLE, TX, activities-0, existing_configuration_catalog-41

### [profiles](PHASE_6.md#profiles) · 14

Save, migrate and reload → preserve curve and calibration. Reject unsupported test profiles without erasing saved events.

activities-3, activities-4, activities-13, activities-23, fragments-0, api-15, existing_configuration_catalog-2, existing_configuration_catalog-3, existing_configuration_catalog-4, existing_configuration_catalog-5, existing_configuration_catalog-6, existing_configuration_catalog-7, existing_configuration_catalog-8, existing_configuration_catalog-22

### [alarms](PHASE_6.md#alarms) · 9

Fresh sample and archived result → check thresholds, cooldown and opt-in independently. No event inferred from a notification.

fragments-7, existing_configuration_catalog-13, existing_configuration_catalog-14, existing_configuration_catalog-15, existing_configuration_catalog-16, existing_configuration_catalog-17, existing_configuration_catalog-18, existing_configuration_catalog-19, G14-11

### [controls](PHASE_6.md#controls) · 2

Select bike and act → enforce entry, permission and lifetime. No BLE from browsing stored results.

activities-1, existing_configuration_catalog-25

### [diagnostics](PHASE_6.md#diagnostics) · 3

Attempt and cleanup → retain failure stage and timestamps without secrets or another bike's data.

activities-8, activities-21, G14-17

## Vendor boundaries

All 20 are genuinely incomplete at client selection. External dispatch alone
would not establish the missing Android caller. No additional negative search
was used. [Method IDs, parameters and return types](PHASE_3.md) and
[VENDOR_WORKFLOWS.md](VENDOR_WORKFLOWS.md) identify the contract boundaries.
Keep the original partial statuses. Reopen each only with new evidence below.

| ID | Operation | Missing evidence or limit |
|---|---|---|
| api-1 | emailLogin | The shared dispatch trace cannot identify a login caller, its subscription, fallback or retry behavior. |
| api-2 | sendLoginAuthCodeMail | Request trigger, result destination, retry timing and failure UI remain unbound. |
| api-3 | signInThird | Provider trigger, account state changes and failure handling remain unbound. |
| api-4 | listDevice | Need a caller selecting listDevice on an ApiStores receiver plus subscriber and error path. Local list and deletion traces do not bind this method. |
| api-7 | remove | Need a caller selecting remove on an ApiStores receiver plus subscriber and error path. Local list and deletion traces do not bind this method. |
| api-9 | getShow | Need application receiver, indirect getShow method selection, subscriber and error branch. 1b989c and 1bf808 read the local battery DAO. 1b89fc, 1bacec and 21c820 dispatch other methods. |
| api-10 | listShow | Need application receiver, indirect listShow method selection, subscriber and error branch. 1b989c and 1bf808 read the local battery DAO. 1b89fc, 1bacec and 21c820 dispatch other methods. |
| api-13 | getVersion | Need a serialNo-bound getVersion caller, indirect dispatch and response/error consumer. All three traced offer requests dispatch checkUpgrade. |
| api-16 | getAllData | Missing selected ApiStores.getAllData receiver, subscription and result/error handling. 1c5d78 and the upload queues use local DAOs and other calls. |
| api-17 | getMoreHistory | Missing selected ApiStores.getMoreHistory receiver, subscription and result/error handling. 1c5d78 and the upload queues use local DAOs and other calls. |
| api-18 | getSyncTimestamp | Missing selected ApiStores.getSyncTimestamp receiver, subscription and result/error handling. 414744 returns a stored long. |
| api-21 | getBatchStatus | Missing selected ApiStores.getBatchStatus receiver, subscription and result/error handling. 1c5d78 and the upload queues use local DAOs and other calls. |
| api-22 | getLastCrank | Missing selected ApiStores.getLastCrank receiver, subscription and result/error handling. 1e7e68 reads a local DAO. |
| api-23 | getLastCharge | Missing selected ApiStores.getLastCharge receiver, subscription and result/error handling. 1e7e68 reads a local DAO. |
| api-26 | calTrip | Missing ApiStores.calTrip binding, dispatch trigger and result/error subscriber. Local trip pages and detail handlers lack this link. |
| api-27 | getTrip | Missing ApiStores.getTrip binding, dispatch trigger and result/error subscriber. Local trip pages and detail handlers lack this link. |
| api-28 | getPage | Missing ApiStores.getPage binding, dispatch trigger and result/error subscriber. Local trip pages and detail handlers lack this link. |
| api-30 | getParkByMac | Missing ApiStores.getParkByMac binding, dispatch trigger and result/error subscriber. ParkBean construction and uploadParkClock do not select this operation. |
| api-31 | uploadPark | Missing ApiStores.uploadPark binding, dispatch trigger and result/error subscriber. ParkBean construction and uploadParkClock do not select this operation. |
| api-33 | uploadParkImg | Missing ApiStores.uploadParkImg binding, dispatch trigger and result/error subscriber. ParkBean construction and uploadParkClock do not select this operation. |

## Scoped decision

Independent opcode checks in rc7_gate_probe.py confirm the stored crank
request, FF to live, parser to DAO before alert evaluation, and the three
distinct user-stage dispatches. The 110 primary assignments across 13
groups match the saved ledger. [Address review](ADDRESS_RENDER.md) checks
replacement, teardown and chart behavior independently of the Device model.
The RC6 manager comparison distinguishes the injected alert-off state from
normal options validation. Both gates block automatic retrieval in RC6.

Proceed only with independent opt-in, status and empty-state presentation.
Retain explicit schedule, clean history, per-entry locking and profile guards.
Preserve manual requests, existing graphs and active test prohibition.
No evidence supports adding device setup writes, assuming consumption,
repeating FF, or requiring one physical connection. These hardware questions
and the unrelated application-wide audit stay open.
