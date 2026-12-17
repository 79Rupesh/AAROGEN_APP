# ANDROID-006 | Debug artifact

Package **com.aarogen.health**, version **0.8.0+9**. The 0.7.0+8 artifact was verified before choosing unused build 9. Kept all 12 older APKs intact. This debug build is for the isolated emulator only. Do not distribute it to real users.

```powershell
Set-Location apps/android
flutter build apk --debug --no-pub --dart-define=AAROGEN_ENV=emulator --dart-define=AAROGEN_API_BASE_URL=http://127.0.0.1:8000 --dart-define=AAROGEN_BOOKING_BASE_URL=http://127.0.0.1:8001 --dart-define=AAROGEN_PHR_BASE_URL=http://127.0.0.1:8002
```

## Evidence

`apps/android/build/verified/AAROGEN-ANDROID-006-debug.apk`

com.aarogen.health 0.8.0+9, 214216197 bytes. SHA-256 `B30B2712DE7A9B93C6678B1DE404294D10DB6747C5EF34ABA4B682135492875D`. Build completed in 181.8 s. The packaged manifest contains POST_NOTIFICATIONS and USE_BIOMETRIC. InboxEntryActivity is not exported.

After the integration target, the normal Flutter entry point was rebuilt. Build Tools 36.0.0 aapt verified package and manifest version. apksigner verify --verbose --print-certs checked v2 and the Android Debug identity. The verified file was copied only to an unused name and matched the build output. ADB installed with -r on the isolated AVD. The SHA-256 returned by Android for the pm path package matched the verified artifact. No production signing identity was created.

The first cold launch exceeded the am wait timeout. ActivityTaskManager recorded display at 14544 ms. A repeated cold launch completed in 6752 ms, and the packaged test launch took 9526 ms. A HOT foreground return took 365 ms. Total PSS samples were 341023 and 342571 KB on the API 30 AVD. These single debug measurements include host load and emulator overhead. The slow first display remains a performance issue. After the smoke test a fresh COLD start took 4714 ms. Recreating the activity in the same process then gave a WARM start of 3192 ms and PSS of 328809 KB.

## Installed application test

In a separate fresh session from the repository root, using the Android SDK, isolated PG_BINDIR and running AVD

```powershell
$device='emulator-5556'
$env:AAROGEN_ANDROID005_EMULATOR=$device
$env:PYTEST_ADDOPTS='-s -k chromium'
$env:AAROGEN_ANDROID005_INSTALLED='1'
$env:AAROGEN_ANDROID006_INSTALLED='1'
python -u backend-nest/test/run_parity.py --lab002
```

Exit 0 on 13 December 2026. One packaged Chromium-selected acceptance case passed in 160.71 seconds with nine unrelated cases deselected. ADB verified the installed SHA-256 before access. The normal APK reached real isolated FastAPI through loopback ports 8000 and 8001. Staff sign-in, MFA, branch selection, booking desk, scan control, authorized inbox, preferences, the installed 0.8.0 +9 label, current server policy and logout to sign-in passed. The harness has separate checks for the V1 and V2 integration build. No real provider, camera hardware or biometric sensor was exercised by this packaged smoke test.

The configured loopback ports require local test services and authorized ADB tunnels. The harness removes temporary tunnels. Normal launch without the test services cannot demonstrate backend login. This is an isolated development build.
