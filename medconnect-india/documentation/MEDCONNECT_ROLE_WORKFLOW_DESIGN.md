# MedConnect India — Role Workflow Design

- **Patient:** OTP Registration -> Permanent Patient ID & QR Card -> Initialize Security Vault -> Receive Lab Reports -> Decrypt in Browser -> Approve/Reject/Revoke Doctor Access (Zero-Knowledge Key Re-Wrapping).
- **Doctor:** Enroll Profile (Unverified until external NMC/HPR) -> Create Doctor X25519 Vault (PoP) -> Request Patient Consent -> View Authorized Patients & Shared Reports -> Verify Ed25519 Signature & Decrypt PDF (when `is_doctor_verified=True`).
- **Lab Owner / Admin:** Monitor live RLS tenant metrics (Patients, Catalog, Reagents, Equipment, QC Lots) -> Manage Staff & Lab Workbench (`/lab`).
- **Lab Technician:** Sample Collection -> ZPL Barcode Generation -> ASTM/HL7 Analyzer Ingestion -> Bench Review & Westgard QC.
- **Pathologist:** Clinical Result Review (units, reference ranges, abnormal/panic flags) -> Ed25519 Digital Signature & Report Certification.
- **Receptionist:** Patient Registration -> Blind-Index Lookup & QR Resolution -> Test Booking & Sample Intake.
- **Supplier / Printing Partner:** Phase 6 B2B modules (honestly marked unavailable until backend APIs are implemented; printing enforces scoped, expiring, audit-logged access).
- **Platform Admin:** Tenant onboarding and governance only; least-privilege prevents unnecessary PHI exposure.
