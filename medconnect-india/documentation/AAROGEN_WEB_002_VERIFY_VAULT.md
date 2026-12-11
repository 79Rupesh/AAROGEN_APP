# AAROGEN — WEB-002-VERIFY Vault & X25519 Status

## 1. VAULT-002 Document Viewer (`SecureDocumentViewerModal.tsx`)
- Requests short-lived download grant via `POST /phr/patients/{patientId}/documents/{documentId}/download-authorization`, then fetches via `GET .../download` with `X-Document-Token` and `cache: "no-store"`.
- Ephemeral `URL.createObjectURL(blob)` is revoked on modal close/unmount; no decrypted PDF is persisted to `localStorage` or `IndexedDB`.
- Explicitly handles `401` (expired grant/session), `403` (revoked consent/unauthorized), `404` (missing document/unmounted route), and `409`/`422` (integrity/checksum failure).

## 2. X25519 Encrypted Report Compatibility
- FastAPI `GET /patients/me/reports` returns `has_patient_capsule: true` for zero-knowledge X25519 reports (`/patients/reports/{report_id}/encrypted`).
- Because `@noble/curves` + `@noble/hashes` X25519 browser decryption is not yet ported to `frontend-vite/`, `PatientLabReportsPage.tsx` now explicitly displays an **"Encrypted Report Decryption Unavailable in Vite"** alert instead of misrouting to `VAULT-002`.
