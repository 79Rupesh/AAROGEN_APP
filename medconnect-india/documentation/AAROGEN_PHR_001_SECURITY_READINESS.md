# AAROGEN PHR-001 Security Readiness & Integration Design

**Document Date:** 2026-12-08  
**Scope:** Longitudinal Patient Health Record (`PHR-001`) security architecture preparation. No complete PHR module or production schema change is implemented in `AUTH-004`.

---

## 1. Target Longitudinal Record Scope
AAROGEN will support unified, consent-governed access across:
- Laboratory diagnostic reports & structured test results
- Doctor prescriptions, diagnosis records, & consultation documents
- Discharge summaries, imaging reports, & vaccination records
- Historical medical documents uploaded directly by patients

---

## 2. Core Security & Authorization Architecture Alignment

| Requirement | Existing Foundation | PHR-001 Integration Design |
|---|---|---|
| **Patient ownership of medical records** | `GlobalPatient` (`permanent_patient_id` 14-digit numeric ID, `patient_public_key`, X25519 browser vault) | Every longitudinal document binds to `global_patient_id` with patient-held X25519 key wrapping (`report_key_capsules` pattern), ensuring only the patient or explicitly consented recipients can unwrap DEKs. |
| **Laboratory-originated records** | `DiagnosticReport` + `branch_record_origins` (`ASSIGNED`, `origin_branch_id`) + `PostgreSQL FORCE RLS` | Lab-originated records retain `laboratory_id` + `origin_branch_id` attribution, protected by forced tenant+branch RLS and `TenantSecurityDependency` / branch grant checks. |
| **Doctor-originated records** | `ClinicalEntry` (`clinical_entries`) + `ConsentGrant` (`consent_grants`) + `DoctorEncryptionKey` | Doctor prescriptions, diagnoses, and consultation notes require an active verified doctor profile, X25519 Proof-of-Possession key, and active `ConsentGrant` binding (`clinical_access=True` where applicable). |
| **Patient-uploaded historical records** | Client-side AES-256-GCM + X25519 encryption + `storage.py` path-traversal guard | Patient-uploaded PDFs/images are encrypted client-side (or wrapped to `patient_public_key`) with `origin_type='PATIENT_UPLOAD'`, SHA-256 integrity hash, and zero plaintext server caching. |
| **Document access consent & revocable grants** | `ConsentGrant` (`PENDING`, `ACTIVE`, `REJECTED`, `REVOKED`, `EXPIRED`) + `DoctorReportKeyCapsule` | Every read/download re-evaluates live `ConsentGrant` status, `expires_at > now()`, and scope (`FULL_HISTORY` / `ORDER_ONLY` / `DOCUMENT_SET`); revocation immediately blocks subsequent capsule/ciphertext reads. |
| **Record source attribution** | `branch_record_origins` (`laboratory_id`, `origin_branch_id`, `attribution_state`) | Preserve immutable `origin_type` (`LAB`, `DOCTOR`, `PATIENT_UPLOAD`), `origin_actor_id`, `origin_laboratory_id`, and `origin_branch_id` (or `LEGACY_UNASSIGNED` until dual-reviewer release). |
| **Original signed report preservation** | `PathologistSigningKey` (Ed25519) + `signed_payload` / `content_hash` | Signed laboratory PDFs/payloads are write-once; amendments create a new `version` linked to the prior version without mutating or re-signing historical bytes. |
| **Document access audit** | `AuditEvent` (immutable for runtime role) + `SandboxAuditEvent` + `SandboxDenialLog` | Every grant, revocation, download, view, and denied access records an append-only audit event with `actor_user_id`, `global_patient_id`, `document_id`, `consent_id`, and sanitized metadata (zero PHI). |
| **Secure document delivery** | `storage.py` (local encrypted JSON) + `NotificationService` (`ZERO-PHI` links) | Production target (`VAULT-002`) replaces local disk with private encrypted object storage (S3/GCS), short-lived server-verified streaming (no long-lived public pre-signed URLs), and `Cache-Control: no-store`. |

---

## 3. Prerequisites Before PHR-001 Implementation
1. Production approval and cutover of `AUTH-004` branch-aware session + RLS policies.
2. Resolution of `VAULT-002` private encrypted object storage and KMS/signing key custody.
3. Reconciliation of the `0011_sync_model_columns` orphan Alembic revision against the `0019_numeric_health_ids` lineage.
4. Separate approval for fixing the critical-alert UUID redaction issue identified in [AAROGEN_AUTH_004_REGRESSION_REPORT.md](AAROGEN_AUTH_004_REGRESSION_REPORT.md).
