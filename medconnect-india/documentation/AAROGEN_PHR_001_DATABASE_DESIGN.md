# AAROGEN PHR-001 — Database Design & RLS

- **Isolated Schema:** `phr_sandbox` (`PHRBase`, separate from production `app.models.base.Base`).
- **Tables:**
  1. `phr_sandbox.record_sources` — normalized provider/upload origin (`LAB`, `DOCTOR`, `HOSPITAL`, `IMAGING`, `PATIENT_UPLOAD`, `OTHER_PROVIDER`).
  2. `phr_sandbox.medical_records` — longitudinal index keyed to `global_patient_id` + `permanent_patient_id` + `category` + `verification_status` + `is_locked` + `current_version`.
  3. `phr_sandbox.medical_record_versions` — append-only versions & amendments (`UNIQUE(record_id, version_number)`), `sha256_digest`, `signer_public_key_hex`, `signature_hex`.
  4. `phr_sandbox.medical_documents` — metadata & wrapped DEK references only (no raw PDF BLOBs in PostgreSQL), random `object_key`, `malware_scan_status`, `provenance`.
  5. `phr_sandbox.record_consents` — `grantee_user_id`, `grantee_role`, `scope`, `purpose`, `consent_version`, `status`, `expires_at`, `revoked_at`.
  6. `phr_sandbox.record_access_logs` — append-only audit log (`ALLOWED` / `DENIED`, `consent_id`, `consent_version`, `purpose`, `action`).
- **PostgreSQL Forced RLS:** `ENABLE ROW LEVEL SECURITY` + `FORCE ROW LEVEL SECURITY` enforced on `medical_records`, `medical_record_versions`, `medical_documents`, `record_consents`, and `record_access_logs` using `global_patient_id = NULLIF(current_setting('app.current_patient_id', true), '')::uuid`. Verified under restricted role `medconnect_app_user` (`rolsuper=False, rolbypassrls=False`).
