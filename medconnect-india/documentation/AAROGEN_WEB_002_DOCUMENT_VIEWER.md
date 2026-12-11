# AAROGEN — WEB-002 Secure Document Viewer

## 1. VAULT-002 Integration (`SecureDocumentViewerModal.tsx`)
- Implements the two-step short-lived grant flow defined in `backend/app/phr/documents.py`:
  1. `POST /api/v1/phr/patients/{patientId}/documents/{documentId}/download-authorization` -> receives `{ token, expires_in }`.
  2. `GET /api/v1/phr/patients/{patientId}/documents/{documentId}/download` with `X-Document-Token: <token>`, `credentials: "include"`, and `cache: "no-store"`.
- Renders PDFs (`<iframe>`) and images (`<img>`) via ephemeral `URL.createObjectURL(blob)` revoked immediately on modal close/unmount.
- Never uses public URLs or caches decrypted PDFs in `localStorage` / `IndexedDB`.
- Explicitly classifies `401` (expired session/grant), `403` (revoked consent/unauthorized), `404` (missing document or unmounted route), and `409`/`422` (integrity/verification failure).
