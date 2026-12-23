# Phase 4 · ARM64 binding evidence

[Managed Barhopper callers](ENROLLMENT.md) now trace the five declared methods through the bundled scanner. See [Phase 4 accounting](PHASE_4.md) for the additional unbound wrapper and residual caller gaps.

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

## Managed callers through the action paths

The action probe compares the invoked DEX method index with the native
declaration, including overloaded methods. 35 of the 37 declarations
have at least one verified managed call site. This count does not measure
execution or full native semantics.

| Action or data source | Managed route and result | Relevance |
|---|---|---|
| Camera frame processing | ImageAnalysisAbstractAnalyzer 30cecc:0060–009b branches into YUV conversion, shift and rotation. 312334, 312118, 312c54, 312ac4, 31283c, 312240 and 312608 call the eight native image operations. CaptureSession 2ed234:0043 uses SurfaceUtil 338fdc. | Camera infrastructure. Do not infer that every transform runs on each barcode. |
| Barcode recognition | See ENROLLMENT.md. Creation, three recognition forms and close have direct JNI callers. | Supplies optional identity input. |
| WebP image handling | 2be61c:0019 stream decode, 1cb70c:000d image creation, 2bde60:001d–0061 frame render and disposal. The factory, frame and image wrappers call all ten registered methods. | Rendering and memory management. No observed measurement consumer. |
| AVIF image handling | 1acc7c:0018 tests format. 1acb7c:001f,005d checks metadata and calls decode. The overloads at 5dad28 and 5dacf4 reach the native versions. 5daec0, 5daddc, 5dadfc, 5dae1c, 5daeec handle decoder lifetime and frame access. | Eight direct targets. No managed caller established for resultToString (57073) or versionString (57074) in the indexed wrapper or its direct client. Do not attribute these to tracker firmware. |
| SDK identity metadata | 5d3284 loads the library. 5d31b4 gates ID on initialization and passes a flag based on SDK 29. 5d325c gates version. 5d31ec computes arguments for the native tag. ZIDManager 5d3418:0011 and 5d3634:0043 consume ID, 5d3a04:0006 reads version. | SDK identity handling is separate from the locally seeded application preference in ACTION_PATHS.md. No demonstrated HA need for device identifiers from this SDK. |

These are client-side paths only. Unmatched Barhopper exports, runtime
binding and unobserved native side effects remain outside this result.
No library was executed and no identity values were read.
