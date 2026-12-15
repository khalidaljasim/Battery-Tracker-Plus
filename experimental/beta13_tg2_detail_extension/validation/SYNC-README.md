# TG2 detail extension sync bundle

New frontend: www/bm7-console/detail.* and detail-core.mjs; documentation in the same directory.
core.mjs and contracts.json are unchanged dependencies included for reference.

Dashboard fragments are keyed by existing view path. Merge the freshness card into the existing hero section and insert the new iframe section after Tracker & Bluetooth. Apply the listed Ducati measurement overrides without replacing styles, dimensions, actions or entity IDs. Read/backup current TG2 first; preview through HAB dashboard patch, review a complete diff, apply with its base_revision, read back, then screenshot. The fragment file is documentation, NOT a complete replacement dashboard or directly executable HAB root patch.

Tests (no HA credentials, no live mutation):
- BM7_CONSOLE_ROOT=/path/to/www/bm7-console node --test validation/test-detail-core.mjs
- BM7_WWW_ROOT=/path/to/www python validation/test-detail-browser.py
  Requires Playwright and a Chromium installation. Set PLAYWRIGHT_BROWSERS_PATH if needed.
  Keep detail-fixture.json beside the browser test. All positive hardware/mutation fixtures are isolated.

The complete private dashboard, backups and diagnostics are intentionally excluded.
No GitHub commit or push has been performed.
