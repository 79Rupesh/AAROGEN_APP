# AAROGEN — WEB-002-VAULT Integration

## 1. VAULT-002 Document & Encrypted Report Integration
- **VAULT-002 Sandbox Documents (`backend/app/phr/documents.py`):**
  - `POST /phr/patients/{patient_id}/documents/upload`
  - `POST /phr/patients/{patient_id}/documents/{document_id}/download-authorization` (returns 60-second short-lived token)
  - `GET /phr/patients/{patient_id}/documents/{document_id}/download` (requires `X-Document-Token`, `Cache-Control: no-store`, commits audit before streaming)
  - Consumed by `PatientDocumentsPage.tsx` and `SecureDocumentViewerModal.tsx`; handles `404`/`501` sandbox unmounted state without fabricating responses.
- **Mounted Zero-Knowledge Reports (`backend/app/api/v1/patients.py`):**
  - `GET /api/v1/patients/reports/{report_id}/encrypted` returns `EncryptedReportResponse` (`ciphertext`, `nonce`, `key_capsule`, `content_sha256`, `signature_ed25519`, `signer_public_key_hex`, `metadata_payload`).
  - Consumed by `EncryptedReportViewerModal.tsx` in `frontend-vite/`.
