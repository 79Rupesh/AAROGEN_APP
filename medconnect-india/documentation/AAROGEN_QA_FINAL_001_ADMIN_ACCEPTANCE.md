# QA-FINAL-001 · Platform administration

**PARTIAL · disposable browser and database.** The first local service missed the readiness deadline. admin2 completed with Chromium, database verification and fixture restoration. The profile uses generated accounts and test challenges, never a production administrator.

- backend/tests/run_admin001_chromium.py checks anonymous redirect, patient entry to billing, denial at administration, administrator MFA and explicit capability restrictions.
- Laboratories, doctor decisions, branch applications, user actions, grant changes, support tickets and privacy requests have named browser assertions. Overview, finance, security and service health have specific content assertions. Stale decisions and limited actors are checked separately.
- backend/tests/test_admin_001.py and test_core_integrity_0034.py cover authenticated administrative transitions, access boundaries, ledger checks and audit state. Viewing an aggregate is not clinical authorization.
- QF01 changes default navigation for a platform-only identity. It leaves active membership, doctor, staff and dual patient precedence unchanged. Direct route guards and server dependencies remain in effect.

Next route boundaries, provider credentials, full permission and configuration permutations, hardware-backed identity, clinical approvals, organizational governance and independent operational review remain open. The admin login and the health screen cannot authorize production activation.
