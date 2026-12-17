# AAROGEN SECURITY-001 — Threat Model

## Actors & Threat Agents
- **Authenticated Roles:** Patient, Doctor, Laboratory Owner, Branch Admin, Receptionist, Technician, Phlebotomist, Pathologist, Platform Reviewer.
- **Adversarial & External Actors:** Unauthenticated external attackers, compromised client devices (rooted/debuggable Android, stolen browser session), malicious authenticated insiders (cross-tenant/cross-branch/self-approval), compromised analyzers/gateways, external SMS/SMTP/storage providers.

## Critical Assets & Trust Boundaries
1. **Assets:** 14-digit Health IDs, patient PII/PHI, signed pathology PDFs & X25519/Ed25519 keys, Argon2id credentials & opaque refresh token hashes, `AuditEvent` / `quality_decision` logs.
2. **Trust Boundaries:**
   - Internet -> Nginx TLS 1.2/1.3 Proxy -> FastAPI / Next.js / Vite.
   - FastAPI -> PostgreSQL 18.4 (`medconnect_app_user` non-superuser with `FORCE ROW LEVEL SECURITY`).
   - Android (`com.aarogen.health`) -> Loopback/HTTPS APIs + `AndroidKeyStore` (`flutter_secure_storage`) + `FLAG_SECURE`.

## Priority Mitigations
- Confidentiality: Client-side X25519 + AES-256-GCM medical report envelopes, zero plaintext private keys in storage/logs, `no-store` responses, `FLAG_SECURE`.
- Integrity: Ed25519 report signatures, SHA-256 PDF digest verification, D1–D8 branch governance, `CRITICAL_ALERT_ACK` UUID preservation.
- Availability & Abuse: Nginx `auth_rate_limit`, PostgreSQL `ip_rate_limits`, `TrustedHostMiddleware`, `no-new-privileges`/`cap_drop`.
