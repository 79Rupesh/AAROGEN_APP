# QA-FINAL-001 · Doctor workspace

**PARTIAL · TEST ONLY.** Doctor verification data, credentials, records and signatures were generated solely by the existing isolated fixtures. No professional status was issued outside the test database.

| Workflow | Executed checks | Limits |
|---|---|---|
| Onboarding and scope | admin2 browser verification and backend/tests/test_core_integrity_0034.py doctor verification state machine. lab exercises doctor session and consent. | Doctor enrollment, qualification upload, renewal and expired or suspended identity across every client need full UI replay. |
| Search and consent | test_android004_doctor_session_and_consent, test_critical_security_verification.py and vault grants include permission boundaries and recovery failures. | A QR or ID is a lookup aid. Verify all consent expiry, decline and stale-view variants with two concurrent devices. |
| Clinical work | CLINICAL004 end-to-end lifecycle and security suite covers synthetic clinical entries and signing. Existing FastAPI orders and session restrictions remain authoritative. No client grants independent release authority. | Complete appointment mutations, prescription cancellation, stale links, cancelled orders and renewal cases through all UI variants. |
| Reports | CLINICAL005 amendment and recall exercise report lifecycle. See the Android and cross-platform report for which actions actually ran in the patient and doctor clients. | Verify all notification preferences, offline recovery and historical visibility after revoked access on physical devices. |
| Navigation | QF02 adds the existing appointments destination to the doctor menu and keeps it out of the patient menu. Covered by the Vite regression suite. | An entry link does not establish a successful booking, regulatory approval or professional use. |

Relevant paths include backend/tests/test_clinical_004.py, backend/tests/clinical005_acceptance.py, backend/tests/lab002_acceptance.py, apps/android/integration_test/doctor004_test.dart and frontend-vite/src/pages/doctor. Protected Next redirects do not count as authenticated doctor screen acceptance.
