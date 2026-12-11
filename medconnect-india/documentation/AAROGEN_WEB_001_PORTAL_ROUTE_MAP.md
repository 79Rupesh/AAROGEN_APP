# AAROGEN — WEB-001 Portal Route Map

| Route | Portal / Scope | Allowed Roles |
| --- | --- | --- |
| `/` | Public Landing | Unauthenticated (authenticated users redirect to default portal) |
| `/login` | Sign In | Public |
| `/register` | Account Registration | Public |
| `/patient` | Patient Dashboard | `PATIENT` (or `is_platform_admin`) |
| `/patient/health-id` | 14-Digit Health ID & Card | `PATIENT` |
| `/patient/profile` | Patient Profile | `PATIENT` |
| `/patient/timeline` | Longitudinal Medical Timeline | `PATIENT` |
| `/patient/reports` | Diagnostic Lab Reports | `PATIENT` |
| `/patient/prescriptions` | Prescriptions | `PATIENT` |
| `/patient/documents` | Medical Documents | `PATIENT` |
| `/patient/booking` | Diagnostic Test Booking | `PATIENT` |
| `/patient/consent` | Consent Management | `PATIENT` |
| `/patient/access-history` | Record Access Audit History | `PATIENT` |
| `/doctor` | Doctor Dashboard | `DOCTOR` / `is_doctor` |
| `/doctor/patients` | Consent-Gated Patient Search | `DOCTOR` |
| `/doctor/consent` | Consent Requests | `DOCTOR` |
| `/doctor/consultations` | Consultations & Rx | `DOCTOR` |
| `/doctor/orders` | Diagnostic Lab Orders | `DOCTOR` |
| `/doctor/reports` | Authorized Reports | `DOCTOR` |
| `/lab` | Laboratory Dashboard | Active Lab `STAFF` |
| `/lab/governance` | Branches & Staff Governance | `LAB_ADMIN`, `BRANCH_ADMIN` |
| `/lab/catalog` | Test Catalog | `LAB_ADMIN`, `BRANCH_ADMIN` |
| `/lab/inventory` | Reagents & Analyzers | `LAB_ADMIN`, `BRANCH_ADMIN` |
| `/lab/audit` | Laboratory Audit History | `LAB_ADMIN`, `BRANCH_ADMIN` |
| `/lab/intake` | Patient Intake & Registration | `LAB_ADMIN`, `BRANCH_ADMIN`, `RECEPTIONIST` |
| `/lab/orders` | Orders & Billing | `LAB_ADMIN`, `BRANCH_ADMIN`, `RECEPTIONIST` |
| `/lab/collection` | Sample Collection & Barcode | `LAB_ADMIN`, `BRANCH_ADMIN`, `TECHNICIAN`, `PHLEBOTOMIST` |
| `/lab/worklist` | Bench Worklist & Results | `LAB_ADMIN`, `BRANCH_ADMIN`, `TECHNICIAN`, `PHLEBOTOMIST` |
| `/lab/qc` | Quality Control | `LAB_ADMIN`, `BRANCH_ADMIN`, `TECHNICIAN`, `PATHOLOGIST` |
| `/lab/verification` | Pathologist Sign-Off | `LAB_ADMIN`, `BRANCH_ADMIN`, `PATHOLOGIST` |
