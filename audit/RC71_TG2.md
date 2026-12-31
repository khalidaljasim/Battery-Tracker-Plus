# TG2 saved test views · frontend 9010ec3ea5076c77

The owner’s screenshots and selection sequence guide this display change.
The two buttons open separate views of the selected entry’s local test
archive. Receipt order determines the latest result. A candidate device
time, when available, remains separate. A missing record, waveform or
range provides no evidence about the tracker’s physical state. The app’s
active charging controls remain unavailable. No acquisition logic changed.

## OpenCode prompt for a separately authorized frontend installation

Use the full commit SHA supplied with this prompt on khalidaljasim/Battery-Tracker-Plus,
branch feature/antigravity-support. Verify the successful Antigravity protocol
tests push run for that SHA. From its clean checkout run
`python audit/build_pair.py --output dist` and verify SHA256SUMS in dist.
Check inventory.json for this SHA, 1.0.5-rc.7 and frontend 9010ec3ea5076c77.
Require the loaded backend to match the original RC7 component at
8bbafc9d0829be2e6637605bfb7dc9762fc9f477. Stop on drift or missing evidence.

Install only the five verified web files from bm7-console.zip into an isolated
www/bm7-console-tg2-9010ec3ea5076c77 directory. Reject extra paths or symlinks.
Verify served bytes, MIME types and nested cache keys. Back up testing-ground-2
privately and record its revision. Change only the existing Ducati, Honda
and workspace iframe URLs to that directory under /local/ with the new cache
key. Preserve each page, entity mapping and unrelated parameters. Verify
the three targets before saving, guard against concurrent changes and compare
the complete read-back. Preserve MiCasa, the Batteries overview, navigation
and all shared assets. Do not install a backend, restart, reload entries,
request tracker data, change settings or import anything.

On phone and tablet check both bikes independently. Each detail should show
two choices before any report. Open each and verify the bike name, Back,
scroll clearance and warm-cache navigation. Verify saved values and previous
and newer navigation where available. Expect empty gauges without saved
records. Record unavailable checks as pending. If rollback is needed, restore
only the three prior URLs under a fresh revision guard after checking they
still match the installed targets. Report the revision, checks and backup path.
