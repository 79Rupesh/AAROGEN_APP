# LAB-002 final closure

**Software verdict — VERIFIED WITH LIMITATIONS**

**Production clinical activation — BLOCKED**

The real Chromium booking-to-report workflow and the focused PostgreSQL security and custody checks passed on disposable PostgreSQL 18.4. Slot utilization is disabled pending reliable capacity history and a reviewed denominator. Post-release amendments await an approved clinical correction workflow.

The existing booking system, permanent patient identity, FastAPI clinical writer, branch governance and report envelope are the foundation for closure. The repository was already dirty with Codex and Antigravity work. This change keeps that history and adds corrective migration `0024_lab002_access_enforcement` after `0023_booking_publication`.

| Area | Implementation |
| --- | --- |
| QC | Versioned approval, branch provenance, analyzer revocation, database row policies and transition validation |
| Technician | Named processing handoff, sample custody, result entry, QC status and critical flags |
| Pathologist | On-site named verification, scoped case details, QC evidence, return for correction, PDF preview and release history |
| Report | Deterministic verified PDF, Ed25519, recipient X25519 and AES-GCM envelope, atomic release |
| Patient and doctor | Permanent identity joins across laboratories, browser verification and consent-bound sharing |
| Home collection | Assigned visit, identity verification, collection, traceable handoff and bench receipt |
| Analytics | One immutable branch publication per laboratory, small-cell suppression, receptionist no-show transition and a separate restricted publisher |

The closure code is confined to FastAPI's existing clinical models and the standalone LAB-002 app and its Vite mode. The binding, provenance, audit and publication tables use forced row-level security. The production router stays independent and the NestJS regression runs its existing read-only and authentication parity tests.

### Change inventory

| Component | Files |
| --- | --- |
| Migration | `backend/alembic/versions/0024_lab002_access_enforcement.py`, `backend/app/booking/quality_access.sql` |
| Booking and custody | `backend/app/booking/app.py`, `home.py`, `handoffs.py`, `bench.py` |
| QC and clinical release | `backend/app/booking/quality.py`, `release.py`, `backend/app/api/v1/qc.py`, `diagnostics.py` |
| Vite | `src/pages/lab/AssignedClinicalWork.tsx`, `AppointmentDesk.tsx`, `ClinicalAdministration.tsx`, `QualityPolicies.tsx`, `src/lib/crypto/signingVault.ts`, `src/components/phr/EncryptedReportViewerModal.tsx` |
| Verification | `backend-nest/test/run_parity.py`, `backend/tests/lab002_acceptance.py`, `lab002_browser.py`, `frontend/e2e/lab002-browser.mjs` |

### Feature classifications

| Feature | Classification |
| --- | --- |
| Booking, role-scoped QC, technician and pathologist workflow, encrypted report release, patient history and doctor ordering | Implemented and verified in the sandbox. |
| Home collection and booking count publication | Implemented and verified in the sandbox. Field behavior is simulated. |
| Slot utilization | Blocked by backend history and privacy requirements. No reliable historical capacity denominator exists. |
| Post-release clinical amendments | Blocked by clinical approval. The lab-booking endpoint preserves the released report. |
| Production clinical release | Blocked by clinical approval, independent review and separate production authorization. |

Files and operational boundaries are mapped in the following reports.

- [QC policy security](AAROGEN_QC_POLICY_SECURITY.md) · [Release enforcement](AAROGEN_QC_RELEASE_ENFORCEMENT.md)
- [Technician workflow](AAROGEN_LAB_002_TECHNICIAN_WORKFLOW.md) · [Pathologist handoff](AAROGEN_LAB_002_PATHOLOGIST_HANDOFF.md)
- [Signing key management](AAROGEN_PATHOLOGIST_SIGNING_KEY_MANAGEMENT.md) · [Report release](AAROGEN_LAB_002_REPORT_RELEASE.md)
- [Patient history](AAROGEN_LAB_002_PATIENT_HISTORY.md) · [Doctor ordering](AAROGEN_LAB_002_DOCTOR_ORDERING.md) · [Home collection](AAROGEN_LAB_002_HOME_COLLECTION.md)
- [Publication privacy](AAROGEN_BOOKING_PUBLICATION_PRIVACY.md) · [Security](AAROGEN_LAB_002_FINAL_SECURITY.md)
- [Browser evidence](AAROGEN_LAB_002_FINAL_E2E_REPORT.md) · [Regressions](AAROGEN_LAB_002_FINAL_TEST_REPORT.md) · [Remaining work](AAROGEN_LAB_002_FINAL_REMAINING_WORK.md)

Production clinical activation is blocked pending actual laboratory-approved SOPs, professional review and separate production approval. All verification uses synthetic fixtures.
