# Local integration development notes

## RC3 · TG2 only

Use [RC3_TG2.md](RC3_TG2.md) for the isolated frontend and three URL changes. RC2 screenshots confirm the prior upgrade. The earlier deployment procedures below are historical. The shared backend remains outside this installation.

## RC2 backend only

Follow RC2_DEPLOY.md for the authorized upgrade from RC1. Keep the deployed frontend unchanged. Rehearse with python -B audit/rc2_upgrade_probe.py in the HA test environments with the deployed RC1 commit available.

## Historical RC1 frontend update

Use TG2_DEPLOY.md for the two motorcycle detail replacements and workspace cache key. The backend is unchanged from bf53232. Do not install the component again. Verify the live version before proceeding.

## Original 1.0.5-rc.1 paired installation procedure

The tested component and frontend trees are pinned together at 8ebc27b. Later documentation and test-only commits may have the same payload. Always take both archives from a single revision and match inventory.json to its full commit ID. This is a manual pair. The repository has no verified managed upgrade path on the reported instance.

1. On a clean checkout of the chosen commit run `python audit/build_pair.py --output dist --tag v1.0.5-rc.1` or obtain the paired artifact from that revision's successful development CI. The builder reads committed Git objects. Future release tags must match the manifest. No release was published.
2. From the artifact directory run `sha256sum -c SHA256SUMS`. Review inventory.json for source revision, 70 component files, five frontend files, individual hashes, frontend build and three iframe URLs. Checksums verify integrity only. Verify provenance against the chosen repository commit.
3. Hold for separate approval before any changes. Obtain a fresh full backup and before-state comparison including overrides, saved archives and dashboard revision. When authorized, use bm7.zip for custom_components/bm7 and bm7-console.zip for www/bm7-console. Each ZIP is rooted at the contents of its destination. Never overlay the old directories. Scope URL changes to the three existing battery cards described in TG2.md. Diff the entire dashboard and reject any unrelated change.
4. Verify the actual served files, MIME, nested cache keys, HA parent navigation, Back, Safari and both tracker names. Compare all prior registry entries, local settings and retained data. Leave physical acquisition and writes disabled pending separate authorization. Rollback requires matched component, frontend, dashboard and storage recovery. Do not save newer stores with Beta 13.


## Current TG2 scope

TG2-01 superseded by owner-approved battery-only replacement. Use www/bm7-console and audit/TG2.md. The legacy 22-service adapter proposal is withdrawn. Seven supported HA actions replace the experimental client dependencies. No change to unrelated TG2 surfaces or physical operations. The local candidate remains held.

## Original Beta 13 preflight (historical)

Hold installation of 492d0f2. The preflight reported Beta 13 with TG2 and no replacement or restart. Repository comparison confirms two upgrade blockers. TG2-01 — all 40 Beta 13 services.yaml names match the archived TG2 contracts.json keys. None overlap the seven target actions. The ACTIONS table in experimental/beta13_tg2_detail_extension/www/bm7-console/detail-core.mjs uses 18 distinct legacy services across 19 operations. PREF-01 — experimental/beta13_consolidated/custom_components/bm7/config_flow.py:493 exposes app_preferences backed by app_options.py:118. The target menu omits that step. Both versions use the same per-entry advanced store. The target retains app_device_settings but that alone does not establish menu or archive compatibility.

Reproduce with the archived TG2 contracts, detail page and Beta 13 settings. Check installed client calls against the HA service registry, payloads, response keys, admin restrictions and error handling. Verify safe reads and previews, native preferences editing, unrelated fields, entity identities, archive and schedule persistence across two starts. Unsafe operations must remain blocked and visibly unavailable. Prior 34 component passes did not exercise these client contracts.

This branch is undergoing validation. There is no new tagged release. Offline package rehearsal passed. Physical checks and a real installation rehearsal remain open. Earlier runtime reports describe different builds.

## Changes to review on upgrade

- The existing bm7 domain, entry identities and legacy sensor unique IDs are retained. Each entry has its own connection lock, poll counters, local history and test archive. After a failed poll rely on availability and the last successful poll timestamp. Firmware, archive and diagnostic sensors describe stored evidence.
- Inspect the saved monitoring algorithm, units, calibration offsets, thresholds, chemistry and curve before changing them. The local profile is evidence of a user choice. The tracker configuration remains unconfirmed. Legacy invalid profiles are retained for review. A change to a standard profile can clear a custom curve.
- The firmware sensor replays retained version notifications on reload. An unreadable candidate goes to review. Missing evidence leaves the diagnostic unknown. Remote offers never establish installed firmware.
- Alerts use fresh readings or eligible new events. Inspect alarm switches and the separate persistent notification preference. Repeated polls can be suppressed during an active alarm. Historical status requires attributed data. A gauge is a display calculation and cannot certify battery health.

## Local actions

An administrator can select **Developer tools → Actions** and choose a single loaded entry. Results are returned in the action response.

| Action | Behavior |
| --- | --- |
| bm7.read_tracker | Initiates Bluetooth communication for a version response, stored crank result or ordinary history. The default history limit is ten records. Never use this to initiate an active test. |
| bm7.pending_history | Lists retained captures, eligibility and schedule status. Eight pending captures pause further acquisition until reviewed. |
| bm7.review_history | Preview first. Supply the exact pending ID, the independently known time of the newest eligible sample with UTC offset and the evidence source. Import explicitly or discard the selected pending capture. Discard cannot be undone. |
| bm7.history_calendar | Supply a month such as 2025-03 and optionally an ISO day and voltage, temperature or SOC series. Local timezone days can span 23 or 25 hours. Check held counts and missing context before interpreting daily flags. |
| bm7.history_schedule | Opt-in Bluetooth history requests at intervals from 900 to 86400 seconds. A restored schedule may resume automatically. Scheduled crank requests also need the abnormal alert and scheduled crank options. Review all three before enabling a schedule. |
| bm7.test_history | Browse by receipt time. Supply the revision when paging. Open an event by ID for detail. For a record without a profile snapshot, an independently supported 12 or 24 V profile, numeric type and source enable a one-time comparison. |
| bm7.import_charge | Offline replay of one already recorded encrypted final result and its original offset-aware receipt time. The operator must establish the tracker and source. This cannot acquire a charge test or prove the test happened. |

A scheduled request time cannot substitute for a sample timestamp. Without independent timing evidence, leave the capture pending. Event receipt, crank device time and historical sample anchors have different meanings. The cranking sensor prefers the latest plausible device timestamp. Check selection_basis and conflicting_event_candidate when the displayed value differs from the most recent receipt. Conflicting latest results stay in the archive with the sensor value unknown. The component keeps candidate records outside HA recorder backfill. No profile submission, clock change, active charging stages, firmware installation or vendor sign-in is required by these controls.

## Installation rehearsal and rollback

Use an isolated HA instance with simulated Bluetooth and no production secrets. Before an authorized upgrade, back up the complete instance including configuration, entry and entity registries, storage and the previous component. Keep the old and new commit IDs. Replace the entire bm7 component directory with one pinned revision. Do not combine it with experimental overlays. Validate configuration before loading it. Keep existing entries. Deleting an entry removes its local archive.

Compare entity IDs, saved options, firmware evidence, archive counts, notification preferences and schedule state before and after reload. Exercise failed unload and cancellation, independent entry removal using disposable fixtures, and recovery without duplicate schedules. If any comparison fails, retain redacted evidence and restore the matching previous component and backup as a pair. Never roll storage back independently of the rest of the instance.

## Future validation handoff

> Validate the pinned bm7 build only in the approved test instance. Preserve the backup and entry identities. Compare saved settings, entity IDs, fresh and failed poll behavior, firmware persistence, archives and schedule recovery against the baseline. Return redacted pass, fail and pending results by entry. Keep physical operations, production deployment and restarts outside this validation unless separately authorized.

See [acceptance results](ACCEPTANCE_TESTS.md), [device checks](HARDWARE_VALIDATION.md) and [current blockers](CHECKPOINT.md).

### Local support

In Home Assistant, go to Settings → Devices & services, find Battery Tracker Plus and use the entry menu to download diagnostics if available. Pick the affected tracker. Check the last update, error class, history schedule, pending count and review flags. The component does not submit a support request. Keep the file private. Review the filename, identifiers, system information and any additional HA sections before sharing a minimal redacted excerpt. Never include credentials, device addresses, location, raw packets or a full log.

### Recover ordinary samples from mixed history

Use bm7.pending_history for one tracker. When samples_only is true, anchor_word_index is the zero-based four-byte word of the newest eligible ordinary measurement. Use bm7.review_history with preview and an independent time for that measurement. Check the recovered count, held event count and any conflicts. Choose import_samples only if the reference is supported. Ordinary import still rejects event captures. Check mixed_capture on calendar points.

After import the inbox keeps the original event evidence under retained_pending_id with samples_imported true. It cannot be imported again. The item still occupies one of eight slots. Use discard on that new ID only when the original evidence is no longer needed. Discard leaves calendar readings intact. Ambiguous captures should remain pending.

### Interrupted profile changes

If diagnostics show configuration_requires_review, a legacy change was interrupted. The integration preserves its local record and treats the resulting device configuration as unknown. Compare the existing device profile independently before relying on it. Loading the entry never retries the write.

### Browsing test history

Use bm7.test_history with optional offset-aware ISO 8601 start (inclusive) and end (exclusive) on receipt time. Limit is 1–50 records, default 25. Keep filters and revision unchanged while paging. The filters apply to detail requests too. HA adaptation for charging history. The newest tied receipt previously produced 13.2 V by arbitrary record ID. Both results now remain visible with conflicting_event_candidate and latest sensors return unknown until a newer unique receipt. This does not establish device event order. Dated cranking events still use device time.

### Offline package verification

At 1d12c31 the tracked component packaged at the bm7.zip root passed CRC, 69-file inventory, import origin and manifest/version checks. The isolated interpreter imported the extracted component with disposable configuration. This tests the tracked layout, not the published workflow artifact, HACS installation or a full HA boot. Run ../ha-test/bin/python -B audit/package_probe.py from the clean repository. Packaged HA 33/33 and file-backed upgrade, reload and entry removal passed with simulated Bluetooth. Repository unit 27/27 and simulated live 12/12 passed separately. Previous legacy comparison remains 77/87 with five distinct conflicts. No release or physical validation.

### Saved entry rehearsal

Packaged HA loader rehearsal at acf4a6e used two synthetic saved v1 entries, real HA registries, sensor forwarding and startup in temporary storage. The test pre-marked bluetooth_adapters and device_tracker as loaded and substituted unavailable polls. No HACS install, real dependency startup or physical evidence. Offline package_probe.py passed. HA component 33/33 plus file-backed storage and loader checks. Verified 24 distinct registrations per entry, saved settings, a renamed unavailable voltage entity, user-disabled temperature, reload and isolated unload. Unit 27/27, simulated live 12/12. Prior legacy comparison 77/87 remains separate.

### Phase 5 candidate decision

Hold publication. The tested component remains version 1.0.3 at 295dba0. No release tag, signed artifact or HACS installation was produced. The package check requires git, zip and the isolated interpreter with audit/requirements-component.txt installed. Run python -B audit/package_probe.py from a clean checkout. It stages only tracked files, runs the release ZIP command without retagging, checks each member and executes the three probes from the extracted package. The second HA instance loads the same disposable storage without reseeding the registry. Bluetooth and device tracker dependencies are simulated.

The five legacy contract conflicts have documented dispositions. The current component cannot conduct an active charging sequence or establish an applied tracker profile. Retain both limitations in any release review. Physical validation and independent release approval remain open.

### Upgrade rehearsal after the compatibility hold

The reference upgrade now retains all 40 original registrations per entry and adds three, including when previous diagnostics were enabled. The restored native preferences menu is independent of TG2. See TG2-01 in APK_HA_MATRIX.md for the remaining client blocker. The fixture uses HA 2025.1.4 with mocked transport and skipped dependency installation. Neither the live registry nor the installed HA runtime has been verified with this package.

**Do not roll back by replacing only the component.** On an isolated copy, a Beta 13 settings save after downgrade omitted pending_history, persistent_alerts, test_archive and version_legacy_review. Use the matching full pre-upgrade backup with explicit restore authorization. Backup job completion does not establish restorability.
