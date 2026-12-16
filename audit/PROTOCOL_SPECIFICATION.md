# Protocol Specification

Reported literals from workflow_register.json. References alone establish neither direction nor authorization to send.

- D15501 — Version response; local candidate decoder
- D15502 — Vendor authenticity/authorization-write response; no automatic writes
- D15503 — Stored cranking; FF no-data candidate; positive data pending
- D1550401 — Charging stage 1 response; explicit supervised action
- D1550402 — Charging stage 2 response; explicit supervised action
- D1550403 — Charging stage 3/result; positive evidence pending
- D15505 — History data/range; header used for progress; complete offset body missing
- D15506 — Stop-reading-history response; not an authorized new transmission
- D15507 — Real-time data
- D15507FF — Special real-time result/status branch; do not create telemetry from sentinel
- D15508 — Battery type/configuration write response; not full curve readback
- D15509 — Clock-related follow-up in version branch, uses currentTimeMillis; no automatic clock changes
- D1550F — Maintenance path, effect unverified, disabled
