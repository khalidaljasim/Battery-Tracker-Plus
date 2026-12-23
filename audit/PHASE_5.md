# Phase 5 · Functional relevance for Home Assistant

This is the Android relevance review following [Phase 4](PHASE_4.md).
The earlier release rehearsal in COVERAGE.local_release.phase_5 is a separate
record. The decision register is [AUDIT_TASKS.json](AUDIT_TASKS.json).
Each row joins its source and behavior to a specific HA value or evidence
gap. Related IDs link comparisons across screens, storage and protocol.
They do not assert a call edge. For example, BLE and TX depend on each
other operationally, while the source trace establishes call direction.

| Scope | Adapt | Defer | Unresolved | Other |
|---|---:|---:|---:|---:|
| START, INIT, BLE, TX, HIST | 5 | 0 | 0 | 0 |
| Activities | 22 | 5 | 0 | 0 |
| Fragments | 14 | 6 | 0 | 0 |
| Database | 10 | 1 | 0 | 0 |
| API | 11 | 6 | 20 | 0 |
| Protocol | 7 | 6 | 0 | 0 |
| Configuration | 26 | 17 | 0 | 0 |
| Development gaps | 15 | 3 | 0 | 0 |
| SOURCE and FINAL | 0 | 0 | 0 | 2 |
| Total | 110 | 44 | 20 | 2 |

Adapt means retain a useful outcome using HA facilities. Defer means preserve
evidence without scheduling the whole Android operation. Mixed rows specify
which parts to keep. SOURCE supports offline verification only. FINAL is
pending. All 155 verified rows have decisions, including the 80 previously
reviewed. The 20 partial contracts still lack binding evidence. No percentage
of all application methods can be derived from workflow counts.

## Boundaries that change the local design

* **Discovery and session ownership.** [Startup](MASTER_AUDIT.md) at 407024
  starts ranging independently of queued identity work. [Enrollment](ENROLLMENT.md)
  traces a camera or manual identifier to validation and shows how the device
  list can be cached. [P1-01/02](BLUETOOTH_DEPENDENCIES.md) shows separate
  per-address buffers, shared scheduling and a ready flag set before confirmed
  subscription. HA should keep discovery, connection attempt, usable session
  and age of the last valid reading separate. A cached name, recent scan,
  completed write or firmware response cannot refresh telemetry. Isolate
  watchdog, retries, cancellation and late responses by entry and session.
* **History and cranking.** P1-03 shows both empty and completed history
  can reach 1c5f70. Flag v suppresses the request first, w can divert to
  trip work, and the ordinary branch requests D15503. Preserve these traces
  when comparing HA scheduling. Neither GPS nor a positive history sample
  is a demonstrated precondition of that branch. Do not require a journey
  editor or copy Android's automatic follow-up calls. Keep marker alignment
  and stop barriers even with trip views deferred. The app needs a ready
  link for a new request. No observed client check requires a phone at
  engine start. Unattended recording and read-clear behavior remain unknown.
* **Archive versus acquisition.** [P2-01/04](EVENT_DEPENDENCIES.md),
  [profile gating](REENROLLMENT.md), [pages](EVENT_PAGES.md) and
  [replacement](UPLOAD_IDENTITY.md) show distinct selection, save and display
  paths. An archived phone result can remain visible offline. HA must retain
  the last valid event alongside the latest attempt, its transport outcome
  and its archive decision. EVENT-04 still collapses an FF candidate,
  silence, a header-only timeout and a dropped connection. Frame context distinguishes
  silence from a timeout after a header.
  Never infer tracker erasure from an empty local list or an upload callback.
* **Charging.** Fragments 9–11 advance on countdown independently of
  responses. The measured final result and per-device archive remain in
  scope, even though the first two active sends are deferred. Keep idle,
  high-speed and ripple values distinct from live voltage and gauge geometry.
  A phone second, BLE receipt and physical test instant have different origins.
  Context and eligibility belong to the selected device, never a page number.
* **Settings and alarms.** [Configuration](CONFIGURATION_REFERENCE.md) and
  [algorithms](ALGORITHM_REFERENCE.md) separate nominal voltage, application,
  chemistry, local curve and live SOC. Preserve profile edits, units, entry
  IDs and alarm latches. Do not use the first visible app choice as evidence
  of installed chemistry. Keep independent daily flags, SOC notifications and
  sample validity. Parking expiry, map lock and cost settings have different
  consumers. Preserve saved values during upgrades without enabling tracking.
* **Native and indirect effects.** [Caller evidence](NATIVE_BINDINGS.md)
  connects camera transforms and barcode decoding to optional input, WebP
  and AVIF to image rendering and SDK metadata to initialization. HA can
  supply identity via Bluetooth and render native controls without copying
  these operations. Preserve D2 event dispatch, observer lifetime and
  per-address filtering where they affect local behavior. Android view
  construction, image transport and analytics do not establish BLE timing.
  Keep the unmatched native callback, two AVIF callers, runtime receivers,
  unattributed sites and indirect resources open under FINAL. No package-wide
  exclusion follows from an SDK label or missing direct reference.

## Unresolved relevance gates

Use [Phase 3](PHASE_3.md) for exact operation IDs and signatures. Each partial
row retains its own missing evidence. Require a bound request trigger,
receiver, result and failure path before deciding its relevance. A local
alternative alone cannot prove the Android operation is unused.

| Rows | Observed alternative | Evidence that would change the decision |
|---|---|---|
| api-1/2/3 | Startup and recovery use saved session state. HA entries have their own lifecycle. | A login or challenge outcome gating a required local action |
| api-4/7/9/10 | Local list, visibility and removal have separate DAO effects. | A remote response required for enrollment, removal or visibility reconciliation |
| api-13 | Observed version and cached offer can differ. | A serial-bound response selecting a required device path |
| api-16/17/18/21 | Calendar and history picker can consume local records. | A caller using server data for required anchors, missing pages or daily flags |
| api-22/23 | Last result rendering reads the phone database. | A remote result populating that archive, including its identity and failure rules |
| api-26/27/28 | Marker pairing has a path without phone GPS. | A remote correction that changes local sample or event attribution |
| api-30/31/33 | Parking location, timers and photos have separate local consumers. | A bound result changing a required battery or alert setting |

Firmware versions can lead into authorization, time and profile paths on
Android. The inspected HA code has no mandatory vendor call for local reads.
Provisioning requirements on actual firmware remain a hardware question.
No authorization, profile programming, clock setting or flashing is implied.

## Handoff

Phase 6 starts with EVENT-04. Follow the stored and restored result through
manager, coordinator, sensors and TG2 before reconciling charging, mixed
history, alarms, migration and lifecycle. Compare against acceptance cases
without changing RC3. Phase 7 handles physical limits. Keep the full audit
gate open independently of local scheduling.
