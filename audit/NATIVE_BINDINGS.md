# Phase 4 · ARM64 binding evidence

[Managed Barhopper callers](ENROLLMENT.md) now trace the five declared methods through the bundled scanner. Other wrappers remain pending.

The pinned 1.4.4 package contains six shared libraries in the ARM64 split.
This check compared ELF dynamic symbols with ACC_NATIVE declarations at
eight class ordinals from the saved classes.dex index. No binary was loaded.
The probe verifies the original APKS and DEX hashes and reads the split in
memory. Ordinals and addresses apply only to that build.

| Library | DEX class ordinals | Native declarations | Static evidence |
|---|---|---:|---|
| avif_android | 8752 | 10 | AvifDecoder matches 10 Java exports. JNI_OnLoad also exported. |
| barhopper_v3 | 6105 | 5 | BarhopperV3 matches 5 of 8 Java exports. |
| glide-webp | 2611, 2612, 2614 | 10 | JNI_OnLoad and three groups of method names, descriptors and code pointers. |
| image_processing_util_jni | 797 | 8 | Camera ImageProcessingUtil matches 8 Java exports. |
| surface_util_jni | 1200 | 1 | Camera SurfaceUtil matches one Java export. |
| umeng-spy | 7524 | 3 | Spy matches three Java exports for native ID, version and tag. |

**WebP.** The ten ARM64 relative relocation triples at virtual addresses
0x794b0–0x79598 form five image, three frame and two bitmap factory
entries. Names and parameter/return descriptors agree with DEX prototypes
within each group, including two dispose and two finalize entries. Each
function pointer resolves inside .text. This is static registration table
evidence. Successful runtime registration has not been observed.

**Unmatched exports.** BarhopperV3 createNative, recognizeStridedNative
and recognizeStridedBufferNative have no matching native declaration in
that wrapper. Do not count them as app workflows or assume they execute.

**Relevance.** No matched JNI entry establishes an ApiStores selection,
a tracker read or device deletion. These comparisons establish the binding
surface only. They cannot exclude effects behind native bodies, dynamic
registration, managed callers or downloaded code. Keep all classifications
provisional. Do not add these libraries to HA on the strength of these
matches. Trace remaining managed wrapper callers before deciding relevance.

Run `python -B audit/native_binding_probe.py HANDOVER_ROOT` with the
verified private directory containing apk-audit. The first check validates
the current six-group vendor ledger. It does not prove a missing caller.
