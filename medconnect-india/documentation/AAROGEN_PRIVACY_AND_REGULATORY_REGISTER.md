# AAROGEN — Privacy, Data Governance & Regulatory Applicability Register

**Milestone:** `CLINICAL-ACCEPTANCE-001` · **21 December 2026** · **TEST ONLY**

> [!IMPORTANT]
> This register documents **technical software readiness** observed in isolated synthetic environments. It does **not** establish legal compliance, statutory applicability, ABDM certification, or regulatory approval. Qualified legal, privacy, and healthcare professionals must review and determine formal obligations prior to any live use.

## 1. Data Inventory & Minimization Summary
| Data Category | Primary Storage (PostgreSQL / Vault) | Authorized Accessors | Key Safeguards | Retention & Deletion Status |
|---|---|---|---|---|
| Patient identity & 14-digit Health ID | `global_patients`, `lab_patient_records` | Patient, Reception/Lab Admin (tenant-scoped), verified Doctor (with consent) | Server-generated 14-digit numeric Health ID; no auto-merge on name/phone/DoB; phone blind index | Deletion requests logged non-destructively in `admin_privacy_requests`; retention rules awaiting legal review |
| Contact & OTP telemetry | `users`, OTP/notice tables (`mobile_notice.*`) | Account owner, auth service (restricted worker via lease RPC only) | HMAC-peppered OTPs; push/SMS/email carry zero lab result values or diagnoses | Ephemeral OTP/rate counters bounded; notice outbox audited |
| Clinical orders, samples, results & QC | `test_orders`, `samples`, `test_results`, `qc_runs`, `booking_sandbox.*` | Branch-assigned lab staff, Pathologist, Gateway (staging only, cannot release) | `FORCE RLS`; DEK-sealed `observation_history` & `safety_review`; mandatory QC + review gates | Immutable pre/post-release audit trails; automatic destructive jobs **NOT enabled** |
| Signed reports, PHR & Rx | `diagnostic_reports`, `report_key_capsules`, `clinical_prescriptions`, `clinical_consultations`, PHR VAULT | Patient, issuing lab/doctor, consented doctor (within scope/expiry) | X25519 + AES-GCM encryption, Ed25519 signatures, malware fail-closed quarantine, short-lived grants | V1/V2 immutable; cancelled Rx blocked from PDF/QR use; PHR deletion requests non-destructive |
| Financial & audit records | `lab_invoices`, `finance_*`, `audit_events`, `admin_audit_logs` | Branch billing, dual-control Finance reviewers, scoped Admin capability holders | Balanced finalized ledger triggers, branch isolation, append-only audit logs | Audit & ledger triggers forbid mutation/deletion |

## 2. Dependent & Guardian Accounts Assessment
- **Current Status:** **NOT IMPLEMENTED / BLOCKED.** Unrestricted family or dependent switching is deliberately absent. Implementing delegated minor/guardian access requires verified relationship proofs, age-of-majority transition, independent consent revocation, and explicit legal/clinical policy sign-off.

## 3. Terminology & Interoperability Assessment (Non-Compliance Statement)
- **Code/Metadata Support:** Internal identifiers (`parameter_code`, `test_catalog`) and HL7/ASTM synthetic gateway profile parsers exist. Standardized fields do **not** imply LOINC, SNOMED CT, ICD-10/ICD-11, or HL7 FHIR conformance or licensing; all external reference ranges and terminology licenses must be supplied and licensed by the operating entity.

## 4. Indian Healthcare Privacy & Regulatory Applicability Register (For Counsel)
| Area | Relevance to Review | Technical State in Software | External Action Required Before Production |
|---|---|---|---|
| **DPDP Act & Rules** | Personal & sensitive health data processing, notice, consent, grievance, fiduciary duties | Explicit opt-in doctor consent, revocation, privacy requests (`ACCESS`, `CORRECTION`, `EXPORT`, `RESTRICTION`, `RETENTION_REVIEW`, `DUPLICATE_IDENTITY`, `DELETION`, `GRIEVANCE`) | Final legal privacy notice, DPO designation, minor/guardian rules, vendor DPAs |
| **IT Act / SPDI Rules** | Reasonable security practices & sensitive personal data handling | Argon2id, MFA step-up, TLS 1.2/1.3, RLS, X25519/AES-GCM, RBAC | Third-party security audit & signed security policy |
| **CERT-In Directions** | Incident reporting timeline (6-hour window where applicable), synchronized logging | UTC timestamps, append-only audit logs, incident response runbook | Authorized log retention infrastructure & organizational SOP |
| **Clinical Establishments / NABL / ISO 15189** | Laboratory registration, qualified signatory accountability, QC & sample integrity | Lab/branch approval workflow, qualification metadata & `review_due`, versioned QC, mandatory pathologist signing | Jurisdiction legal counsel assessment, actual NABL/state registration & clinical director sign-off |
| **Telemedicine / NMC / Pharmacy** | Registered practitioner verification, prescription validity | Doctor verification workflow (`qualification_ref`, `evidence_ref`, `review_due`), signed Rx PDF/QR | Legal assessment of scope; live NMC/HPR verification API not integrated |
| **ABDM / ABHA** | Optional health data exchange | AAROGEN 14-digit Health ID is strictly internal; **no fake ABHA IDs or government API integration** | Official ABDM sandbox certification, HPR/HIP/HIU licensing if pursued |
| **Medical Device SW / RBI Payment** | SaMD boundaries & payment aggregation | SW displays only lab-supplied values with zero auto-diagnosis/dosage; payment gateway in `SYNTHETIC`/`TEST_ONLY` | Regulatory determination & licensed PA/PG onboarding before live funds |

## 5. Draft Privacy Notice & Retention Policy Placeholders (Unapproved)
- Notice elements prepared (`AAROGEN_CLINICAL_SOP_REQUIREMENTS.md` CA-01, CA-15, CA-16); all retention durations and legal bases remain unpopulated pending legal counsel and healthcare operations approval. No automated destructive purge job is enabled.
