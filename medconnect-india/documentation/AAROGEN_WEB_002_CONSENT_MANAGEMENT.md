# AAROGEN — WEB-002 Consent Management

## 1. Consent Controls (`PatientConsentPage.tsx`)
- Fetches active and pending grants from `GET /api/v1/consent/me`.
- Displays provider name, scope, purpose, request timestamp, and current status (`PENDING`, `APPROVED`, `REJECTED`, `REVOKED`, `EXPIRED`).
- Executes real backend mutations (`POST /consent/{id}/approve`, `/reject`, `/revoke`) and refreshes server state—never optimistically marking consent granted before backend confirmation.
- `PatientAccessHistoryPage` renders `GET /api/v1/consent/me/history` audit events.
