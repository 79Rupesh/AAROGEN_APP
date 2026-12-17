# ANDROID-007-FIX | Artifact verification

All paths are relative to apps/android/build/verified. Rechecked with Get-FileHash, Build Tools 36.0.0 aapt dump badging and apksigner verify --verbose --print-certs. Each APK passed v2 verification. JDK jarsigner -verify and keytool -printcert -jarfile confirmed the AAB. All are com.aarogen.health 0.9.0. Android Debug certificate SHA-256 A2307AE3A3574D5ADF8588357CE2F5D83D8A5CABD1DA1EA0F248331C49630E05. All are development or packaging artifacts. No production signer.

| Relative file | Build and ABI | Code | Bytes | SHA-256 |
|---|---|---:|---:|---|
| AAROGEN-ANDROID-007-debug.apk | Debug, arm64-v8a, armeabi-v7a, x86_64 | 10 | 176328465 | 2C89B0C7A7EA56837B150BA4A9528BB874624E97D011976536AB9AE19BA24657 |
| ANDROID-007-test-only/app-arm64-v8a-release.apk | Release arm64-v8a | 2010 | 27057811 | 4B9D168A60F57637F46D84CBBDDD7A65B4C6A0BA3ED5D8D8E15C54F92FB4CE26 |
| ANDROID-007-test-only/app-armeabi-v7a-release.apk | Release armeabi-v7a | 1010 | 23107847 | 820B02FA5B61ADDE102F7BC18667C7364C0C62AB2E5E007A30811F46E9150626 |
| ANDROID-007-test-only/app-x86_64-release.apk | Release x86_64 | 4010 | 29351573 | 6556F01FD65BB0F85C21DE03EC24624F26EB6F8DAD7AA32AE47E1430BEAF23D5 |
| ANDROID-007-test-only/app-release.aab | Release, all three | 10 | 64033798 | B91C724B7C7D19945548F01023EC0B1CB985818A8B5DC5D67F3C6125792FFE82 |

The installed base APK digest on emulator-5556 matched build 10 before testing. scripts/android007_apk_review.py measure() rechecked the four compiled manifests and resource bindings. AAB protobuf package, version, backup off, debuggable absent, three ABI entries and R8 mapping metadata verified. Preserve these private test artifacts. No unchanged distributable rebuild. Only diagnostics and integration test code changed in the Android milestone. Flutter integration tests install a separate test entry point.

The approved HTTPS and signing infrastructure required to configure and exercise a non-debug build is missing. Release runtime **BLOCKED**. Installed release testing was not substituted by static verification. Refer to AAROGEN_ANDROID_007_RELEASE_BUILD.md for original build flags, mapping paths and symbol-handling decisions.
