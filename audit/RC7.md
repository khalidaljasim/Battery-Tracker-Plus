# RC7 · Independent scheduled reads

## Decisions from the [independent checks](RC7_GATE.md)

| Question | Evidence and decision |
|---|---|
| Session | [Android flow](EVENT_ROUTES.md) continues on the existing connection. RC6 opens separate contexts. No proof that reconnecting causes FF. Keep per-operation cleanup and locking. |
| Prerequisites | [Mode and history](EVENT_FOLLOWUP.md) depend on Android state. Do not introduce clock, profile, authorization or extra history commands. Preserve the manual read. Remove the HA-only alert dependency from explicitly scheduled reads. |
| Empty response | [Parser](EVENT_REVIEW.md) takes FF back to live without an immediate retry. Keep prior results, distinguish silence and partial replies, avoid an automatic retry. |
| Retention | No direct erase found. Firmware consumption remains unknown. Never interpret an empty response as proof that no start happened. |
| Charging | [User stages](WORKFLOWS.md#charging-page-triggers--android-144-build-29) require distinct taps and countdowns. A late final can arrive independently. Leave active tests disabled. |
| Graphs | [Display arithmetic](ALGORITHM_REFERENCE.md#charge-and-crank-results) plots (index + 1) × 0.01. Keep RC6 axes, gaps, profile thresholds and ripple comparisons. Chart spacing does not establish physical timing. Show why an empty archive has no graph. |
| Firmware | [Version paths](EVENT_FOLLOWUP.md) include display and upgrade decisions. No direct alternate event request identified. Do not branch on the cached version. |

These decisions concern Android 1.4.4 build 29. iOS parity, firmware retention,
session dependence and the cause of either bike's physical FF remain open.

## Use

[Paired installation and rollback](RC7_OPENCODE.md) require owner approval.
RC7 leaves schedules and alert preferences as saved. Automatic reads stay
off by default. Under Configure → Notifications and SOC alarms choose
Read stored cranking results after scheduled history separately for each
tracker. A running history schedule is required. Turning off abnormal
alerts no longer stops scheduled reads. Turn off the read option to stop
them independently. Check schedule displays inbox and alert state. A full
inbox blocks the history tick. An empty crank reply cannot supply a graph.
Show events browses HA only. No new charging operations are enabled.
