# AAROGEN — SECURITY-004 Threat Model (STRIDE & Privacy)

Updated for `0034_core_integrity_0034`, Android `0.10.5+17`, Windows `0.4.6`, and `STAGING-001` infrastructure.

| Threat Category | Primary Assets | Existing Controls | Remaining Risks / External Gates |
|---|---|---|---|
| **Spoofing (S)** | User accounts, Doctor/Pathologist identities, Provider callbacks | Argon2id passwords, TOTP MFA for privileged actions, server-side session table + refresh token rotation/reuse detection, JWT `iss`/`aud` rejection, HMAC callback signatures | Live SMS/SMTP OTP delivery and live Twilio/payment webhook signatures untested against external providers |
| **Tampering (T)** | Clinical reports, ledger journals, uploaded PHR files | Ed25519 report signatures, SHA-256 digests, immutable finalized ledger triggers (`0033`/`0034`), fail-closed malware quarantine | Local `clamav`/`cloud_verdict` scanner disabled in `TEST_ONLY`; physical pathologist workstation hardware untested |
| **Repudiation (R)** | Admin grants, consent changes, refunds, report releases | Append-only audit logs (`admin_audit_logs`, `audit_logs`, `medical_record_access_logs`), dual-control refund approval | External SIEM/central log shipping not yet provisioned |
| **Information Disclosure (I)** | PHI, Health IDs, encrypted capsules, private keys | PostgreSQL `FORCE RLS` (tenant/branch/patient), X25519 + AES-GCM client-side decryption, `Cache-Control: no-store`, `allowBackup=false`, DPAPI desktop storage, sanitized 422 errors | Independent penetration test and formal DPDP/clinical legal review not yet executed |
| **Denial of Service (D)** | Auth/OTP/QR endpoints, DB pool, background workers | Nginx rate limiting (`429`), Redis/PostgreSQL fallback rate limiter, Compose CPU/RAM limits, outbox lease/retry | Local `redis-server` & Docker Engine unavailable; multi-worker load testing deferred to staging cluster |
| **Elevation of Privilege (E)** | Platform admin, branch admin, lab staff, DB roles | Separate DB roles (`migrator`, `app_user`, `nest_reader`, `backup`), server-authoritative RBAC + branch scope, narrow Tauri IPC capabilities | Live cloud IAM/VPC policies require remote staging provisioning |
