# AAROGEN ANDROID-003 repository audit

| Area | Existing source | Native use |
| --- | --- | --- |
| Android foundation and account recovery | `apps/android/lib/app/app.dart`, `features/auth/`, `android/app/src/**/AndroidManifest.xml` | Preserve the Flutter entry point, workspace guard, REST client, approved branding and recovery screens. |
| Patient identity | `backend/app/api/v1/patients.py`, `backend/app/services/patient_id_service.py` | Read the existing 14-digit ID and QR payload. |
| Report signing and patient history | `backend/app/api/v1/patients.py`, `backend/app/api/v1/diagnostics.py`, `backend/app/booking/release.py` | Verified payload and patient capsule. The clinical release stays behind FastAPI authorization. |
| Web keys and report crypto | `frontend-vite/src/lib/crypto/keystore.ts`, `frontend-vite/src/lib/crypto/reportCrypto.ts` | Match key backup and report encodings in Flutter. |
| Branch appointments | `backend/app/booking/app.py`, `contracts.py`, `scheduling.py`, `quality.py`, revisions 0021–0024 | Reuse branch eligibility, price, scheduling, capacity and TEST ONLY QC fixtures in the separate sandbox. |
| Consent and clinical history | `backend/app/api/v1/consent.py`, `clinical_entries.py` | Render own records and explicit grant actions. |
| PHR and encrypted documents | `backend/app/phr/app.py`, `documents.py`, `vault.py` | Reuse isolated vault, scanning and document grants. |
| Browser and parity frontends | `frontend-vite/src/pages/patient/`, `frontend/src/features/patient/`, `backend-nest/test/run_parity.py` | Reuse API evidence. FastAPI remains the clinical writer. |

ANDROID-001 and ANDROID-002 versioned APKs are retained under `apps/android/build/verified/`. The native feature set is described in [the architecture](AAROGEN_ANDROID_003_PATIENT_ARCHITECTURE.md) and [API matrix](AAROGEN_ANDROID_003_API_MATRIX.md).

