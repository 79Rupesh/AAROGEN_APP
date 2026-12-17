# ANDROID-007 | APK size

The verified universal debug archive changed from 214216197 to 176328465 bytes, a reduction of 37887732 bytes (17.69%). Both builds support arm64-v8a, armeabi-v7a and x86_64. The opt-in compact debug task omits the Vulkan validation layer. Leave AAROGEN_COMPACT_DEBUG unset when developing with Vulkan validation. The application still has the Flutter engine, scanning code and the security checks.

| APK entry group | 006 stored bytes | 007 stored bytes |
|---|---:|---:|
| lib/arm64-v8a | 58843120 | 43158760 |
| lib/armeabi-v7a | 35988540 | 35988540 |
| lib/x86_64 | 44958856 | 44958856 |
| libflutter.so | 109630004 | 109630004 |
| libbarhopper_v3.so | 14100440 | 14100440 |
| libVkLayer_khronos_validation.so | 15684360 | 0 |
| libdartjni.so | 256052 | 256052 |
| libimage_processing_util_jni.so | 106392 | 106392 |
| libsurface_util_jni.so | 13268 | 13268 |
| assets | 38190360 | 38198912 |
| debugKernel | 32840838 | 32849390 |
| dex | 8977919 | 8978310 |
| branding | 752413 | 752413 |
| fonts | 593046 | 593046 |
| res | 359121 | 359121 |

Across all ZIP entries, the sum of compressed bytes changed from 189121212 to 173445794, a reduction of 15675418. The remaining archive overhead, calculated as file length minus that sum, changed from 25094985 to 2882671 bytes. Maximum spacing between adjacent local headers after subtracting the earlier entry size fell from 23215864 to 1844238 bytes. Thus 22212314 bytes of the observed reduction reflect archive layout and overhead. Incremental packaging may vary. The 15684360-byte validation library is the major repeatable change in packaged content.

Computed with scripts/android007_apk_review.py using compressed ZIP entries. Engine and individual shared objects overlap ABI totals. The kernel is an asset subtotal. Alignment, metadata and ZIP signing add overhead. Duplicate entries over 1 KiB accounted for 6175 and 6175 stored bytes respectively.

Native PDF rendering uses Android PdfRenderer. A separate packaged PDF engine was unnecessary. Camera and barcode libraries, Dart crypto, secure storage and platform notification work are shared across DEX, kernel and native components. This grouping cannot isolate an exact per-feature cost. There was insufficient evidence to remove any runtime package. No replacement, licensing change or blind version upgrade. English, Hindi, fonts and original branding remain. Logo decode changes target memory.

See RELEASE_BUILD for ABI release/AAB status and PERFORMANCE_COMPARISON for installed size. Archive length, installed footprint, AAB upload and store delivery size are separate measures. Without a Play device specification and verified split delivery there is no reliable download estimate.
