# AAROGEN Android environment configuration

Build settings are explicit in `apps/android/lib/app/configuration.dart`. Provide both `AAROGEN_ENV` and `AAROGEN_API_BASE_URL`. The app stops at its configuration screen if either value is missing or invalid.

| Environment | Main API origin | Optional LAB-002 and PHR origins |
| --- | --- | --- |
| `emulator` | Explicit Android host alias `http://10.0.2.2:PORT`, an ADB-reversed `http://127.0.0.1:PORT`, or HTTPS. Debug builds only. | Same loopback host and scheme as the main API. |
| `local` | Explicit debug loopback HTTP or authorized HTTPS. For USB-connected devices, use ADB reverse with a service bound to the host loopback interface. | Same loopback host and scheme as the main API. |
| `sandbox` | Explicit debug loopback HTTP or authorized HTTPS. | Same host and scheme as the main API. Remote services must use HTTPS. |
| `staging` | Explicit HTTPS origin reachable by the authorized device. | Disabled. |
| `production` | Explicit HTTPS origin. | Disabled. |

A service origin has no path, query, fragment, or credentials. Set `AAROGEN_BOOKING_BASE_URL` and `AAROGEN_PHR_BASE_URL` only for separate, trusted services in the same authorization boundary as the main API. Native bearer session state is scoped to both environment and main origin. The Android debug manifest permits cleartext only on the allowlisted loopback and emulator addresses. The application checks transport before sending credentials. Standard certificate verification applies to every HTTPS connection.

Android also scopes protected patient backups to the configured environment, API origin, and account. Switching either build setting requires signing in to the new scope. A previously enrolled patient can import a compatible backup for the public key registered on that server.

## Build for Android emulator host mapping

```powershell
flutter build apk --debug --dart-define=AAROGEN_ENV=emulator --dart-define=AAROGEN_API_BASE_URL=http://10.0.2.2:8000 --dart-define=AAROGEN_BOOKING_BASE_URL=http://10.0.2.2:8001 --dart-define=AAROGEN_PHR_BASE_URL=http://10.0.2.2:8002
```

## Build for ADB reverse

Start only the authorized isolated services on the development host. The closure APK uses the device loopback addresses below. ADB reverse targets the specific authorized device.

```powershell
adb -s emulator-5554 reverse tcp:8000 tcp:8000
adb -s emulator-5554 reverse tcp:8001 tcp:8001
adb -s emulator-5554 reverse tcp:8002 tcp:8002
flutter build apk --debug --dart-define=AAROGEN_ENV=emulator --dart-define=AAROGEN_API_BASE_URL=http://127.0.0.1:8000 --dart-define=AAROGEN_BOOKING_BASE_URL=http://127.0.0.1:8001 --dart-define=AAROGEN_PHR_BASE_URL=http://127.0.0.1:8002
```

Physical-device staging can use `AAROGEN_ENV=staging` and the explicit authorized HTTPS origin supplied by the deployment owner. For an authorized physical device connected over USB, use `local` for an ADB-reversed development API or `sandbox` for a reachable isolated HTTPS deployment. Server credentials and signing keys stay outside the APK.

Android documents the special host alias and the device loopback distinction. [Android Emulator networking](https://developer.android.com/studio/run/emulator-networking-address)
