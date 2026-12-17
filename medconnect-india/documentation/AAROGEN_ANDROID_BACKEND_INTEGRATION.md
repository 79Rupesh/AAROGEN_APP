# AAROGEN ANDROID BACKEND INTEGRATION

- **Baseline Artifact:** `apps/android/build/verified/AAROGEN-ANDROID-007-FIX-02-debug.apk` (`0.9.2+11`, `com.aarogen.health`, `189,375,318` bytes, SHA-256 `c6addf635d09e15ef0602e36355eaca78be6b3fbf6a22881cb87cd1c8e577f1c`).
- **Integration Points:** Connects to FastAPI `/api/v1` (`auth`, `patients`, `doctors`, `clinical`, `consent`) via `apps/android/lib/core/api_client.dart` and `pinned_http_client.dart`.
- **Preserved Restrictions:** Mobile pathologist signing remains blocked (`BROWSER_WORKSTATION_REQUIRED`). Physical-device acceptance remains **NOT EXECUTED**.
- **Client Rebuild:** Not required; no Android client source modifications were needed for `BACKEND-INTEGRATION-001`.
