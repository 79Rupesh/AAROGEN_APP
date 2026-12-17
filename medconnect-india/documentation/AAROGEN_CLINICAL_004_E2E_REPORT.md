# AAROGEN CLINICAL-004 — End-to-End Acceptance Report

Date: 2026-12-12  
Environment: Disposable PostgreSQL 18.4 (`0026_clinical_004`), FastAPI ASGI (`test_clinical_004.py`), synthetic Doctor & Patient accounts, synthetic Ed25519 keys.

| Stage | Outcome | Notes |
| --- | --- | --- |
| Doctor login + TOTP MFA verification | **PASSED** | Real `/api/v1/auth/login` + `/api/v1/auth/mfa/verify` |
| Unverified Doctor denial | **PASSED** | `403 Forbidden` on `POST /doctors/consultations` |
| Consultation draft create & idempotent replay | **PASSED** | `201 Created` (`v1`), replay returned same `id` |
| Draft hidden from patient | **PASSED** | `GET /patients/me/consultations` returned `0` items |
| Draft update + optimistic concurrency conflict | **PASSED** | `v2` saved; stale `expected_version=1` returned `409 Conflict` |
| Finalization & immutability | **PASSED** | `FINALIZED`; `PUT` rejected with `409 Conflict` |
| Controlled consultation amendment | **PASSED** | `v3` created with `parent_consultation_id`, prior marked `AMENDED` |
| Doctor Ed25519 signing key challenge & PoP enroll | **PASSED** | `201 Created` |
| Prescription draft + ReportLab PDF generation | **PASSED** | `prepare-issue` generated `%PDF` + `pdf_sha256` + canonical payload |
| Bad Ed25519 signature rejection | **PASSED** | `400 Bad Request` + `PRESCRIPTION_SIGNATURE_FAILED` |
| Valid Ed25519 signature issuance | **PASSED** | `200 OK`, `status = SIGNED` |
| Patient A PDF retrieval & SHA-256/Ed25519 verification | **PASSED** | `signature_status = VERIFIED_SIGNATURE`, `%PDF` digest matched |
| Cross-patient PDF denial (Patient B) | **PASSED** | `404 Not Found` |
| Minimal-data QR verification (`/prescriptions/verify/{code}`) | **PASSED** | `valid = true`, zero patient PII or medicine content exposed |
| Prescription amendment (`v2`) | **PASSED** | New `v2` draft & issuance; `v1` preserved |
| Availability slot & overlap prevention | **PASSED** | `201 Created`; overlapping slot rejected with `409 Conflict` |
| Concurrent double-booking prevention | **PASSED** | `asyncio.gather` returned `[201, 409]` |
| Reschedule & Cancel + unauthorized cancel denial | **PASSED** | `201`/`200`; loser cancel returned `404` |
| Non-superuser `medconnect_app_user` PostgreSQL RLS | **PASSED** | `0` rows without `app.clinical_user`; `0` rows for Patient B; `>= 2` for Patient A |
| Live Android emulator CLINICAL-004 UI taps | **NOT EXECUTED** | No Android emulator attached (`adb devices` empty) |
| Physical-device acceptance | **NOT EXECUTED** | No physical Android device attached |
