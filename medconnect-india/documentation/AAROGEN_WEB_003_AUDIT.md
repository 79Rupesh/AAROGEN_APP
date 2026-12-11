# AAROGEN — WEB-003 Doctor Portal Audit

**Milestone:** `WEB-003 — Complete Doctor Portal Development`  
**Audit Date:** 2026-12-09

## 1. Existing Frontend & Backend Inventory

### Mounted Production Doctor & Clinical APIs (`backend/app/api/v1/router.py`)
1. `GET /api/v1/doctors/me` (`doctors.py`): Doctor profile, `is_doctor`, `is_doctor_verified`, `nmc_number`, `specialization`, `clinic_name`, `encryption_key`, and `counts` (`authorized_patients`, `active_consents`, `pending_requests`, `total_requests`, `shared_reports`).
2. `POST /api/v1/doctors/profile/enroll` (`doctors.py`): Enrolls/updates `nmc_number`, `specialization`, `clinic_name`; always resets `is_doctor_verified = False` until external NMC/HPR verification.
3. `POST /api/v1/doctors/encryption-key/challenge`, `POST /api/v1/doctors/encryption-key`, `POST /api/v1/doctors/encryption-key/revoke` (`doctors.py`): X25519 Proof-of-Possession key enrollment, rotation, and revocation.
4. `GET /api/v1/doctors/laboratories` (`doctors.py`): Lists active laboratories for consent requests.
5. `POST /api/v1/doctors/consent-requests` & `GET /api/v1/doctors/consent-requests` (`doctors.py`): Submits `PENDING` consent request by `permanent_patient_id` + `disclosing_laboratory_id` + `scope` + `purpose` + `duration_hours`; masks patient identity (`PROTECTED-UNTIL-APPROVED`) until `ACTIVE`.
6. `GET /api/v1/doctors/patients` (`doctors.py`): Lists ONLY patients with `ACTIVE`, non-expired consent (`global_patient_id`, `permanent_patient_id`, `full_name`, `disclosing_lab_name`, `clinical_access`, `laboratory_id`, `consent_id`, `scope`, `expires_at`).
7. `GET /api/v1/doctors/reports`, `GET /api/v1/doctors/reports/{report_id}/encrypted`, `GET /api/v1/doctors/reports/{report_id}/capsule` (`doctors.py`): Lists authorized signed reports and delivers fail-closed re-encrypted key capsules + Ed25519 signature + SHA-256 digest (`requires is_doctor_verified`).
8. `GET /api/v1/doctors/notifications` (`doctors.py`): Consent lifecycle audit notifications.
9. `POST /api/v1/doctors/clinical-entries` & `GET /api/v1/doctors/clinical-entries` (`clinical_entries.py`): Append-only clinical writer/reader (`is_doctor_verified` + `ACTIVE` `FULL_HISTORY` + `clinical_access=True`) supporting discriminated `details.kind`:
   - `"Consultation"` (`complaint`, `findings`)
   - `"Clinical note"` (`assessment`, `advice`)
   - `"Diagnosis"` (`diagnosis`, `code`, `notes`)
   - `"Prescription"` (`medicines[]`, `advice`)
10. `GET /api/v1/doctors/consents/{consent_id}/catalog` & `POST /api/v1/doctors/test-orders` (`clinical_entries.py`): Lists active test catalog (`id`, `name`, `test_code`) for the consent's disclosing lab and places diagnostic orders (`consent_id`, `test_codes`, `indication`).

### Incomplete / Missing Backend APIs (Documented, Not Simulated)
1. **Consultation Drafts / Amendments / Appointments:** `/doctors/clinical-entries` is append-only (`POST` + `GET`); no `PUT`/`PATCH` draft/amendment endpoints and no appointment schedule API exist.
2. **Diagnosis Code Catalog:** No `/doctors/diagnosis-codes` endpoint exists; `code` is optional clinician-entered text.
3. **Doctor Ed25519 Prescription Signing:** `ClinicalEntry` is encrypted server-side with `wrap_tenant_dek`; no separate doctor-side Ed25519 prescription signing endpoint exists.
4. **Lab Order Pricing, Branches, Slots & Home Collection:** `/doctors/consents/{consent_id}/catalog` omits pricing and branches; no doctor lab-order history, slot, or home-collection endpoints exist.
5. **PHR-001 & VAULT-002 (`/phr/*`):** Intentionally unmounted in `router.py` (sandbox-only).
6. **Doctor Keystore:** `frontend-vite/src/lib/crypto/keystore.ts` currently covers patient vaults; doctor vault functions (`createDoctorVault`, `unlockDoctorVault`, `saveDoctorVaultToStorage`, etc.) need to be added for parity with `frontend/src/lib/keystore.ts`.

### Reusable Components & Existing Bugs Found
- **Reusable:** `PortalShell`, `ProtectedRoute`, `Card`, `Button`, `StatusBadge`, `LoadingState`, `EmptyState`, `ErrorState`, `LabReportCard`, `EncryptedReportViewerModal`, `reportCrypto.ts`, `keystore.ts`.
- **Existing `DoctorPortal.tsx` Stub Mismatch:** Used incorrect field names (`overview?.is_verified`, `overview?.encryption_key_enrolled`, `overview?.authorized_patients_count`) instead of `/doctors/me` schema (`is_doctor_verified`, `encryption_key`, `counts.authorized_patients`), and had placeholder cards for consultations, orders, and reports.
