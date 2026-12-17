# AAROGEN — Android ABI & Build Verification

## APK Size Reduction Root Cause (`102.93 MB` vs `189.38 MB`)
Inspected APK ZIP entries (`lib/`) in `AAROGEN-SECURITY-002-debug.apk` (`102,930,246` bytes) vs `AAROGEN-ANDROID-007-FIX-02-debug.apk` (`189,375,318` bytes):
- `AAROGEN-ANDROID-007-FIX-02-debug.apk` bundles `libflutter.so` for **all 3 ABIs** (`arm64-v8a`: `58.84 MB`, `armeabi-v7a`: `35.99 MB`, `x86_64`: `44.96 MB` uncompressed).
- `AAROGEN-SECURITY-002-debug.apk` was built with `--target-platform android-x64` for emulator acceptance, so `libflutter.so` is present **only in `x86_64`** (`44.96 MB`), while `arm64-v8a` (`5.08 MB`) and `armeabi-v7a` (`3.33 MB`) contain only native plugin `.so` files (`libbarhopper_v3.so`, `libdartjni.so`, `libimage_processing_util_jni.so`, `libsurface_util_jni.so`).
- **Implication:** `AAROGEN-SECURITY-002-debug.apk` is valid for x86_64 emulators (`Medium_Phone_API_37.0`) and **not** for ARM64 physical devices; future physical-device or release builds must omit `--target-platform android-x64` (universal APK or Play App Bundle).

## Verified Metadata (`aapt2` & `apksigner`)
- Package: `com.aarogen.health`, `versionName='0.10.0'`, `versionCode='12'`, `targetSdkVersion='36'`
- Signature: Debug APK Signature Scheme v2 (`Verifies`, `v2: true`)
- SHA-256: `89D1F5D4BA9EBA1EBF6A606DF425D38688F1466934A9CC19F5196134C8608852`
- Build config (`build.gradle.kts`): `isMinifyEnabled = true` and `isShrinkResources = true` apply to `release` only (not `debug`).
