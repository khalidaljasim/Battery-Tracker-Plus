# Pending on both trackers independently

RC6 · Retain all ten pending groups. For each bike compare an independently matched crank waveform, test time, duration and status, then a final charging record with idle, high-speed and ripple references. Empty archives cannot pass these checks. No active operations authorized.

RC5 · observe existing scheduled polls before and after a natural absence.
Record failure stage, cleanup errors, reading age, rank, recovery time and
peer continuity separately. A fresh valid response must clear the failure
streak and restore the configured interval. Leave unobserved paths pending.
No additional reads, intentional outages, resets or tracker writes.

[Android log attribution](SUBSCRIBER_PATHS.md) requires a matching operation and tracker identifier. Shared errors can appear in multiple address files. Keep private logs out of Git.

## Phase 7 · Evidence review and independent sign-off

Backend revision is unconfirmed. A reported TG2 asset installation establishes no shared backend version. Match the loaded integration version, package identity, frontend build and selected entry before interpreting results. Record only aliases and sanitized summaries in this register. Keep device identifiers, screenshots and raw packets private.

The first motorcycle has a phone crank display and an empty HA archive query. The second has phone crank and charge displays from different dates. No paired capture with clock offset, backend identity and HA event outcome is available for either. These observations cannot distinguish missing acquisition, prior phone download, out-of-range failure or device retention. No new operation is authorized.

| Group for each tracker | Evidence needed to pass |
|---|---|
| A · Identity | Independent discovery and correct saved entry, provisioning state, GATT characteristics and session transitions. Verify no crossover after reload. |
| B · Readings | Matched voltage, temperature, SOC, status, motion order, calibrated offsets, version source and actual alert delivery with independent references. |
| C · Recovery | Passive sighting, lost link, timeout, stale callback rejection, restored polling and peer continuity with timestamps. |
| D · History | Independently anchored sample intervals, gaps, mixed markers, local-day flags and preserved duplicates across reload. |
| E · Events | Match naturally available crank and charge records, timing source, raw measurements and outcomes. Distinguish profile skip, archive query, FF, silence, partial, link loss, duplicate and save failure. Preserve prior positive and peer. |

Record separately for each group the UTC observation interval, firmware provenance, comparison source, observed result and evidence reference. Missing observations stay pending. No forced starts, active charging, physical settings, clock changes or repeat downloads to test erasure. See the detailed limits below.

See [Phase 2](EVENT_DEPENDENCIES.md) for the minimum sanitized attempt evidence needed before interpreting an empty archive. Compare event time with receipt time independently. No new sign-off.

Phase 1 adds detail to existing connection and event checks. Pending separately per tracker, no operations authorized. Seek existing sanitized traces first. Record whether any client was connected during a known start, connection boundaries, prior history, first reader, reply type, markers and subsequent reads. Compare uninterrupted versus reconnected sessions with matched independent events and alternate first reader to control for possible consumption. Separate device reply from offline phone visibility and HA persistence. A failed request, missing capture or UI screenshot cannot settle retention. Preserve unique records before any separately authorized experiments.

- Record anonymized firmware and GATT properties. Verify discovery, write mode, notifications and disconnect with no duplicate subscriptions.
- Compare simultaneous voltage and temperature against app and calibrated references. Record resolution and uncertainty. Verify profile before evaluating SOC or health.
- Move out of range during a read. Check availability, bounded retry traffic, recovery and isolation from the other device.
- Compare timestamped ordinary history, overlapping requests and gaps with app exports. Verify physical offset retrieval separately.
- Compare naturally recorded crank, charge and vibration events with app traces. Confirm empty results preserve previous positive archives.

No hardware runs performed. Keep device identifiers and traces private.

### Local release evidence still needed

For each tracker, document its existing provisioning state and whether local discovery, setup, fresh live polling and reconnect succeed with vendor network access unavailable. Keep device state intact. Where an unprovisioned state is unavailable, record that coverage gap. Separate fresh local readings from any prior app cache. Check that unsolicited version traffic cannot satisfy the live poll or cause clock, authorization, maintenance or configuration traffic. If version readout is included later, compare observed block boundaries and major/minor bytes with the displayed candidate independently for each tracker.

### D15507 and D15507FF

For each tracker separately, record anonymized timing of subscription, request and first notification. Check whether unsolicited readings, echoes or marker variants occur before or during a poll. Compare signed temperature, voltage, SOC, state and motion word ordering against contemporaneous observations. During scanner fallback and out-of-range recovery, verify that only a current response advances last success, and a marker or disconnect on one tracker cannot refresh or clear the other. The synthetic tests do not establish physical motion units, firmware-specific suffixes or radio timing.

## Approved local matrix

For each of the two trackers separately retain five pending groups. Record provisioning/discovery and GATT, calibrated live readings plus firmware comparison and alarms, range loss with concurrent recovery, anchored ordinary history plus daily flags and gaps, and naturally available cranking and charging records with measurements and empty responses. No active operations. Missing events remain unvalidated. Offline replay cannot certify radio timing or device state.

For event checks, distinguish original event time from receipt. Compare actual minimum, curve, duration, unloaded/loaded voltage, ripple and status with matching original observations for each tracker. Record unknown units, unavailable positive results and zero-data replies separately. An imported frame cannot confirm the source tracker or prove physical test completion. Active charging, configuration, unlocking and clock writes remain unauthorized.

### Phase 2A — disconnected activity evidence

Refines the two existing history/event checks without adding passes. For each motorcycle independently, use a naturally occurring period out of both HA and phone Bluetooth range with the app closed. Record independent UTC departure, engine start/stop and return observations, local timezone and clock uncertainty. Identify the first capture after reconnection before another client synchronizes. Use only separately authorized observations. No forced engine, battery, vibration or tracker operations.

Compare marker order, count versus extension words, gap epochs, stop A/B, sample spacing, missing ordinary points, retained crank evidence and the effect of a subsequent overlapping capture. Compare with independent timing and any later app records. Report absence, truncation or conflicting anchors explicitly. Repeat with a parked control interval and verify the second tracker remains unchanged. A connection change, elapsed absence, phone GPS fix or voltage rise alone does not establish a ride. Only credit the observed retention interval and firmware. Keep ride and engine-runtime claims blocked pending evidence.

### HIST-MIX verification, pending on both trackers

Use an independently timed, naturally occurring mixed transfer from each device. Check whether the header counts four-byte words or time slots, stop extension alignment across notifications, start and stop timestamps, live notification order and overlap with a separate ordinary capture. Compare exported ordinary readings and omitted event slots against UTC references. Check that gaps remain held. Record firmware and outcomes independently. No group has passed from synthetic fixtures or replay.

### Phase 5 handoff to physical validation

No attributable passive captures or applied-profile readback were identified in the handover. A and B are private fixture labels for the two trackers. Maintain the mapping outside git. These are evidence requirements within the existing ten checks.

| Tracker | Charging | Configuration |
|---|---|---|
| A | Pending final FFF4 stage 3 response and independent measurements | Pending independently observed applied profile and calibration |
| B | Pending final FFF4 stage 3 response and independent measurements | Pending independently observed applied profile and calibration |

Use only already available observations. Record the build, tracker alias, firmware, receipt time with offset, source and independently observed load conditions. Compare unloaded and loaded voltage, ripple in mV and status using the profile in effect at the time. Repeat the offline import to check deduplication and confirm the other archive is unchanged. Keep raw captures private. Leave unobserved values unknown. An app selection, acknowledgement or HA setting cannot demonstrate applied calibration. No active tests, configuration submission or device writes are part of this handoff. Passive replay alone cannot close the active acquisition gap.
