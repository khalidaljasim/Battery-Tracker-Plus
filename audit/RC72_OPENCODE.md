# RC7 sync · paired maintenance installation

Only execute when the owner supplies the full pinned SHA and authorizes the
shared BM7 backend and the three existing testing-ground-2 iframe URLs.
Use this document for RC7. Skip all prior deployment instructions.

The version uses SemVer build metadata and has the same precedence as
RC7. Verify the pinned commit and package contents directly. Do not rely
on HACS to offer a version bump.

## Preflight

1. Verify the successful Antigravity protocol tests push run for that exact
   SHA on khalidaljasim/Battery-Tracker-Plus, feature/antigravity-support.
   Use its bm7-pair artifact or a clean checkout at that commit with
   `python audit/build_pair.py --output dist --tag v1.0.5-rc.7+sync.2`.
   Verify SHA256SUMS inside dist and inventory.json commit, 1.0.5-rc.7+sync.2,
   frontend 4f686f2c2364e51b, 70 component files and five web files.
   Compare names and bytes against the pinned trees. Reject extra paths,
   symlinks and stale nested cache keys.
2. Check Core health, free space, logs, active tasks, prior poll failures
   and version. Expect RC7 matching 8bbafc9 or the exact target maintenance build.
   Check actual custom_components/bm7 location. Inspect the existing three
   TG2 targets and confirm their individual poll entities. Allow original RC7 9d6b1f987a2034fa,
   separate test screens 9010ec3ea5076c77 or exact target assets. Stop for drift, unknown mappings,
   concurrent edits or unsafe restart. Skip already matching work.
3. Make and verify a fresh full HA backup and recovery path before changes.
   Privately retain the exact previous backend, matching stores, registry
   identities, options, pending captures, archive revisions and counts,
   schedules, dashboard revision, three prior URLs and old frontend. Check
   that both entries and disabled entities can be compared after activation.
   Never hand-edit .storage or expose identifiers, backups or credentials.

## Activate and verify

1. Stage only the five web files at www/bm7-console-tg2-rc7-4f686f2c2364e51b/
   under the actual config root. Keep all old files and URLs intact.
   Check HTTP 200, MIME types, nested cache keys and byte hashes.
2. Stage the clean contents of bm7.zip with no nested bm7 directory.
   Check HA config, swap only custom_components/bm7 reversibly, verify
   every file and check config again. On failure before activation restore
   prior files and stop. Allow one Core restart only if backend activation
   requires it. No reloads or retries. Verify runtime 1.0.5-rc.7+sync.2, both entries,
   all seven actions, IDs, options, disabled state, archives, pending data,
   schedules and errors. Stop on regressions before dashboard promotion.
3. With a fresh revision guard change exactly the existing Battery Tracker
   workspace, Ducati and Honda iframe URLs on testing-ground-2. Use the
   inventory URLs with /local/bm7-console/ replaced by
   /local/bm7-console-tg2-rc7-4f686f2c2364e51b/. Verify full read-back and
   that only those three values changed. Preserve navigation, spacers,
   MiCasa, Batteries overview, helpers, automations and all other dashboards.
4. Check both bikes on mobile 390px and tablet 820px, light and dark where
   possible. Check navigation, scroll clearance, badge wrapping, automatic
   updates, warm cache, console errors and no duplicate cards. Use only
   read-only local test_history browsing for events. Compare stored status,
   duration, range, axes, original gaps, idle, high-speed and ripple against
   existing saved data. Do not invent historical profiles. Empty archives
   must show an empty state. Mark positive-event checks pending when empty.
   Observe two ordinary poll cycles separately per bike. Distinguish idle
   Bluetooth between polls from telemetry failure. Preserve failure stages.
5. No forced Bluetooth requests, tracker writes, active tests, imports,
   firmware operations, profile changes, schedule changes or vendor calls.
   Do not create test data in production. No other upgrades or restarts.
   Physical checks remain separate and require independent references.
6. On UI regression restore only the three prior URLs with a fresh revision
   guard. On activated backend failure stop, preserve diagnostics and report
   coordinated recovery of code, matching stores and configuration. Never
   downgrade code alone or overwrite concurrent changes. Report before and
   after versions, validation, rollback location and outstanding checks in
   a sanitized handover. No raw captures, credentials or personal data.

RC7-specific acceptance. Check each entry's saved history schedule, read
opt-in and abnormal alerts separately before and after. Inspect Check
schedule without starting or stopping it. Confirm the displayed alert
state, blocked reason where applicable and last history outcome. Do not
enable any options on behalf of the owner. Leave live event acquisition
unverified unless fresh independent evidence already exists.


## Optional activation only on separate explicit instruction

After successful verification, if authorized for both bikes, confirm each
profile is eligible, the schedule is stopped and rolling_supported is true.
For each confirmed entry use bm7.history_schedule with its own entry_id,
enabled true, interval_seconds 900 and automatic_sync true. Skip already
matching schedules. Stop on conflicting settings. No restart is needed.
Do not change alert settings or discard pending evidence. Verify running,
rolling, crank_enabled and restart_persistence through bm7.pending_history.
Observe the first normal scheduled cycle after 15 minutes and compare each
bike separately. Report history outcome, crank attempt, archive status,
manual inbox and automatic retention. Never force a read to obtain a result.
An empty response does not establish physical acceptance.
