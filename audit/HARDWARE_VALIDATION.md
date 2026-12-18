# Pending on both trackers independently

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
