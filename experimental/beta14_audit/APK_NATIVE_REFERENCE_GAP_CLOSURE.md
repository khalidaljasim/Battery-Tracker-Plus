# Beta 14 — native interface and application reference follow-up

Source: Battery Tracker Plus 1.4.4 split APK; SHA-256 of original archive 353477dc9286e3e227abf0eb9b5e7cb87befbb3cc839aac4c28d9d5431d05cd2. Independently rechecked classes.dex (06940009468eb2c9c3c984311a2ad1a2e20b2c6a705062349ae7055e7ed01c38), classes2.dex (82bbdf589e5d2a2e0c384b43d813521b85ca210319391da3892484dc44d238d6), resources.arsc (e47c3490b6be29fa9e6d9ea29acd9f09c528dc48e072063bcb5b9bfbd915627c). Baseline GitHub 12e87e3c68fc1fa89302f6c2814d22e29eeba893. Read-only static inspection, no APK execution or hardware access.

## Native boundary
All six ELF libraries in the ARM64 split were inspected using dynamic symbols, dependency entries and string tables. AVIF, Barhopper, AndroidX ImageProcessingUtil, AndroidX SurfaceUtil and Umeng Spy have matching JNI export class names. Glide WebP exports JNI_OnLoad and contains WebpImage, WebpFrame and WebpBitmapFactory JNI class strings. Across both DEX files, 38 native declarations in nine classes (all in classes.dex), and seven direct System/Runtime library-loading sites were found. The declarations are AVIF 10, ImageProcessingUtil 8, WebpImage 5, BarhopperV3 5, WebpFrame 3, Spy 3, WebpBitmapFactory 2, SurfaceUtil 1, Google Tasks NativeOnCompleteListener 1. The direct loader sites identify all six libraries; WebP has two callers. No tracker-namespace native declaration, tracker-specific JNI export, or matching domain string from the scoped search was identified. The Google Tasks native callback is a separate declaration, not evidence of tracker-native code. This supports treating the six libraries as SDK/platform dependencies for HA functional parity, but does not prove absence of stripped, dynamically registered, encrypted or indirectly reached native behavior. No native instruction-level semantic decompilation was done.

## Extended DEX references
Scanned instruction starts in both DEX files for direct references through field instructions 0x52–0x6d and type instructions 0x1c/1f/20/22/23/24/25, in addition to existing method-reference inventory. Found 5,895 application-namespace field/type sites with zero width mismatches. Eleven previously unattributed obfuscated classes are newly linked; update the signal-based counts from 251 to 262 obfuscated app-linked candidates, and from 2,731 to 2,720 unattributed. These are reference signals, not ownership or behavioral coverage percentages.

| Class | Method/code item | Disposition |
|---|---|---|
| Lah; | onAnimationUpdate 0x1c8558 | RangeSeekBar-related animation; UI adaptation |
| Lc70; | onClick 0x211160 | Feedback media selection and local URI/file handling; G14-17 |
| Ldd1; | intercept 0x8d768 | Vendor HTTP request metadata/signing path; cloud boundary; no credentials copied |
| Lj4; | run 0x193108 | Local error-log file checks and FTP transfer path; G14-17 boundary |
| Ll1; | onAnimationEnd 0x18b1a0 | RangeSeekBar-related animation callback; UI adaptation |
| Lnh; | run 0x1ca1e8 | Firmware update progress UI, including ProgressBar.setProgress; U06 |
| Los0; | onClick 0x249f78 | Calls Llv1.q 0x2b0340, Android Bluetooth permission/enable flow; U07, excluded transport work |
| Lpe; | onClick 0x1b8940 | AddNoActivity navigation with seq extra; D01/D13 |
| Lte; | invoke 0x1bafbc | BatteryInfo list replacement and Lve.v 0x1bfa24 chart refresh; G08/G14-16 |
| Ltn1; | accept 0x2976fc | ChargeBean presentation callback Lsn1.r; G14-01/03 |
| Lwn1; | accept 0x297f38 | CrankVoltBean presentation callback Lvn1.r; G14-01/03 |

## G14-17 refinement: separate background diagnostic transfer path
Lj4.run checks existence of files built via Lsr0.c at 001c/0041, then invokes Lfc.d/i/n/b at 002a–0034 and 004f–0059 respectively. Lsr0.c 0x247bcc constructs date/identifier-derived BatteryTrackerPlus_Android error-log filenames. Lfc.i 0x1af134 contains socket connection and FTP login/type/directory operations; Lfc.n 0x1af538 contains FileInputStream and FTP STOR transfer code. This is additional evidence of a vendor diagnostic transfer path beyond the previously indexed Retrofit feedback interface. Runtime execution, actual destination, contents, consent and transmission success are not verified. No endpoint, identifier, token or credential is published here. HA parity must remain explicitly local: user-initiated redacted diagnostic downloads only, no automatic vendor upload, no FTP client added. Include negative network-side-effect tests for this workflow. This refines G14-17 rather than adding another work package.

## Result and remaining limitations
All 11 newly linked classes have a disposition for the traced reference-bearing method, not all methods of each mixed class. No new enabled tracker command or independently missing local HA workflow identified. Register remains 43 configuration IDs and 18 overlapping work packages. Remaining 2,720 unattributed obfuscated classes require further semantic attribution if whole-APK proof is demanded. Manufacturer/runtime and physical evidence limits remain unchanged. Production implementation is still pending; no code changes to integration, no hardware validation, no HA restart, no Bluetooth reliability changes. Supporting JSON contains the complete reference-site inventory and library evidence; Python script reproduces the scan.
