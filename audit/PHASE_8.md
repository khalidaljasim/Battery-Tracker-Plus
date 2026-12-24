# Phase 8 · 1.0.5-rc.4 offline candidate

Source 283b26c3c617b439e348c4b4819df50349a66bad. Frontend 1614c3a37dcdd7f0.
[OpenCode installation and validation](RC4_OPENCODE.md) is a separate
owner-triggered live operation. No production deployment or physical test
was performed in this phase.

* EVENT-04. The manual receipt and persistent attempt separate capture,
  frame count, recognized D15503 header and archive disposition. Distinguish
  silence, partial timeout, FF, disconnect, completion, duplicate and failed
  save. The latest durable crank record also identifies a scheduled request
  when that source is known. A later manual read supersedes the detailed
  last attempt. An unsuccessful storage write cannot survive restart.
  Older archives cannot supply missing metadata or prove device retention.
* EVENT-05. A per-entry check under the operation lock guards both manual
  and scheduled paths for known 6 V and energy storage profiles. TG2 explains
  the guard. Other reads and archive browsing remain available. Unknown
  legacy profiles stay explicit and do not acquire a default chemistry.
  Previewing a profile does not publish or save it.
* No additional polling or tracker commands, entity renames, archive
  conversion or dashboard replacement. Active charging remains disabled.
  A recorded final response can be reviewed independently. Profile settings
  remain local. No observation establishes mandatory provisioning, operation
  outside radio range or whether phone downloads clear a tracker.

## Offline checks

The release pair contains 70 component files and five frontend files.
Packaged 2025.1.4 and 2026.12.2 rehearsals each passed 41 component tests,
storage, loader, isolated removal and Beta 13 upgrade. RC2 and RC3 upgrades
each retained 48 sensor identities on both versions. The explicit downgrade
probe demonstrates why a code-only rollback to Beta 13 is unsafe. Both
isolated dependency checks passed. Repository 27/27, live simulation 12/12,
Node 7/7, intercepted Chromium actions and warm-cache checks passed.

The event probe covers seven capture/restore cases, five profile pairs,
a queued profile change, failed save and all three disabled charging
commands. The HA probe tests preview, rejection, scheduled FF and restore.
The browser fixture verifies eligibility and archive access. Synthetic
results cannot verify the user's physical failures.

## Remaining gates

No stable release approval. The two open acquisition/control groups depend
on authorized scope and evidence. No supported active charging workflow is
enabled. Ten hardware groups remain pending. The 20 unresolved Android
vendor contracts and FINAL stay in the independent audit queue.
