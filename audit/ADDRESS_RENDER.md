# Address selection and history rendering

Android 1.4.4 build 29, classes.dex. Replay address_render_probe.py and
event_scope_probe.py with the private files root. No hardware inference.

## Connection and replacement

- 1f7a44 builds the selected list from BatteryInfo sequence 1–4 and
  records whether entries beyond the first are absent. The map reconciliation
  retains an existing MAC value (+88), gives new keys a null placeholder
  (+96), disconnects removed non-null clients (+e4), removes stale keys
  (+e7) and adds missing keys (+116). Membership alone cannot mean connected.
- 1f7c8c reads the incoming client's f field. If the key is absent or
  2afb50 cannot find an enabled default adapter it calls nf.b on that
  client. Otherwise +21 can replace the value for that key. This branch
  does not itself compare old and new GATT handles or prove old callbacks
  were drained. 1f796c calls nf.b on teardown and clears the map at +37.
- The crank sender 1c5f70+1d8 passes the address to 1f77a8. This rejects
  empty address, null command, missing or unready client. 1f7728 gets the
  current value from the map. 1c19b0 checks the client's GATT, readiness
  and characteristic. The GATT field comes from 409198+b2. There is no
  history-handle identity test at this lookup. This does not establish that
  a tracker will deliver the same result in a new session.
- RC6 tests/test_event_boundary.py covers a late notification after cleanup,
  independent entries under transport error, recovery, clean empty history,
  out-of-bounds history and the alert preference constraint. A simulated
  write failure does not prove phone interference. Keep automatic reads
  opt-in and active charging disabled. No new device commands justified.

## Display

422418 synchronizes updates, stores the input list and time before testing
surface readiness, locks the canvas, clears it and formats HH:mm labels
at start + index × 60,000 ms for a positive start. This is label spacing,
not a history sample rate. Both paths reset even on an empty list. First
point moves, later points extend the stroke and fill using VoltPoint index
and voltage. Fill closes at the minimum. Canvas post sites include the
error paths (+17c, +192, +1a3).

4232f8 selects one of four series, resets its path and checks the corresponding
enable flag and list. It uses index-based x coordinates and straight lines,
closing the fill against the minimum with a per-series shader. Neither loop
splits adjacent supplied points on an index jump. Do not import the −1001
break from the distinct 420d50 renderer or draw synthetic HA values across
missing samples. TG2 recorder bars should continue leaving gaps blank.

408888 reads the first chart tick. 4088ac saturates outside the tick range,
returns zero for an empty tick array and interpolates within an interval,
falling back to the interval index for zero width. 4220d0 and 422a90
subtract this fractional index times a quarter of the drawable height
from the padded baseline. See [tick arrays](ALGORITHM_REFERENCE.md).
These are history surfaces, separate from the crank waveform scale.

## Linked register

The 4,982 non-named IDs match the pinned sorted-ID digest. Of 431 credited
IDs, six follow the address logic above, 57 reuse the six fragment and
observer classes reviewed in [EVENT_REVIEW.md](EVENT_REVIEW.md), and 368
satisfy whole-body patterns from named_methods_probe.simple. Those comprise
203 instance reads, 27 static reads, 34 writes, 94 empty returns, seven
Object constructors, two constant field clears and one setter with redraw.
The register keys distinguish equal offsets across DEX files. Credit is
limited to those bodies. No SDK namespace, caller or dependency chain was
excluded on name alone. 4,551 remain without credit.

### P10-AXIS

42214c registers the surface callback, prepares paints and paths, measures
text, allocates six labels at +8f and seeds time and palette state.
422358 loops over labels. The first x coordinate adds half its measured
width, the last subtracts half, and interior labels stay centered on their
positions. These positions are unrelated to crank waveform sampling.
