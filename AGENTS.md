Read audit/CHECKPOINT.md first. Run python audit/local_status.py and follow the next local task. Preserve partial work and update evidence, dependencies, coverage, tests and checkpoint together. Keep APKs, extracted code and personal data outside git. No structural rescan without a documented deficiency.

Report static audit points and category deltas using audit/STATIC_PROGRESS.md and python audit/static_progress.py. Keep the legacy workflow ratio, runtime evidence and HA acceptance separate. Reconcile existing evidence before any new body review.

Phase 4 uses action-first tracing. Start with a user or background trigger and trace handlers, predicates, inputs, outputs, failure, persistence and display. Then compare the path with HA and the 20 partial vendor declarations. Preserve unbound declarations without assuming use or exclusion.

Current audit sequence supersedes concurrent development below. Freeze RC3 through phases 1–7. Follow audit/CHECKPOINT.md for the active phase. Keep prior release phase reports as historical evidence. No deployment or tracker operations.

Approved local-release-first exception. The comprehensive local scope in audit/APK_HA_MATRIX.md takes priority. Reconcile each affected workflow against primary evidence before implementation, then use targeted offline regressions. Full APK closure is independently tracked by python audit/next_task.py and is no longer a prerequisite for this scoped work. Keep unresolved and deferred rows in AUDIT_TASKS.json. Do not infer unsupported behavior or device capability. Preserve saved settings and IDs. No live vendor calls, physical tracker writes, firmware flashing, deployment, HA restart or main merge. Keep hardware validation separate. Save verified batches on feature/antigravity-support.

Progressive relevance review supersedes prior optional, cloud-only and exclusion labels. Keep the comprehensive semantic queue active alongside local implementation. For every remaining app function trace actual behavior, purpose, dependencies, inputs, logic and outputs. Record evidence, HA value, disposition and native equivalent in AUDIT_TASKS.json and APK_HA_MATRIX.md. Split mixed paths and preserve unresolved evidence. No disposition by name alone. A release scheduling decision never closes an Android row. Continue corrections and features with established evidence while investigating other functions progressively. Track semantic rows, relevance, component acceptance, tests, physical checks and readiness independently.

## Standing scope for future Home Assistant builds

Keep the existing HA interface and compare functionality with the official app. Exclude GPS tracking, Find Car or Find Motorcycle, parking location maps and navigation, and GPS-dependent trip tracking from every HA build and its acceptance criteria. Retain supported non-GPS trip information and the APK audit evidence. See [the scope decision](audit/APK_HA_MATRIX.md#standing-ha-scope).

## Current battery interface decision

Read audit/CHECKPOINT.md and audit/TG2.md before frontend work. For RC3 use audit/RC3_TG2.md. The existing three TG2 iframe URLs are the only approved dashboard edits. Use isolated assets and leave the shared backend untouched during this TG2-only installation. Preserve the main Batteries page. The earlier proposal to recreate 22 Beta 13 services is superseded. Preserve existing tracker registrations, settings and valid history. Keep all other TG2 components, navigation and dashboards untouched. The experimental copies remain historical evidence. No live install or deployment. Never commit private HA handovers, backups, addresses or credentials.
