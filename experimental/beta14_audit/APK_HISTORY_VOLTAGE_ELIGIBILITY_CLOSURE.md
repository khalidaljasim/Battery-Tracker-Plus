# Beta 14 — historical measurement voltage eligibility

Reopened original Battery Tracker Plus 1.4.4 DEX/resource files; SHA256 independently verified: classes.dex 06940009468eb2c9c3c984311a2ad1a2e20b2c6a705062349ae7055e7ed01c38; classes2.dex 82bbdf589e5d2a2e0c384b43d813521b85ca210319391da3892484dc44d238d6; resources.arsc e47c3490b6be29fa9e6d9ea29acd9f09c528dc48e072063bcb5b9bfbd915627c. Original consolidated Beta13 history.py, reconcile.py, sync.py and offset_evidence.py Git blob hashes matched branch ff66159ff2c6c49c7d04367ae63f3e69b20cd072.

## APK source evidence
Lbg.d, code item 0x1c4378, instruction positions 00e7–00fb: reads the first three hexadecimal digits of the ordinary history record, parses integer, converts to float, divides by float 100.0 (0x42c80000), calls HistoryBean.setVolt. At 01fe–0201 calls HistoryBean.getVolt, then 0202–0203 loads float 3.0 (0x40400000). At 0204 cmpl-float compares returned voltage with that threshold; 0206 if-lez skips the add at 0208. The decoded measurement is added to the ordinary history list only for voltage strictly above 3.0 V. The following day-presence update at 020d–0218 is also inside the accepted branch. At 021b onward parsing continues; excluded values are not by themselves a reason to abandon the entire transfer.
HistoryBean.getVolt (0x4135ec) uses a -1 sentinel/fallback field. Do not interpret sentinel values as physical measurements. Lbg.d has a separate journey-point parser; do not assume the ordinary-measurement eligibility filter applies identically to event extensions or other APK data paths.

## Synthetic comparison with unmodified Beta13
Imported the original consolidated offline protocol and reconciliation modules from a temporary namespace. Built single ordinary records (SOC 50%, temperature 20C, flag 0), encrypted an ordinary header and body/end marker using the existing encryptor, and invoked merge_ordinary with an explicitly synthetic timestamp reference. All four records were inserted into the HA candidate archive. The APK eligibility column is derived from the above bytecode branch, not Android execution.

| Input V | Beta13 inserted | APK eligible |
|---:|---:|---|
| 0.00 | 1 | no |
| 2.99 | 1 | no |
| 3.00 | 1 | no |
| 3.01 | 1 | yes |

The 0.00 V record has nonzero SOC/temperature bytes and is not an all-zero control record. This demonstrates a real source-level parity difference, not measured corruption or a physical battery fault. Beta13 is correctly preserving candidate evidence, but has no separate field recording the APK ordinary-history eligibility decision.

## Acceptance refinement
Refine existing G14-06/10/13/14 rather than invent another work package:
- preserve raw bytes, candidate timestamps, original values, and explicit observation provenance; never silently discard or rewrite low-voltage evidence;
- expose a separate APK ordinary-history eligibility classification, with excluded samples not counted in APK-equivalent chart/day summaries or warning statistics; retain diagnostic access to excluded values;
- distinguish confirmed missing archive data, a filtered observation, and a genuinely measured value; do not substitute zero or interpolate across missing values;
- do not shift subsequent measurement timestamps to fill a filtered slot; retain physical order and existing gap/anchor safeguards;
- test strict threshold boundary, all-zero marker versus nonzero zero-voltage record, mixed valid/filtered captures, duplicate/conflict handling, export provenance and device isolation;
- do not apply this filter to real-time telemetry, cranking, charging or journey events merely by analogy; this is app presentation/storage parity, not a universal electrical safety threshold.

No production implementation, HA change, restart, hardware operation or Bluetooth reliability work. Four isolated synthetic comparison cases executed; full regression suite not run. Cumulative work packages remain G14-01 through G14-18.
