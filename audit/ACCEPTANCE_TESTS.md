# Offline baseline

Python 3.12 with pytest 9.2 and pycryptodome 3.21. Run python -m pytest -q tests separately at root (17 passed) and experimental/advanced_candidate (170 passed). Copy beta13_consolidated into a temporary directory, copy beta13_tg2_detail_extension into its tg2 subdirectory and test_gap_corrections.py into tests. Apply both patches there in MASTER_AUDIT order via git apply using absolute patch paths.

Run pytest separately for tests (25 passed) and validation (26 passed). Replace /homeassistant/ in the temporary tg2/validation/test-detail-core.mjs with the absolute temporary tg2 directory plus trailing slash. Node 24 passed 14 checks. No browser or HA runtime certification. Ruff baseline on custom_components and tests reported 55 findings and 13 files requiring formatting.

Run python audit/history_probe.py STAGING_DIRECTORY from repository root. Four synthetic mismatches in five cases. Nonzero records encoding 0, 299 and 300 centivolts were inserted. 301 passed. Mixed 301/300/302 retained all three. Require only 301/302 after primary confirmation. Test zero markers separately. Probe intentionally exits nonzero on discrepancy.
