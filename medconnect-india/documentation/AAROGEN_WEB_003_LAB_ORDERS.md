# AAROGEN — WEB-003 Laboratory Test Orders

## 1. Implementation (`DoctorOrdersPage.tsx`)
- Selects an authorized patient (`FULL_HISTORY` + `clinical_access === true`) from `GET /api/v1/doctors/patients`.
- Loads active diagnostic catalog (`id`, `name`, `test_code`) from `GET /api/v1/doctors/consents/{consent_id}/catalog` with search filtering.
- Submits diagnostic orders via `POST /api/v1/doctors/test-orders` (`consent_id`, `test_codes`, `indication`).
- **Backend Limitations Disclosed:** Catalog pricing, branch selection, doctor order history, appointment slots, and home-collection scheduling are not exposed by the backend (`LAB-002` / `BRANCH-002` pending).
