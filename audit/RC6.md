# 1.0.5-rc.6 · Stored motorcycle tests

Open the bike in TG2 → Cranking and charging → Show events. Receipt time
orders the archive. The test status comes from the original status byte.
The individual gauge bands are separate app comparisons. Neither certifies
battery health. See [paired installation](RC6_OPENCODE.md).

## Trace and decisions

- At 1c3e68:37/49/5a Android writes the two centivolt measurements and
  ripple. 296c1c:11b/227/335 reads the same three fields. The English
  resources 7f120085, 7f120083 and 7f120087 used at 12c/22d/328 label
  them idle, high-speed and diode ripple. These are the app's labels,
  not independent proof of engine speed. 1c3e68:6c–70 copies the device
  type into the record. 296c1c:13 reads it. RC6 applies the saved profile
  or an explicit temporary comparison. The summary adds display without
  changing the stored row, archive schema, identity or calibration.
- Reuse [gauge formulas](ALGORITHM_REFERENCE.md) and existing profile
  eligibility. Low is strictly below the lower threshold. High includes
  the upper threshold. Ripple uses the app's unusual unclamped progress
  above 80 test. No physical safety limits are inferred. Unsupported or
  absent profiles get neutral voltage bars. Only records lacking a snapshot
  offer one-time comparison. Reloading discards it.
- Cranking curves offer original raw positions with gaps. With a supported
  profile and stored app samples, show the Android 0–6 s scale and fixed
  voltage axis. Use straight segments and visible gaps instead of spline
  interpolation across missing samples. Animation timing is not sampling
  evidence. Duration remains the reported milliseconds.
- [Acquisition](PROTOCOL_SPECIFICATION.md) and [storage](EVENT_DEPENDENCIES.md)
  are unchanged. A phone can display cached events. Crank FF and partial
  captures cannot generate a positive record. Android's connected charging
  sequence processes a final 03 result. HA still uses only an existing final
  response. No active charging sequence or phone sync. Tracker retention,
  destructive reads and event freshness remain unproved.
- result_archive.py matches crank payload and nonzero device timestamp,
  otherwise payload and receipt time. Charging uses receipt time. Conflicting
  candidates remain flagged. No device timestamp is invented for charging.
