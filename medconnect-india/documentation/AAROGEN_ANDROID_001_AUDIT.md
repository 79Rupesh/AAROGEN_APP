# AAROGEN ANDROID-001 repository audit

10 December 2026. This milestone extends `medconnect-india` with one native Android app at `apps/android/`. The previous [Android readiness audit](AAROGEN-ANDROID-READINESS.md) found a reusable FastAPI backend and no native Flutter implementation. The worktree had existing changes across the backend, both web clients and existing documentation. The Android work is confined to the new app, milestone documentation and a test-only entry point in the existing disposable database runner.

| Existing area | Inspected source | Decision |
| --- | --- | --- |
| Authentication and authorization | `backend/app/api/v1/auth.py`, `backend/app/api/deps.py`, `backend/app/schemas/auth.py`, `backend/app/main.py` | Native bearer contract for direct FastAPI calls. Browser cookie and CSRF flows stay in place. |
| Patient identity and privacy | `backend/app/api/v1/patients.py`, `backend/app/api/v1/consent.py`, `backend/app/services/patient_id_service.py` | Use server-verified patient association and authorized reads. Creating an account does not imply Health ID enrollment. |
| Doctor and lab portals | `backend/app/api/v1/doctors.py`, `laboratories.py`, `diagnostics.py`, `qc.py`, `backend/app/api/deps.py` | Server roles and membership determine available shells. Authorized clinical actions are future work. |
| Branch and lab sandbox | `backend/app/booking/`, `backend/alembic/versions/`, [LAB-002 closure](AAROGEN_LAB_002_FINAL_CLOSURE.md) | Existing restricted scopes and latest audited revision `0024_lab002_access_enforcement` retained. |
| Reports and PHR | `backend/app/api/v1/patients.py`, `backend/app/api/v1/consent.py`, `frontend-vite/src/` | Use authorized report metadata. Attachments, native key handling and crypto interoperability are future work. |
| NestJS and web | `backend-nest/src/`, `frontend/src/`, `frontend-vite/src/` | No application code changes. Flutter uses FastAPI as the clinical authority. |
| Branding | `frontend-vite/public/branding/aarogen-logo.png`, `frontend/public/branding/aarogen-logo.png` | Matched approved artwork reused in the application and native resources. |

See the [verification report](AAROGEN_ANDROID_001_TEST_REPORT.md) for new execution evidence and the existing [readiness audit](AAROGEN-ANDROID-READINESS.md) for earlier results. No production migration, credential, clinical data, or additional Android database was used.

## Delivery records

| Subject | Record |
| --- | --- |
| Project, package and source inventory | [Architecture](AAROGEN_ANDROID_001_ARCHITECTURE.md) · [Folder structure](AAROGEN_ANDROID_001_FOLDER_STRUCTURE.md) |
| Windows, Flutter, SDK and dependencies | [Toolchain](AAROGEN_ANDROID_001_TOOLCHAIN.md) |
| Native screens, logo, splash and icon resources | [Design system](AAROGEN_ANDROID_001_DESIGN_SYSTEM.md) |
| Actual FastAPI routes and payloads | [API integration](AAROGEN_ANDROID_001_API_INTEGRATION.md) |
| Sessions, role guards and data handling | [Authentication](AAROGEN_ANDROID_001_AUTH_ARCHITECTURE.md) · [Security](AAROGEN_ANDROID_001_SECURITY.md) |
| Commands, results, emulator and artifact | [Verification](AAROGEN_ANDROID_001_TEST_REPORT.md) · [APK build](AAROGEN_ANDROID_001_APK_BUILD.md) |
| Milestone status and follow-up | [Checkpoint](AAROGEN_DEVELOPMENT_CHECKPOINT.md) · [ANDROID-002 through ANDROID-009](AAROGEN_ANDROID_001_REMAINING_WORK.md) |

