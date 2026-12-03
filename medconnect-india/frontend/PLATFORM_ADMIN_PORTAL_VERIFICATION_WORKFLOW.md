# AAROGEN — Platform Admin Verification Workflow (`PLATFORM_ADMIN_PORTAL_VERIFICATION_WORKFLOW.md`)

1. **Doctor Verification:** Doctor submits NMC/HPR credentials via Doctor Portal &rarr; enters Verification Queue &rarr; authorized Verification Admin reviews &rarr; approves, rejects with reason, or requests resubmission &rarr; authoritative `is_doctor_verified` updated + audit logged.
2. **Laboratory Verification:** Laboratory submits registration & NABL/ISO documents &rarr; authorized Verification Admin reviews &rarr; approves, rejects, or requests resubmission &rarr; status updated + audit logged.
3. **Organization Onboarding:** Currently supports live diagnostic laboratory creation (`POST /api/v1/laboratories`); approval/suspension state transitions await Phase 6 admin endpoints.
