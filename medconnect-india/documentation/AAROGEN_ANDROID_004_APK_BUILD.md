# ANDROID-004 | Debug package | 12 December 2026

| Check | Result |
| --- | --- |
| Path from medconnect-india | `apps/android/build/verified/AAROGEN-ANDROID-004-debug.apk` |
| Identity from aapt dump badging | com.aarogen.health, versionName 0.4.0, versionCode 5, compile SDK 36 |
| Previous baseline | SECURITY-001-FIX was 0.3.1+4. Build 5 follows it. The eight previous files remain separate. |
| Size | 213,698,802 bytes (203.80 MiB) |
| SHA-256 | `ec08c04cad6624e7b911deac48622d99ed18a0ac1006f565134a93982e7e35ce` |
| Signing | Android SDK build-tools 36.0.0 apksigner verify --verbose --print-certs passed with Android Debug and v2 true, v1 and v3 false. Java printed a native access warning. |
| Device | Local TEST ONLY AVD emulator-5556, Android API 30. No physical device was tested. |
| Installation | adb install --no-streaming -r returned Success. The device sha256sum of base.apk from pm path matched Get-FileHash of the preserved artifact. |
| Launch | MainActivity resumed and the welcome screen exposed the AAROGEN and Sign in controls. Performance acceptance remains open. |

## Rebuild procedure

Run from apps/android with the Android Studio JBR and the existing dependencies. Gradle assembleDebug took 300.4 seconds. The build exited 0. Never overwrite an existing verified artifact with a different digest. A later build may have different bytes.

```powershell
flutter build apk --debug --no-pub --dart-define=AAROGEN_ENV=emulator --dart-define=AAROGEN_API_BASE_URL=http://127.0.0.1:8000 --dart-define=AAROGEN_BOOKING_BASE_URL=http://127.0.0.1:8001 --dart-define=AAROGEN_PHR_BASE_URL=http://127.0.0.1:8002
```

This build expects loopback test services. The installed test bridges 8000 and 8001 with ADB to the isolated backend. The separate PHR regression uses its own test configuration. Test servers and credentials are temporary. The APK is not a standalone hosted environment.

## Startup observations

On the first two force-stop launches, am start -S -W returned timeout with wait values of 12,228 and 11,659 ms. Although the activity resumed, the overall verification shell invocation did not exit cleanly. The later ActivityTaskManager Displayed events measured **27,354 ms** and **20,598 ms**. The accessible welcome screen was confirmed independently. These slow starts on a loaded debug emulator require performance follow-up. They do not establish physical-device latency or a release-mode benchmark. There was no release build, AAB signing, R8 acceptance, Play publication or clinical deployment.


## Installed acceptance

The test-only browser and Android run succeeded with one selected case, 8 deselected and 4 warnings in 276.04 s, exit 0. Android's third am wait timed out at 13,941 ms. ActivityTaskManager later recorded **31,206 ms** to display. The test waited for the actual controls and verified credential submission, doctor MFA, dashboard, patient list with search and sign-out. After logout the installed hash still matched and both temporary port mappings were absent. No device performance target was certified. See [the E2E report](AAROGEN_ANDROID_004_E2E_REPORT.md) for scope and [test commands](AAROGEN_ANDROID_004_TEST_REPORT.md) for reproduction.
