# AAROGEN — Complete Backend API Audit & Testing Report

**Audit Date:** 2026-12-05  
**Test Database:** Isolated PostgreSQL 18.4 (`infrastructure/test_pgdata`, `127.0.0.1:5433`, role `medconnect_app_user` with `NOSUPERUSER`, `NOBYPASSRLS`)  
**Full Test Suite Result:** **74 passed, 0 failed, 0 skipped** (`23.24s`) across 20 test files (including new `tests/test_endpoint_coverage_audit.py`).

---

## Summary Metrics

1. **Total registered endpoints (OpenAPI operations):** `84` (`83` `/api/v1/*` operations + `1` root `GET /`)
2. **Total implemented endpoints:** `84` (`70` unique logical endpoints + `14` cross-mounted duplicate routes caused by mounting `patients.router` under both `/laboratories` and `/patients` in `app/api/v1/router.py`)
3. **Total unique logical endpoints tested:** `70 / 70` (`100%` of unique backend endpoints exercised via `pytest` + `httpx.AsyncClient` against PostgreSQL 18.4; `12` of the `14` cross-mounted duplicate aliases were not separately called as `/laboratories/*` duplicates, while `/patients/{laboratory_id}/patients` was exercised in `test_critical_security_verification.py`)
4. **Total passed tests:** `74 / 74`
5. **Total failed tests:** `0`
6. **Total blocked tests:** `0` (external Twilio/Gupshup live SMS dispatch is mocked in dev/test via `MockSMSProvider` and HTTP-mocked in `test_critical_security_verification.py`; live NMC/HPR break-glass adapter is intentionally disabled via `ENABLE_VERIFIED_NMC_BREAK_GLASS=False`)
7. **Missing implementations (outside the 11 registered backend modules):** Platform Admin (`/admin/*`), Supplier Portal (`/dashboard/supplier/*`), Printing Partner Portal (`/dashboard/printing-partner/*`), Billing/Subscriptions, live WhatsApp/SMS queue transport in `notifications.py`, S3/object storage in `storage.py`, and `gupshup` SMS provider in `otp_service.py`.
8. **Security vulnerabilities:** None found open in the 11 tested modules; RLS, RBAC, HttpOnly cookies + CSRF, X25519 PoP, Ed25519 signature verification, OTP brute-force lockout, and audit immutability all passed runtime tests.
9. **Database & RLS issues:** `test_multitenant_rls.py` previously failed when `RLS_TEST_DATABASE_URL` defaulted to port `5433` while `DATABASE_URL` in the Windows environment pointed to port `5432`. Aligning both to `127.0.0.1:5433/medconnect_db` verified `medconnect_app_user` (`rolsuper=False`, `rolbypassrls=False`) enforces fail-closed RLS and transaction-local `SET LOCAL` isolation (`74/74` passed).
10. **Bugs fixed / tests added:** Added [test_endpoint_coverage_audit.py](file:///c:/Users/hp/OneDrive/Desktop/Abhi/medconnect-india/backend/tests/test_endpoint_coverage_audit.py) covering the 7 previously untested unique endpoints (`/auth/password-reset/confirm`, `/doctors/me`, `/doctors/laboratories`, `/doctors/notifications`, `PATCH /laboratories/{id}/members/{target_user_id}`, `GET /laboratories/{id}/patients/{patient_id}`, `GET /laboratories/{id}/resources/{resource_id}`).
11. **Remaining problems:**
    - `patients.router` double-mount in [router.py](file:///c:/Users/hp/OneDrive/Desktop/Abhi/medconnect-india/backend/app/api/v1/router.py#L19-L20) (left intact for backward compatibility with `test_critical_security_verification.py:234`).
    - `36 / 84` OpenAPI operations lack typed `response_model` schemas (notably all `13` endpoints in `doctors.py`).
    - `asyncio.WindowsSelectorEventLoopPolicy` deprecation warning on Python `3.14.6`.
12. **Exact commands to start backend and execute all tests:**
```powershell
# 1. Start isolated PostgreSQL test DB (port 5433)
& "D:\Program Files\PostgreSQL\18\bin\pg_ctl.exe" -D "c:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\infrastructure\test_pgdata" -l "pg_test.log" start

# 2. Run full backend test suite (74 tests)
cd c:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\backend
$env:DATABASE_URL="postgresql+psycopg://medconnect_app_user:medconnect_app_pw@127.0.0.1:5433/medconnect_db"
$env:RLS_TEST_DATABASE_URL="postgresql+psycopg://medconnect_app_user:medconnect_app_pw@127.0.0.1:5433/medconnect_db"
python -m pytest tests -v

# 3. Start backend API server
python run_server.py
```

---

## Endpoint-by-Endpoint Audit Table (All 84 Registered Operations)

| Module | Method | Endpoint | Implementation | Functional Test | Authentication | Authorization | Database | Security | HTTP Status | Issue | Fix |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Root | GET | `/` | Implemented | PASS | N/A | N/A | N/A | PASS | 200 | Untyped 200 schema | None |
| Health & Diagnostics | GET | `/api/v1/health` | Implemented | PASS | N/A | N/A | PASS | PASS | 200 | None | None |
| Authentication & Session | POST | `/api/v1/auth/register` | Implemented | PASS | N/A | N/A | PASS | PASS | 201 | None | None |
| Authentication & Session | POST | `/api/v1/auth/login` | Implemented | PASS | N/A | N/A | PASS | PASS | 200 | None | None |
| Authentication & Session | POST | `/api/v1/auth/refresh` | Implemented | PASS | PASS | N/A | PASS | PASS | 200 | None | None |
| Authentication & Session | POST | `/api/v1/auth/logout` | Implemented | PASS | PASS | N/A | PASS | PASS | 200 | Untyped 200 schema | None |
| Authentication & Session | GET | `/api/v1/auth/me` | Implemented | PASS | PASS | N/A | PASS | PASS | 200 | None | None |
| Authentication & Session | POST | `/api/v1/auth/password-reset/request` | Implemented | PASS | N/A | N/A | PASS | PASS | 200 | Untyped 200 schema | None |
| Authentication & Session | POST | `/api/v1/auth/password-reset/confirm` | Implemented | PASS | N/A | N/A | PASS | PASS | 200 | Was untested | Added test |
| Laboratory Administration | GET | `/api/v1/laboratories` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Laboratory Administration | POST | `/api/v1/laboratories` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | None | None |
| Laboratory Administration | GET | `/api/v1/laboratories/{laboratory_id}/members` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Laboratory Administration | POST | `/api/v1/laboratories/{laboratory_id}/members` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | None | None |
| Laboratory Administration | PATCH | `/api/v1/laboratories/{laboratory_id}/members/{target_user_id}` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Was untested | Added test |
| Tenant Resources (RLS) | GET | `/api/v1/laboratories/{laboratory_id}/resources` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Tenant Resources (RLS) | POST | `/api/v1/laboratories/{laboratory_id}/resources` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | None | None |
| Tenant Resources (RLS) | GET | `/api/v1/laboratories/{laboratory_id}/resources/{resource_id}` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Was untested | Added test |
| Patient Management | POST | `/api/v1/laboratories/{laboratory_id}/patients` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | None | None |
| Patient Management | GET | `/api/v1/laboratories/{laboratory_id}/patients` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Patient Management | GET | `/api/v1/laboratories/{laboratory_id}/patients/{patient_id}` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Was untested | Added test |
| Patient Discovery | POST | `/api/v1/patients/lookup` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Patient Discovery | PUT | `/api/v1/patients/me/public-key` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Patient Discovery | GET | `/api/v1/patients/me/reports` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Patient Discovery | GET | `/api/v1/patients/reports/{report_id}/encrypted` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Patient Discovery | POST | `/api/v1/patients/demo-generate-report` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200; dev-only | None |
| Patient Discovery | POST | `/api/v1/patients/otp/request` | Implemented | PASS | N/A | N/A | PASS | PASS | 200 | Mock SMS in dev | None |
| Patient Discovery | POST | `/api/v1/patients/otp/verify` | Implemented | PASS | N/A | N/A | PASS | PASS | 200 | Untyped 200 schema | None |
| Patient Discovery | POST | `/api/v1/patients/register` | Implemented | PASS | N/A | N/A | PASS | PASS | 201 | None | None |
| Patient Discovery | GET | `/api/v1/patients/card` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Patient Discovery | POST | `/api/v1/patients/recover` | Implemented | PASS | N/A | N/A | PASS | PASS | 200 | None | None |
| Patient Discovery | POST | `/api/v1/patients/qr/resolve` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Patient Management (Cross-Mount Alias) | POST | `/api/v1/patients/{laboratory_id}/patients` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | Duplicate mount of `patients.router` | Documented |
| Patient Management (Cross-Mount Alias) | GET/GET | `/api/v1/patients/{laboratory_id}/patients`, `/{patient_id}` | Implemented | NOT TESTED AS ALIAS | PASS | PASS | N/A | NOT TESTED | - | Duplicate mount of `patients.router` | Documented |
| Patient Discovery (Cross-Mount Aliases) | ALL (11) | `/api/v1/laboratories/{lookup,me/*,reports/*/encrypted,demo-generate-report,otp/*,register,card,recover,qr/resolve}` | Implemented | NOT TESTED AS ALIAS | Same as `/patients/*` | Same as `/patients/*` | N/A | NOT TESTED | - | Duplicate mount of `patients.router` in `router.py` | Documented |
| Clinical Diagnostics | POST | `/api/v1/laboratories/{laboratory_id}/catalog` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | None | None |
| Clinical Diagnostics | GET | `/api/v1/laboratories/{laboratory_id}/catalog` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Clinical Diagnostics | POST | `/api/v1/laboratories/{laboratory_id}/orders` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | None | None |
| Clinical Diagnostics | POST | `/api/v1/laboratories/{laboratory_id}/samples/{barcode}/collect` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Clinical Diagnostics | POST | `/api/v1/laboratories/{laboratory_id}/results/ingest` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | None | None |
| Clinical Diagnostics | POST | `/api/v1/laboratories/{laboratory_id}/results/review` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Clinical Diagnostics | POST | `/api/v1/laboratories/{laboratory_id}/results/verify` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Clinical Diagnostics | POST | `/api/v1/laboratories/{laboratory_id}/signing-keys/enroll` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | Untyped 201 schema | None |
| Clinical Diagnostics | POST | `/api/v1/laboratories/{laboratory_id}/signing-keys/{key_id}/revoke` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Clinical Diagnostics | POST | `/api/v1/laboratories/{laboratory_id}/reports/sign` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | None | None |
| Inventory & Reagents | POST | `/api/v1/laboratories/{laboratory_id}/reagents` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | None | None |
| Inventory & Reagents | GET | `/api/v1/laboratories/{laboratory_id}/reagents` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Inventory & Reagents | POST | `/api/v1/laboratories/{laboratory_id}/reagents/{reagent_id}/lots` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | None | None |
| Inventory & Reagents | POST | `/api/v1/laboratories/{laboratory_id}/reagents/consume` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Consent & Medical Sharing | POST | `/api/v1/consent` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | None | None |
| Consent & Medical Sharing | GET | `/api/v1/consent/me` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Consent & Medical Sharing | GET | `/api/v1/consent/me/history` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Consent & Medical Sharing | POST | `/api/v1/consent/{consent_id}/approve` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Consent & Medical Sharing | POST | `/api/v1/consent/{consent_id}/reject` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Consent & Medical Sharing | POST | `/api/v1/consent/{consent_id}/revoke` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Consent & Medical Sharing | POST | `/api/v1/consent/{consent_id}/capsules` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Consent & Medical Sharing | POST | `/api/v1/consent/break-glass` | Implemented | PASS | PASS | PASS | PASS | PASS | 403/201 | Disabled unless `ENABLE_VERIFIED_NMC_BREAK_GLASS=True` | None |
| Doctor Portal | POST | `/api/v1/doctors/profile/enroll` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Doctor Portal | POST | `/api/v1/doctors/encryption-key/challenge` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Doctor Portal | POST | `/api/v1/doctors/encryption-key` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Doctor Portal | POST | `/api/v1/doctors/encryption-key/revoke` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Doctor Portal | GET | `/api/v1/doctors/me` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200; was untested | Added test |
| Doctor Portal | GET | `/api/v1/doctors/laboratories` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200; was untested | Added test |
| Doctor Portal | GET | `/api/v1/doctors/consent-requests` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Doctor Portal | POST | `/api/v1/doctors/consent-requests` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | Untyped 201 schema | None |
| Doctor Portal | GET | `/api/v1/doctors/patients` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Doctor Portal | GET | `/api/v1/doctors/reports` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Doctor Portal | GET | `/api/v1/doctors/reports/{report_id}/encrypted` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Doctor Portal | GET | `/api/v1/doctors/reports/{report_id}/capsule` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200 schema | None |
| Doctor Portal | GET | `/api/v1/doctors/notifications` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | Untyped 200; was untested | Added test |
| Quality Control & Levey-Jennings | POST | `/api/v1/laboratories/{laboratory_id}/qc/lots` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | None | None |
| Quality Control & Levey-Jennings | GET | `/api/v1/laboratories/{laboratory_id}/qc/lots` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
| Quality Control & Levey-Jennings | POST | `/api/v1/laboratories/{laboratory_id}/qc/runs` | Implemented | PASS | PASS | PASS | PASS | PASS | 201 | None | None |
| Quality Control & Levey-Jennings | GET | `/api/v1/laboratories/{laboratory_id}/qc/lots/{qc_lot_id}/runs` | Implemented | PASS | PASS | PASS | PASS | PASS | 200 | None | None |
