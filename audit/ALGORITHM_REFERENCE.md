# Direct DEX findings

## P10-AXES · Cranking waveform display

41fe68:47–59 builds seven labels from 0s through 6s. 41fcdc clips x to the chart ends and scales the interior evenly across six intervals. With 262a64 the first plotted sample is at 0.01 s. This is the app display convention. 4204f0 ignores null or empty input and sets the animation duration to twice the list size in milliseconds, a separate UI timer.

2978a4:37 → 42055c selects the axis. Mapping 4086f8:19–20 selects branch 3 for Volt24. 408ac4 and 408cd0 give 8–32 V in 4 V steps there and 0–18 V in 3 V steps otherwise. 40899c and 408968 take first and last ticks. 41fd30 clamps the endpoints and 408824 normalizes the interior by (V − min)/(max − min). 4200a0:131,158 draws cubic paths. These bounds differ from the verdict gauge thresholds. Neither interpolation nor axis spacing establishes the physical sampling rate.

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

Suppression reset confirmed at 40967c 03fd–0427. Removing the device from the set on disconnect also restarts both cooldowns, even without a threshold recovery. Event 10 passes live fields and invalid crank sentinels. Event-triggered power updates and advertisement-triggered alerts share this state.

## Multi-device voltage indicator

Lve 1bd660 calls Llv1.b 2af9a4 at 03c1, 07dd, 0bf9 and 1015. Inputs include voltage, whether type equals 1, voltage enum and least SOC voltage. Positive custom cutoff wins. For 6/12/24 V (Lkv1 2af784) the type 1 thresholds are 6.1/12.3/24.6 and others 6.5/13.05/26.1 V. All falls back to 13.05. The comparison accepts equality. 408620 handles All, 6, 12 and 24 with All fallback. The staged advanced_toolkit/history_view.py has matching historical defaults without this override. This indicator alone cannot establish health or a complete SOC calculation.

BatteryInfo 411ee8 reads stored SOC. 4123fc invalidates the curve on a voltage change from a non-null value. 412504 maps empty input to −1, otherwise parses a list and calls Lb70.k(1,list) 210d70 to select its last element. No explicit empty-list guard at this call. Check serialized [] separately from an empty string.

## Daily history status

40a554 0032–0092 and 1c6644 0036–007c parse nonempty historical data and OR two independent flags across samples, stopping when both are set. Empty data starts both at zero. 413594 accepts temperature strictly above 100. Despite the isVoltageError name, 4135bc passes a zero override to 2af9a4 and returns its result directly. With the current device type and nominal voltage the flag means at least one sample at or above cutoff. 40a554 00b4–00c3 writes that flag to batteryVolStatus and the temperature flag to batteryTempStatus. A mixed day can contain both a low voltage sample and a positive Android voltage flag. Keep these meanings separate.

The day status is written via RecordDao before remote acknowledgement. Both use getRecordDateCN. Only 40a554 supplies syncTimestamp string 0. 1c6644 uses the long reference supplied via 1c2848. localZone uses the default timezone offset at upload time divided successively by 60, 60 and 1000 with integer truncation. This loses fractional hours and can use a different DST offset from the recorded day. Preserve timezone-aware historical timestamps in HA.

### Single battery display selection

1ba2a8 at 01f3–020c applies 1b9274 to both power labels. For finite version >=2.2 (float bits 1074580685), selected starts at power 81 for type 2 lead 1, 45 for type 2 lead 2 and 67 otherwise. For lower or absent version it starts at 45 for type 2 lead 2, 61 for other type 2, 67 otherwise. The boolean has no upper clamp.

1b935c separately selects the background. Both paths partition integer power at 0,1,11,21,31,45,51,61,67,71,81,91,100 with fallback outside 0–100. The 45–60 bins distinguish type 2 lead 2. At 61–66 the newer path distinguishes type 2 lead 2 and the older path distinguishes type 1. At 67–80 the newer path distinguishes type 2 lead 1. These are presentation decisions, not SOC conversion, battery health or notification thresholds.

### Multi-device chart alignment

1bc670 sends the existing map to 1b81a8 (sparse key 2 at 0017 → 0213) on IO. It reads checks 0–3, takes the maximum of zero and the first timestamp of each checked nonempty series and substitutes currentTimeMillis if zero. The second pass over all nonempty series retains points at or after that start, skips voltage -1 and preserves original index and timestamp. 1bb030 selector 1 invokes 186edc selector 1 on main, where visibility AND checked state control flags J–M under the chart monitor before b(start,map). A hidden checked series can influence start without being drawn. The voltage cutoff comes from 411e88, populated by 41279c through 412504.

### Charge and crank results

296c1c chooses charge status text 1 OK, 2 high, 3 low. 2978a4 uses crank status 1 OK, 2 low. Other statuses skip these branches. Independently, gauge labels use low below A and high at or above B. For non-24 V, charge A = 13.5 for type 1, else 13, B = 14.7 and C = 16. Crank A = 9.6 for type 1, else 8 and B = 16. Double all bounds on Volt24. Gauge progress interpolates from zero to 60 at A, then to 80 at B. Charge continues to 100 at C. Crank continues the same slope beyond B. 412848 uses mixed float/double, 4128bc and 412b44 float. Truncate before clamping to 0–100 in 426a2c.

41291c and 1cca44 use float arithmetic. Through 30 mV scale to 60. From 31 through 200 subtract float 0.17647059, multiply by 100 then 0.2 and add 60. Above 200 subtract 200, multiply by 0.2 and add 80. This discontinuity matters because 296c1c at 032f branches on raw progress >80 before display clamping.

297e48 filters event 9 by address ignoring case. 297e8c schedules IO on resume, 297e20 unregisters and 297de8 disposes. 1c4080 removes the first positive-zero Float before storing JSON. 412bcc parses a fresh list and removes the first remaining positive-zero Float on each call, returning empty for null. 262a64 at 0013–0049 reads this list repeatedly from the same JSON. It plots x = float((index + 1) × 0.01), y = voltage. 1bb030 selector 13 sends points to BTChart. This chart spacing alone does not establish physical sampling timing.

### History rendering

28e228/28e428, 29b5a8/29b7e4 and 2bcb90/2bcdac accept up to four series. 413614 substitutes soc only when power equals −1. 413638 returns raw temperature and 29b5a8 preserves −1001 before 2b0160 converts other readings to integer Celsius text or float Fahrenheit text. 4135ec handles the separate voltage fallback. 421b04 zeroes hour through milliseconds. 421444 uses integer division and scale for single-day X labels, otherwise formats midnight plus slot × 120000 as MM/dd. Grid endpoints are labels, not extra readings.

421180 clamps coordinates to axis endpoints. Voltage sets proportional false. 4086f8/4089e4 provide ticks [4,5,6,7,8], [9,11,12,13,16], [18,22,24,26,32], [4,6,12,24,32] for 6,12,24,All. 4088ac returns the fractional interval index with endpoint saturation. 420d50 breaks the path at −1001. With extrema enabled and exactly one visible series, 421444:0201–028d skips −1001, uses strict comparisons retaining the first occurrence of ties and omits the minimum when both indices coincide. 420580 handles enabled down/move inspection via 422010.

### Historical motion and notification adaptation

1c4378:02fa–0320 splits two unsigned words and assigns the first directly to TripPointBean.rapidAcce, second to rapidDece. 0465–0491 does the same before the <500 branch at 0496. At 05c1–05cc the getters feed speedUp and speedDown. Historical words retain source order. Applying 1c5754 live max/min ordering to them would invert some records. These values do not establish units or justify automatic import of complex history.

HA opens a connection per poll. Clearing suppression on every intentional disconnect as Android does at 40967c would continually reset cooldowns. Retain the existing staged per-entry latches, persist before delivery, rearm on recovery above each threshold and require elapsed time strictly over 300 seconds. Coalesce simultaneous crossings. Suppress periodic messages while SOC alarms are latched. Independent archived crank alerts require a new positive event. Use opt-in events and separately selectable local persistent notifications. Delivery is best effort, failure does not convert valid telemetry into a failed poll. No phone push or automation is installed.

### Charge guidance and event units

297464:001b–002c gates the step screen by selected connection. 293664, 293968 and 293c38 return when detached. Each uses StepActivity.h and the respective command at 000d–0012, then starts a zero-delay one-second interval and takes seven emissions (0029–0035). The three Lrf selectors 2/3/4 in 1c2734 compute 6 minus the tick. Lpl1 293394 tags 0 and 1 select pager indices 1 and 2 without animation at zero. The final branch finishes the activity at 0032. No receipt is tested at those transitions. The two log-only intermediate responses and independently parsed final body are described in PROTOCOL_SPECIFICATION.md. A timer cannot prove that a physical test succeeded. Keep active initiation blocked.

1c4080:0038–0044 parses hex [12,16) directly into duration. 2978a4:00ec–0106 appends that integer then ms. 1c3e68:004d–005a parses [18,22) as an integer cast to float. 296c1c:032b–034e and 038b–03a4 append the integer value and mV in both gauge branches. These are application display units. The native HA duration and voltage classes retain the old IDs. No statement about instrument accuracy or chart sampling follows.

### Trip distance and fees

2afc30:000b–0081 iterates adjacent coordinates as LatLng, converts degrees to radians and uses the spherical law of cosines with radius 6371 km. NaN becomes zero. Absolute segment lengths accumulate in float32, then English two-decimal formatting is parsed back to float. Empty or singleton lists contribute zero.

In 1c5f70:0052–0063 missing battery data gives two zero strings. 1c5f70:0102–018e and 1c4378:06dc–076c use this distance and parse both consumption and price as doubles. Zero for either yields zero. unit_oil defaults to zero. With zero the fee is price × distance × consumption / 100. Otherwise it is distance / consumption × price. No km-to-miles conversion appears in the second branch between distance and division. Do not assume physical unit correctness from the MPG label. Both fuel and initial total receive a one-decimal string. Detail edits at 41f544:0065–0083 add the two float expenses, promoted to double, to the parsed stored fuel amount and format the total to one decimal with English locale. These calculations have no observed input to SOC, voltage, event measurements or calibration.

## HIST-MIX — first-pass sample clock

In 1c4378 the cursor v14 counts hex characters. 00b4 computes v13 = cursor + 8. After sign handling, 014a saves the slot index. The 0100 branch at 0160–016b moves v13 to v14, restores the index and jumps to 01fe. The 0010 path misses the gap tests and takes 0186–0188, restoring the original cursor. Both reach the 3 V inclusion test. Only accepted values increment the index at 021b. The common 021f adds eight characters. A stop therefore consumes two words but at most one slot. A start consumes one word and at most one slot. The second pass for journey construction is independent. See activity_gap_probe.py for branch operands.

HA deliberately imports only unflagged measurements including signed temperatures. The slot difference from the newest qualifying ordinary sample determines each candidate UTC timestamp at 120 seconds per slot. An intervening qualifying event leaves a hole. A newer qualifying event cannot imply a time later than receipt. No time comes from polling, arrival or a motion extension. Power discontinuities, unknown flags, ambiguous framing and incomplete transfers remain held.
