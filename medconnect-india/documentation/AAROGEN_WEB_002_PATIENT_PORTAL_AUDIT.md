# AAROGEN — WEB-002 Patient Portal Audit

## 1. Scope & Starting State
- **Target Application:** `medconnect-india/frontend-vite/` (React 19 + TypeScript + Vite + Tailwind CSS + Vitest).
- **Preserved Assets:** `medconnect-india/frontend/` (Next.js 15) remains completely intact and unmodified.
- **Role Isolation:** Doctor Portal (`DoctorPortal.tsx`) and Laboratory Portal (`LabPortal.tsx`) remain untouched from `WEB-001`.

## 2. Backend Contract Audit
- **Mounted Production Routes (`/api/v1/*`):**
  - `GET /patients/me/profile`, `PUT /patients/me/profile` (`backend/app/api/v1/patients.py`)
  - `GET /patients/card`, `GET /patients/me/reports`, `GET /patients/reports/{id}/encrypted`, `GET /patients/me/test-orders` (`patients.py`)
  - `GET /patients/me/medical-history` (`clinical_entries.py`)
  - `GET /patients/me/bills`, `GET /patients/me/booking/{laboratory_id}`, `POST /patients/me/booking/{laboratory_id}` (`billing.py`)
  - `GET /consent/me`, `GET /consent/me/history`, `POST /consent/{id}/{approve,reject,revoke}` (`consent.py`)
  - `GET /laboratories` (`laboratories.py`)
- **Unmounted Sandbox Routes (`backend/app/phr/app.py`, `documents.py`):**
  - `GET /phr/patients/{patient_id}/timeline`
  - `POST /phr/patients/{patient_id}/documents/upload`
  - `POST /phr/patients/{patient_id}/documents/{document_id}/download-authorization`
  - `GET /phr/patients/{patient_id}/documents/{document_id}/download`
  - Not yet mounted in `backend/app/api/v1/router.py`; `frontend-vite` handles `404`/`501` transparently without fabricating data.
