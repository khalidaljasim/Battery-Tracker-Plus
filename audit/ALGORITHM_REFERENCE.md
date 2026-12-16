# Ordinary history

Prior APK_HISTORY_VOLTAGE_ELIGIBILITY_CLOSURE.md identifies Lbg.d 0x1c4378 positions 00e7–00fb and 01fe–0218. First 12 bits divided by 100 give volts. Reported cmpl-float and if-lez skip insertion and day presence at or below 3 V. Check HistoryBean.getVolt fallback 0x4135ec before generalizing.

In patched advanced_toolkit, sync.ordinary_history_span validates framing, count, flags and SOC. ordinary_timestamp_candidate anchors to UTC. history.decode_records steps backwards two minutes. reconcile.merge_ordinary copies existing rows, deduplicates raw matches and rolls back the batch on conflict. No threshold check precedes insertion. Keep slot timing independent of eligibility pending bytecode confirmation.
