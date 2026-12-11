# AAROGEN — WEB-002 Patient Document Upload

## 1. Upload Workflow (`PatientDocumentsPage.tsx`)
- Supports PDF, PNG, and JPEG files up to 10 MB with client-side MIME and size validation before upload.
- Categories: Previous Lab Report, Prescription, Discharge Summary, Imaging Report, Vaccination Document, Medical Certificate, Other Medical PDF.
- Submits `multipart/form-data` with `X-CSRF-Token` and `credentials: "include"` to `POST /api/v1/phr/patients/{patientId}/documents/upload`.
- Displays upload progress bar and explicit `404`/`501` sandbox notice if VAULT-002 routes are not mounted in production.
- Every patient-uploaded document is attributed as `PATIENT_UPLOAD` and rendered with `VerificationStatusBadge` = `UNVERIFIED` until an authorized verification workflow completes.
