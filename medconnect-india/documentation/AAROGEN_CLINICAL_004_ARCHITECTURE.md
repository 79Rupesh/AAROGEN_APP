# AAROGEN CLINICAL-004 — Architecture

## 1. Design Principles
- **Authoritative Writer:** FastAPI (`backend/app/api/v1/clinical_004.py`) remains the sole clinical writer.
- **Identity & Consent Preservation:** Reuses `GlobalPatient.id` + `permanent_patient_id` (14-digit Health ID) and `ConsentGrant` (`FULL_HISTORY` + `clinical_access=True`). Health ID is never used as an authentication credential.
- **Key Separation:**
  - `DoctorEncryptionKey` (X25519) — report capsule decryption only.
  - `DoctorSigningKey` (Ed25519) — doctor prescription signing only.
  - `PathologistSigningKey` (Ed25519) — laboratory diagnostic report signing only.
- **Encrypted-at-Rest Clinical Payloads & PDFs:** Consultation payloads, prescription medicine lists, and generated PDF bytes are encrypted using `wrap_tenant_dek(..., consent_id)` in PostgreSQL JSONB (`encrypted_payload`, `encrypted_content`, `pdf_encrypted`).
- **Sandbox/Production Isolation:** No production migrations executed; no sandbox routers mounted into production.
