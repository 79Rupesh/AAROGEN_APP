# AAROGEN — WEB-002-PHR Integration

## 1. PHR-001 Route Integration Design
- Standalone PHR routes in `backend/app/phr/app.py`:
  - `GET /phr/patients/{patient_id}/timeline`
  - `GET /phr/patients/{patient_id}/records/{record_id}`
  - `POST /phr/patients/{patient_id}/records/laboratory`
  - `POST /phr/patients/{patient_id}/records/doctor`
  - `POST /phr/patients/{patient_id}/consents`, `POST /phr/patients/{patient_id}/consents/{consent_id}/revoke`
  - `POST /phr/patients/{patient_id}/records/{record_id}/verify`
  - `GET /phr/patients/{patient_id}/access-history`
- **Production Isolation:** These routes are intentionally NOT mounted in `backend/app/api/v1/router.py` until production cutover approval.
- **Frontend Behavior:** `PatientTimelinePage.tsx` queries `/phr/patients/{id}/timeline` and falls back cleanly on `404`/`501` to mounted `/patients/me/reports` and `/patients/me/medical-history` with an explicit status banner.
