# AAROGEN ANDROID-003-FIX build-size analysis

The preserved ANDROID-003 universal debug APK is **194,789,162 bytes**. Its ZIP entries account for **170,254,133 compressed bytes**. The remaining **24,535,029 bytes** are outside the reported entry payloads. Inspection of consecutive local ZIP header offsets found approximately 23.2 MB of slack following one x86-64 library entry and approximately 1.2 MB following one ARM entry. This is assembly overhead in the previous APK.

| ANDROID-003 ZIP payload group | Compressed bytes |
| --- | ---: |
| arm64-v8a native libraries | 53,858,976 |
| x86-64 native libraries | 38,995,248 |
| armeabi-v7a native libraries | 32,716,192 |
| Flutter debug kernel snapshot | 32,457,240 |
| Other Flutter assets | 5,220,790 |
| Fonts | 593,046 |
| DEX | 6,098,095 |
| Android resources and metadata | 314,546 |

`libflutter.so` is the largest native library on each architecture. The ARM64 debug Vulkan validation layer adds 15,684,360 bytes. The Flutter debug kernel and isolate snapshot are generated build content. The branded image is about 0.75 MB and material icon data is about 0.59 MB compressed. The new native QR scanner bundles its decoder for immediate availability in isolated environments. [Scanner Android packaging](https://pub.dev/packages/mobile_scanner)

The installed Flutter tool rejected `flutter build apk --debug --analyze-size --target-platform android-x64` with its release-only restriction. Measurements in this report use actual debug APK archives, including compressed and expanded entry sizes, ABI totals, and ZIP layout. A release build requires separate signing authorization. [Flutter size analysis](https://docs.flutter.dev/tools/devtools/app-size)

## Closure build measurement

The universal debug APK is **213,732,148 bytes**, an increase of **18,942,986 bytes** (9.7%). It retains arm64-v8a, armeabi-v7a and x86-64. Recreating the transient package output still left 24,858,691 bytes outside ZIP entry payloads, so that attempt did not eliminate the archive overhead.

| ANDROID-003-FIX ZIP payload group | Compressed bytes |
| --- | ---: |
| arm64-v8a native libraries | 58,843,120 |
| x86-64 native libraries | 44,958,856 |
| armeabi-v7a native libraries | 35,988,540 |
| Flutter debug kernel snapshot | 32,602,549 |
| DEX | 8,968,614 |
| Other Flutter assets | 5,221,047 |
| Fonts | 593,046 |
| Android resources and metadata | 1,697,685 |

The bundled barcode decoder and its Android dependencies account for most of the increase. The largest added detector entries are 5,909,280 bytes on x86-64 and 4,946,720 bytes on arm64-v8a. The debug Flutter engine files and font total are unchanged. The generated normal app kernel does not contain the closure's synthetic fixture markers.

The archive has no duplicate entry names. Comparing payloads of at least 16 KiB found one identical shader under the package and application resource paths. Its second copy adds 6,175 compressed bytes. The app references the declared runtime packages in its imports. Flutter's localization package also arrives through Material UI and supplies the English and Hindi delegates, so removing the direct declaration would not remove its runtime code.

## ABI-specific debug packages

The original Gradle split attempt was paused while the emulator host was short of memory. The delivered standalone debug variants were then assembled from the verified universal APK by retaining the chosen ABI's full native library set and all shared application resources. The Android SDK aligned the packages before signing. Each variant uses the universal APK's Android Debug certificate and version. APK Signature Scheme v2, archive alignment, package metadata and all entry CRCs were independently checked. [Android zipalign](https://developer.android.com/tools/zipalign) · [Android apksigner](https://developer.android.com/tools/apksigner)

| ABI | APK bytes | Reduction from universal |
| --- | ---: | ---: |
| arm64-v8a | 108,077,287 | 49.4% |
| armeabi-v7a | 85,221,525 | 60.1% |
| x86_64 | 94,183,548 | 55.9% |

Use the universal APK when the device architecture is unknown. Each standalone variant carries the libraries needed for its listed ABI. [Artifact checksums](AAROGEN-ANDROID-003-FIX-SHA256.md)
