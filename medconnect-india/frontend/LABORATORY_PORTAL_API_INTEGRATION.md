# AAROGEN — Laboratory Portal API Integration (`LABORATORY_PORTAL_API_INTEGRATION.md`)

## 1. Integrated Backend APIs

| Feature | Method & Path |
|---------|---------------|
| Lab Patients | `GET / POST /api/v1/patients/{labId}/patients` |
| Blind-Index Lookup | `POST /api/v1/patients/lookup` |
| Test Catalog | `GET / POST /api/v1/laboratories/{labId}/catalog` |
| Create Order | `POST /api/v1/laboratories/{labId}/orders` |
| Sample Collection | `POST /api/v1/laboratories/{labId}/samples/{barcode}/collect` |
| Result Entry | `POST /api/v1/laboratories/{labId}/results/ingest` |
| Result Review / Verify | `POST /api/v1/laboratories/{labId}/results/review`, `POST /api/v1/laboratories/{labId}/results/verify` |
| Report Digital Sign | `POST /api/v1/laboratories/{labId}/reports/sign` |
| Staff Members | `GET /api/v1/laboratories/{labId}/members` |
| Reagents / Equipment / QC | `GET /api/v1/laboratories/{labId}/reagents`, `/resources`, `/qc/lots` |

## 2. Missing Backend APIs (Honest Unavailable States Rendered)

- `GET /api/v1/laboratories/{id}/orders` (orders list & tracking)
- `GET /api/v1/laboratories/{id}/samples` & `GET /api/v1/laboratories/{id}/worklists`
- `GET /api/v1/laboratories/{id}/results/pending`
- `GET / POST /api/v1/laboratories/{id}/billing` & `GET /api/v1/laboratories/{id}/analytics`
- `PUT /api/v1/laboratories/{id}/profile` & `GET /api/v1/laboratories/{id}/branches`
- `GET /api/v1/laboratories/{id}/notifications`
