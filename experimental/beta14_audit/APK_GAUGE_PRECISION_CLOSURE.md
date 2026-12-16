# G14-03 follow-up — exact voltage gauge arithmetic

Source: original Battery Tracker Plus 1.4.4 DEX files reopened. SHA256 independently checked: classes.dex 06940009468eb2c9c3c984311a2ad1a2e20b2c6a705062349ae7055e7ed01c38; classes2.dex 82bbdf589e5d2a2e0c384b43d813521b85ca210319391da3892484dc44d238d6; resources.arsc e47c3490b6be29fa9e6d9ea29acd9f09c528dc48e072063bcb5b9bfbd915627c. Local Beta13 presentation.py Git blob ef942b3e3418ca210f372476bd5518588834366c matches GitHub 355a211c0262e5391220bd4d08f7f49d0c198bd0.

## Direct bytecode trace
ChargeBean.getNoLoadVoltProgress code item 0x4128bc: 0008–000e uses float division, float multiplication by 0.6 then by 100 and float-to-int; 0017–0027 uses float subtraction, division, multiplication by 100 and 0.2 and addition of 60 or 80. ChargeBean.getLoadVoltProgress 0x412848: 0006–0011 uses float division followed by float-to-double, multiplication by double 0.6 and 100, double-to-int; 001e–0026/0028–0030 performs float subtraction/division/multiplication by 100 then double multiplication by 0.2 and addition of 60 or 80. CrankVoltBean.getVoltProgress 0x412b44: 0008–000e and 0010–001b use the same float operation order as no-load gauge, with only two threshold segments.
Lsn1.r 0x296c1c invokes no-load method at 0141/0195/01e0 and load method at 023c/0290/02db; Lvn1.r 0x2978a4 invokes crank method at 012a/0181/01cf. All are presentation calculations, not health classifiers.

## Synthetic differential comparison
Imported the unmodified local Beta13 presentation helpers directly using a temporary package namespace (no HA dependency or live device). Compared actual charge_gauge and crank_gauge results against a Python model of the traced DEX operation order with IEEE-754 binary32 rounding at each float operation, double operations where bytecode explicitly widens and truncation at the final integer conversion. For each of 12/24V and supported battery types 1/2, enumerated centivolt inputs from zero through the corresponding upper display threshold inclusive, for no-load, load and crank. 28,812 cases, 131 differences, maximum absolute difference one raw display point. This is a synthetic source-comparison experiment, not Android execution or a hardware test.

| Voltage | Type | No-load differences | Loaded differences | Cranking differences |
|---|---|---:|---:|---:|
| 12 | 1 | 7 | 22 | 3 |
| 12 | 2 | 3 | 14 | 0 |
| 24 | 1 | 10 | 43 | 3 |
| 24 | 2 | 5 | 21 | 0 |

Examples (HA, DEX-derived): 12V type2 no-load 15.48V -> (92,91); 15.87V -> (97,98); type1 crank 9.12V -> (56,57); type2 load 9.75V -> (45,44). Inputs are synthetic, not measurements from either motorcycle. Some differences occur outside a plausible operating range; do not interpret the enumerated grid as a recommended test range.

Reproduction model: let f denote binary32 rounding. Convert input and thresholds to f. For x<=a, q=f(x/a); no-load/crank raw=int(f(f(q*f(0.6))*100)), load raw=int(q*0.6*100) using binary64 for the latter products. Otherwise select segment (lo,hi,base)=(a,b,60) or (b,c,80); p=f(f(f(x-lo)/f(hi-lo))*100); no-load/crank raw=int(f(f(p*f(0.2))+base)); load raw=int(p*0.2+base). Preserve display clamping separately from raw progress.

## Acceptance refinement
Use distinct loaded/unloaded helpers or explicit mode and exact operation order, preserve response field compatibility, existing thresholds and 6V assessment boundary. Keep raw/display values separate; test all supported profile branches, thresholds, centivolt grid and out-of-range handling. Restrict any new named-profile API to supported types; retain compatibility of existing numeric APIs unless documented migration. Do not reinterpret reported device status as gauge-derived health. This is a minor presentation parity discrepancy, not a battery measurement or electrical safety defect. The existing G14-03 item is refined; no new gap ID.

No production changes, HA restart, hardware tests, new BLE operations or Bluetooth reliability investigation. Full regression suite not executed. The previously interrupted charging/localization follow-up is not claimed as synchronized by this commit.
