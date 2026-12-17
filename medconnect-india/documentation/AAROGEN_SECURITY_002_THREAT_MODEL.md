# AAROGEN — SECURITY-002 Threat Model

## 1. Trust Boundaries
1. **Untrusted Clients (Web / Android / Desktop / Gateway) -> FastAPI Edge:** Enforced via TLS/SPKI pinning (Android), `TrustedHostMiddleware`, CORS allowlist, CSRF tokens, JWT + HttpOnly cookies, and Pydantic strict validation.
2. **FastAPI Application -> PostgreSQL 18.4:** Enforced via non-superuser `medconnect_app_user` (`NOBYPASSRLS`), `FORCE ROW LEVEL SECURITY`, per-request tenant/patient/branch context variables, and separate `medconnect_migrator` / `aarogen_auth_reader` roles.
3. **Lab Gateway -> FastAPI:** Enforced via DPAPI-sealed Ed25519/queue keys and replay/duplicate protection.
4. **External Providers (SMS, Object Storage, Payment Gateways):** Isolated behind synthetic adapters; live providers remain disabled (`BLOCKED`).

## 2. Key Threats & Mitigations
- **Cross-Tenant / Cross-Patient PHI Access:** Mitigated by PostgreSQL `FORCE RLS`, server-derived `TenantContext`, and consent/ownership checks.
- **Privilege Escalation (Financial Ledger / Admin Portal):** Mitigated by `admin_role_grants` + MFA verification on `/admin/*`, and `OWNER`/`BRANCH_ADMIN` restriction on `FinanceLedger` in `apps/desktop/src-tauri/src/commands.rs` and `Permission.MANAGE_ORDER` in `backend/app/api/v1/finance.py`.
- **Tampered Reports / Fake Receipts:** Mitigated by Ed25519 signature + SHA-256 digest verification and server-authoritative receipt generation.
- **Credential / Key Theft:** Mitigated by Argon2id, opaque refresh token hashing, Windows DPAPI, Android Keystore, and zero plaintext private keys in `localStorage`.
