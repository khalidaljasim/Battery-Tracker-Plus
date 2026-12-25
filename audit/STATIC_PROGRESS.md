# APK 1.4.4 static audit checklist · v1

Run `python audit/static_progress.py` or `python audit/local_status.py`.
Use the change in points and the number of items resolved in each category.
This is an evidence checklist. It cannot estimate hours remaining or the
fraction of all instructions understood. The old 155/176 counts whole
ledger rows, including SOURCE and FINAL. Keep that history separate.

| Points | Evidence required |
|---:|---|
| 10 | 5 for verified source and clean indexed baseline. 5 for closing attribution outside the 6,376 linked candidates, including the 62,226 other executable bodies, unlinked classes, manifest entry points and loaders. Require explicit group boundaries and evidence for exclusions. Bring discovered app paths into the review before signing. |
| 30 | 174 workflow rows excluding SOURCE and FINAL. Each earns one unit for an evidenced contract and one for traced behavior and HA relevance. Verified and assessed rows earn both. The 20 abstract vendor contracts earn the first unit through P10-SERVICE and P9-PROXY. |
| 20 | 1,394 named executable methods. Only exact body checks and traced decisions in NAMED_METHODS.tsv count. Open rows and bare citations earn zero. |
| 20 | 4,982 other linked methods. Credit unique IDs for evidenced review or justified exclusion, including grouped proofs. Reuse previous findings. Unmeasured means no reconciled count and earns no points yet. |
| 15 | Three areas worth 5 each. Resource, dynamic and native reviews each earn half for the documented initial checks in static_progress.py and half for closing the corresponding scope below. |
| 5 | Independent final reconciliation against pinned bytes. Check completeness, exclusions, counterexamples, HA decisions, gaps, acceptance criteria and evidence links. No unexplained static work may remain. |

These fixed weights prioritize method evidence (40) and end-to-end behavior
(30). Scope, boundary checks and independent reconciliation protect against
omitting difficult code. Within each area points are proportional to units
verified. Each method belongs to one partition. A workflow measures how
methods work together. Do not award further credit for rerunning a test.
Changing scope or weights requires a versioned baseline and explanation.

## Recording evidence

- Keep the named queue frozen by ID. Extend the body probe and scoring
  vocabulary together as new cases are verified. For other linked methods,
  join saved method_evidence IDs to reviewed evidence before adding entries
  to COVERAGE.json static_score_v1.other_linked. Each ID needs disposition
  reviewed or justified_exclusion, reason and a repository audit evidence
  filename. Both partition hashes use sorted IDs joined with newline, no
  trailing newline. Check membership against the saved private index on
  addition. Full-set checks reject substitutions at closure.
- An unbound contract can earn its second static unit through a reviewed
  AUDIT_TASKS.json static_disposition containing path_review, ha_decision,
  limitations and evidence filename. Require a per-operation explanation
  of triggers, dispatch, consumers, failure paths and observable alternatives,
  including what is absent or unknowable. A missing caller alone is insufficient.
  Keep runtime status partial where appropriate. Never infer disuse.
- Record signoffs under static_score_v1.signoffs with evidence filename,
  decision and limitations. Resources require an accounting of all relevant
  manifest, layout, string and configuration references. Dynamic covers
  reflection, callbacks and loaders. Native covers all libraries, exports,
  registrations and unmanaged effects. Resolve each residual or document
  why no more static evidence is recoverable. A label cannot waive a gap.
- Human review of supporting evidence remains required. The script checks
  ledger consistency, not the truth of prose. Only exact 100 with final
  signoff means complete static accounting within the documented limits.
  Runtime observations, server behavior, HA readiness, automated acceptance
  and physical testing remain independent. Do not change the legacy gate.
