# Android debug artifact | 12 December 2026

The 11 previous APKs were retained. The audit identified no prior 0.7.0+8. The version change is in `apps/android/pubspec.yaml`.

```powershell
Set-Location apps/android
flutter build apk --debug --no-pub --dart-define=AAROGEN_ENV=emulator --dart-define=AAROGEN_API_BASE_URL=http://127.0.0.1:8000 --dart-define=AAROGEN_BOOKING_BASE_URL=http://127.0.0.1:8001 --dart-define=AAROGEN_PHR_BASE_URL=http://127.0.0.1:8002
```

The command exited 0. Gradle assembleDebug completed in 142.8 seconds. The exported artifact was copied from the standard application build output after the integration run.

| Item | Verified value |
|---|---|
| Path | apps/android/build/verified/AAROGEN-CLINICAL-005-debug.apk |
| Android application ID | com.aarogen.health |
| aapt version | 0.7.0, code 8 |
| Exact size | 214086217 bytes |
| SHA-256 | `ED244BB7D1031DD43198D1A53DB8A6B94F491238523DC9F9B631BD9145DBFF98` |
| Signing | apksigner verify --verbose --print-certs, v2 true, Android Debug certificate |
| Installation | adb -s emulator-5556 install --no-streaming -r succeeded. Device base.apk SHA-256 matched the host artifact. |
| Cold start | am start -S -W timed out after 11146 ms. ActivityTaskManager subsequently recorded Displayed at 14.357 seconds. The resumed activity was com.aarogen.health/.MainActivity. |

This is a debug build for local loopback services over authorized ADB forwarding. It requires the matching backend, credentials and clinical test data. Do not distribute this binary to patients. No physical-device run, production signing, AAB or Play submission was performed. The exported application and the Flutter integration-test application have distinct entry points.


## Installed package check

The second launch through the packaged acceptance driver reported Status ok with TotalTime 10139 ms and WaitTime 10310 ms. The driver read back the installed hash, forwarded the authorized loopback endpoints, selected the staff role, reached the MFA challenge, opened the branch and booking desk, located the Health ID scan action and confirmed logout. The selected PostgreSQL and UIAutomator test exited 0 in 155.98 seconds. The driver removed temporary ADB mappings. The dedicated AVD was closed. The packaged test did not use the camera or a real Health ID.
