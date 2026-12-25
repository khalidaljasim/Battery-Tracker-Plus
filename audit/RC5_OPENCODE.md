# OpenCode handoff · Battery Tracker Plus RC5

This is a live-system procedure. Execute only when the owner explicitly sends
the installation instruction. A frontend-only update cannot fix the shared
backend. Report any blocker before making a partial installation.

## Scope

Upgrade only the shared BM7 backend and the three existing Battery Tracker
Plus iframe targets on testing-ground-2. One controlled HA Core restart
is permitted for activation if needed. Do not update HA, HACS, other
integrations, shared frontend files, dashboards, themes, navigation, helpers
or automations. Keep both entries and existing entity IDs. No tracker
commands, manual reads, retries, firmware actions, profile writes, guided
tests, imports, schedule changes or vendor calls. Existing configured
polling may resume. Do not start an engine for validation.

## Verify before installing

1. Expect RC4 (283b26c) with TG2 on RC3 or RC4, or an exact matching RC5 installation. Stop on another baseline. Confirm both entries, loaded backend, actual custom component directory,
   HA version, current frontend URLs and the entry-to-bike mapping. Capture
   private before-state for options, enabled entities and IDs, archive counts,
   pending evidence, schedules, health and prior errors. Stop on local
   component modifications, a newer version, conflicting dashboard edits,
   unsafe restart conditions or an operation in progress. If already on
   matching code, skip replacement and restart.
2. Create a fresh verified full HA backup with a usable restore path and
   recovery key available to the owner. Separately preserve the exact previous
   component, both entries' stores and the dashboard revision and three URLs.
   Do not edit .storage. Stop if backup or recovery is uncertain.
3. Require a successful Antigravity protocol tests push run at
   khalidaljasim/Battery-Tracker-Plus commit
   the exact 40-character commit supplied in the owner instruction.
   Use its bm7-pair artifact or a clean checkout at that exact SHA and
   `python audit/build_pair.py --output dist --tag v1.0.5-rc.5`.
   Check SHA256SUMS from inside dist and verify inventory.json commit,
   1.0.5-rc.5, frontend 1fa70c07637801d7, 70 component files and five web
   files. Compare every extracted file and relative path with the pinned
   Git sources. Reject extra paths, symlinks, stale caches or mixed packages.

## Install and verify

1. Stage the five web files under a fresh www/bm7-console-tg2-rc5 directory
   without touching the old frontend. Validate HTTP 200, MIME, bytes and
   nested cache keys. No dashboard changes yet.
2. Stage the complete bm7.zip contents as a clean replacement of
   custom_components/bm7. Avoid nested folders and stale files. Use a
   reversible directory swap, verify file hashes and run the HA configuration
   check before restarting. If validation fails before activation, restore
   untouched pre-activation files and stop. Activate once. Confirm Core
   health, RC5 actually loaded, both entries, seven actions, no new setup
   errors, unchanged IDs and options, retained archives and schedules.
   Stop on mismatch. Do not recreate entries or delete storage.
3. Only after backend verification use a fresh dashboard revision guard to
   replace exactly the three existing iframe URLs from inventory.json. Change
   only the /local/bm7-console/ prefix to /local/bm7-console-tg2-rc5/.
   Keep each existing verified poll entity mapped to its own bike. Stop on
   ambiguity or a different dashboard revision. Verify the saved read-back
   and a three-URL-only diff. Preserve Batteries overview and all unrelated
   content. Test Back, Refresh, expanded controls, mobile and tablet layout,
   scroll clearance and warm-cache behavior where possible.
4. Observe ordinary scheduled activity only. For each bike independently,
   report connection state separately from reading age, last success,
   firmware candidate, profile eligibility, existing crank attempt time,
   capture outcome, header, frame count and archive result if available.
   Show events queries HA only. Check saved events without initiating a
   tracker read. No FF, timeout or empty archive establishes tracker erasure.
   Compare available records with independent time-matched measurements.
   Apply the five groups per bike in audit/HARDWARE_VALIDATION.md. Missing
   evidence stays pending. Do not infer pass from a page rendering.
5. Report exact build, backup verification, changes, restart count, private
   evidence location, per-bike pass/fail/pending, blockers and rollback
   readiness. Never include credentials, MACs, raw captures or private logs.

If frontend validation fails, restore only the three previous URLs with a
new revision guard. If the activated backend fails, stop and report the
recovery plan before further disruption. Never downgrade code alone after
store changes. A coordinated recovery must preserve matching code, stores,
configuration and any subsequent unrelated changes.


## RC5 recovery checks

Allow existing schedules to run for at least two normal polling intervals.
For each entry record link state and reading age separately. Compare failure
count, last failure stage, safe reason, scanner ranks, cleanup errors, last
success, recovery time and signal age. Retain a sanitized report before any
future restart. Detailed failures and recovery times are session-local.
A failure already observed on RC4 can remain under investigation if HA is
healthy and both entries load. Flag any new regression. Missing physical
evidence stays pending. Never force a disconnect, adapter reset, trip,
Bluetooth test or additional poll. Treat a transient connection as distinct
from a successful reading. An InProgress code alone cannot identify a phone.
