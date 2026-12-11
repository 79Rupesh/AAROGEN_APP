# AAROGEN — WEB-002 Medical Timeline

## 1. Chronological Timeline (`PatientTimelinePage.tsx`)
- Aggregates `GET /phr/patients/{id}/timeline` (when PHR-001 router is mounted) alongside mounted `/patients/me/reports` and `/patients/me/medical-history`, sorted descending by record timestamp.
- Supports all categories: Laboratory Reports, Doctor Consultations, Prescriptions, Diagnoses, Hospital Documents, Imaging Reports, Vaccination Records, and Patient Uploads.
- Includes search input, category dropdown, date range (`from`/`to`) filters, client-side pagination (`PAGE_SIZE = 6`), loading/error/empty states, and `VerificationStatusBadge` on every entry.
- When `/phr/patients/{id}/timeline` returns `404`/`501`, an explicit status banner informs the user that PHR-001 timeline routing awaits production activation.
