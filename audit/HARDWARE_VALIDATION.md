# Pending on both trackers independently

- Record anonymized firmware and GATT properties. Verify discovery, write mode, notifications and disconnect with no duplicate subscriptions.
- Compare simultaneous voltage and temperature against app and calibrated references. Record resolution and uncertainty. Verify profile before evaluating SOC or health.
- Move out of range during a read. Check availability, bounded retry traffic, recovery and isolation from the other device.
- Compare timestamped ordinary history, overlapping requests and gaps with app exports. Verify physical offset retrieval separately.
- Compare naturally recorded crank, charge and vibration events with app traces. Confirm empty results preserve previous positive archives.

No hardware runs performed. Keep device identifiers and traces private.

### Local release evidence still needed

For each tracker, document its existing provisioning state and whether local discovery, setup, fresh live polling and reconnect succeed with vendor network access unavailable. Keep device state intact. Where an unprovisioned state is unavailable, record that coverage gap. Separate fresh local readings from any prior app cache. Check that unsolicited version traffic cannot satisfy the live poll or cause clock, authorization, maintenance or configuration traffic. If version readout is included later, compare observed block boundaries and major/minor bytes with the displayed candidate independently for each tracker.
