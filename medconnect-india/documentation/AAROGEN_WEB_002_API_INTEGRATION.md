# AAROGEN — WEB-002 API Integration

## 1. Mounted Production APIs Used
- `GET /api/v1/patients/me/profile`, `PUT /api/v1/patients/me/profile`
- `GET /api/v1/patients/card`
- `GET /api/v1/patients/me/reports`
- `GET /api/v1/patients/me/medical-history`
- `GET /api/v1/patients/me/test-orders`
- `GET /api/v1/patients/me/booking/{laboratory_id}`, `POST /api/v1/patients/me/booking/{laboratory_id}`
- `GET /api/v1/laboratories`
- `GET /api/v1/consent/me`, `GET /api/v1/consent/me/history`, `POST /api/v1/consent/{id}/{approve,reject,revoke}`

## 2. Unmounted / Missing Backend Contracts
- **PHR-001 & VAULT-002:** `/phr/patients/{id}/timeline`, `/documents/upload`, `/documents/{docId}/download-authorization`, `/documents/{docId}/download` exist in `backend/app/phr/` but are not mounted in `backend/app/api/v1/router.py`.
- **Appointments / Time Slots / Home Collection:** `billing.py` provides lab catalog & idempotent test booking (`POST /patients/me/booking/{lab_id}`), but no appointment time-slot or home-collection scheduling API exists in FastAPI yet; UI does not fabricate slots.
