# Direct DEX findings

## Ordinary history correction

Lbg.d 1c4378 00e7–00f9 parses first three hex digits then divides by 100 as float. HistoryBean.getVolt 4135ec returns vol only for sentinel volt = −1. At 01fe–0206 the comparison against 3.0 uses cmpl-float followed by **if-ltz**. Raw file offset 1c4794 is 3a 0b 17 00, a jump of 0x17 code units from 0206 to 021d. Earlier reports incorrectly read if-lez. Exactly 3.00 V is included.

Accepted rows reach 0208 list insertion, 0218 day insertion and 021b counter increment. Lower values skip all three but advance input. For plain flag-zero samples the initial index is zero (009e), timestamp is anchor minus index times 120000 ms (011f–0124), v5 is saved at 014a and restored via 0186/0188/0169. Thus [301,299,302] centivolts yields [301,302] at offsets 0 and −120 s. Do not extrapolate to gap rebasing, zero markers or motion extensions.

## Live telemetry

Lbg.e 1c5754 000b–0099 reads unsigned hex slices. Sign [6,8) equal to one negates magnitude [8,10). Status [10,12), power [12,14), voltage [14,18) divided by 100. Motion [18,22) and [22,26) become max for rapidAcce and min for rapidDece. Preserve both wire fields. At 009b–00ac local time truncates to whole seconds. At 00db–00f6 a list of at least 300 drops 60 leading points before append. With no previous sample the DAO replaces and n runs. Previous status 2 and new status other than 2 enters stop handling 0106–0158 and saves motion fields. At 015d–017b previous sample updates before event throttling, which requires elapsed time strictly above 500 ms. This is not a device sampling guarantee.

## Notification predicates

Lyh0.k 231b5c receives per-device state from Lx4 194118 or Lbg.c 1c4080 00c0–00c8 (the latter passes −1 for both SOC and live status).

- 0022–00c0 abnormal notifications default on. Require crank status 2 and **6 through 18 V inclusive**. Branches 0044 if-ltz and 004a if-gtz admit equality. Elapsed time must strictly exceed configured hours times 3600000. Stores timestamp before notification.
- 00c9–01c6 power defaults on, requires SOC above −1 and address absent from suppression set. Thresholds are float32 0.6 and 0.8 times 100 by default. Lower or equal selects first, otherwise lower or equal to second selects second. Prior age must exceed 300000 ms. A suppressed first branch does not fall through to second. Firing adds address to the set and cancels daily notification for that address. Resolve removal and persistence paths before implementing rearm.
- 01cd–02ec daily defaults on and checks nonnegative SOC and suppression set again. Daily and abnormal use distinct resource arrays with default index 3. Interval comparison is strict. Daily handles status 1, 0 and 2 separately. Unknown status bypasses emission.
