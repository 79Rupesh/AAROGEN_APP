# LAB-002 delivery · 10 December 2026

**Milestone verdict — BLOCKED for full clinical acceptance.** The booking, intake, billing and branch sample-collection path passed in the isolated environment. The real browser scenario ends before case assignment, verification and signed report release.

| Requested report section | Delivery and evidence |
|---|---|
| A–B. Takeover and existing features | Preserved the uncommitted patient identity, AUTH, branch governance, LIMS, billing, consent and vault changes. [Takeover audit](AAROGEN_CODEX_TAKEOVER_AUDIT.md) |
| C. Implemented scope | Branch directory, dated offerings, package eligibility, capacity, home booking, reference, retries, cancellation, rescheduling, intake, invoice, payments and in-app booking events. [Architecture](AAROGEN_LAB_002_ARCHITECTURE.md) |
| D. Created files | backend/app/booking/{__init__,app,contracts,scheduling}.py, backend/alembic/versions/0021_lab_booking_sandbox.py, backend/tests/lab002_acceptance.py and lab002_browser.py, frontend/e2e/lab002-browser.mjs, Vite appointments.ts, PatientAppointments.tsx and AppointmentDesk.tsx, takeover/checkpoint files, LAB-002 guides and standalone OpenAPI export. |
| E. Modified files | backend/app/api/v1/diagnostics.py, backend-nest/test/run_parity.py, frontend-vite/src/pages/patient/PatientPortal.tsx, pages/doctor/DoctorOrdersPage.tsx, pages/lab/LabPortal.tsx and the five project trackers. |
| F–G. Database and API | One additive migration from 0020. [Database design](AAROGEN_LAB_002_DATABASE_DESIGN.md) · [API matrix](AAROGEN_LAB_002_API_MATRIX.md) |
| H. Patient Portal | IMPLEMENTED AND VERIFIED for search, selection, confirmation and booking history in the browser. Cancellation, retry and rescheduling covered through the API. |
| I. Doctor Portal | IMPLEMENTED BUT NOT FULLY VERIFIED. A verified doctor with current clinical consent can place a clinical order at an eligible branch and read status under that consent. Dedicated browser acceptance remains open. |
| J. Laboratory Portal | SANDBOX ONLY. A verified owner manages settings and prices. An assigned receptionist can find, check in, invoice, receive payment and record branch collection. |
| K. Home service | PARTIALLY IMPLEMENTED. Booking, fee, service-area checks, staff assignment, address restrictions, cancellation and rescheduling were exercised. Field collection completion is pending. |
| L. Medical record | BACKEND BLOCKED for new booking through signed release. Identity, lab MRN, order and branch origin links persist. [Clinical stopping point](AAROGEN_LAB_002_PATIENT_RECORD_INTEGRATION.md) |
| M–O. Authorization, RLS and concurrency | Restricted-role tests covered wrong patient, unauthorized branch, expired and revoked sessions, revoked membership, address disclosure and context cleanup. Two patients competed for a capacity-one slot. Duplicate check-in returned one order. Audit event failure rolled back the reservation. |
| P–Q. Commands and results | [Test report](AAROGEN_LAB_002_TEST_REPORT.md) |
| R. Production isolation | Factory requires testing mode, restricted role and the dedicated loopback DB. Production OpenAPI was inspected for accidental LAB-002 mounts. The Vite mode is opt-in. |
| S–U. Risks, remaining work and next milestone | Next is the named clinical handoff, including on-site pathologist authorization, encrypted signing custody and patient-side release verification. Separate production/provider decisions and the wider roadmap are listed in [remaining work](AAROGEN_LAB_002_REMAINING_WORK.md). |

