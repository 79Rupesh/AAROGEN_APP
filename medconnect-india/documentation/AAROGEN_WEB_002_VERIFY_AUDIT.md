# AAROGEN — WEB-002-VERIFY Independent Audit

## 1. Scope & Verification Method
- Independently inspected `medconnect-india/frontend-vite/` against live FastAPI routers (`backend/app/api/v1/{router.py,patients.py,consent.py,clinical_entries.py,billing.py}`) and sandbox PHR/Vault modules (`backend/app/phr/{app.py,documents.py}`).
- **Critical Finding:** Reading the actual backend response models uncovered **6 real API contract mismatches** between `WEB-002` TypeScript types/components and the FastAPI backend:
  1. `GET /patients/card` returns `permanent_patient_id` (not `global_patient_id`). **[FIXED]**
  2. `GET /patients/me/reports` returns `report_id`, `test_title`, `reported_at`, `has_patient_capsule` (not `id`, `title`, `created_at`). **[FIXED]**
  3. `GET /consent/me` returns `status: "ACTIVE"` (not `"APPROVED"`), `requesting_doctor_name`, `disclosing_lab_name`, `created_at` (not `requested_at`). **[FIXED]**
  4. Expired consents (`expires_at` in past) must not render active/revoke controls even if raw status is `ACTIVE`. **[FIXED]**
  5. `GET /patients/me/medical-history` returns `{ id, doctor, patient, created_at, details: { kind, diagnosis, notes, medications } }`. **[FIXED]**
  6. `GET /consent/me/history` returns `{ id, event_type, created_at, details }` and `GET /patients/me/test-orders` returns `order_status` / `sample_status`. **[FIXED]**

## 2. Classification of Remaining Issues
- **BLOCKED BY BACKEND:** `PHR-001` & `VAULT-002` routes (`backend/app/phr/`) are not mounted in `backend/app/api/v1/router.py`.
- **BLOCKED BY BACKEND:** Appointment time-slot & home-collection scheduling APIs (`LAB-002`) do not exist yet.
- **HIGH:** Client-side X25519 envelope decryption (`@noble/curves`) for `/patients/reports/{id}/encrypted` is not yet ported to `frontend-vite/` (now explicitly surfaced as unavailable rather than misrouting to VAULT-002).
