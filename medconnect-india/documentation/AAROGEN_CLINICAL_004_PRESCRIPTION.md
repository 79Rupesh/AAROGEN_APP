# AAROGEN CLINICAL-004 — Digital Prescription & PDF Generation

- **Doctor-Entered Content Only:** Strict Pydantic validation (`MedicineEntry`: `name`, `strength`, `dosage`, `route`, `frequency`, `duration`, `quantity`, `instructions`). No automated prescribing or dosage suggestions.
- **Server-Side PDF Generation:** `PrescriptionPDFService` (`backend/app/services/prescription_pdf.py`) uses ReportLab with HTML/XML escaping (`html.escape`), no remote resource loading, explicit `DRAFT` vs `SIGNED` / `UNSIGNED_ISSUED` status headers, and encrypted storage (`wrap_tenant_dek`).
- **Verification QR:** `verification_code` (`RXV-...`) resolves via `GET /api/v1/prescriptions/verify/{code}` to validity status, Rx number, version, and signer name/NMC number only — no patient PII, no medicine list, no download URL.
