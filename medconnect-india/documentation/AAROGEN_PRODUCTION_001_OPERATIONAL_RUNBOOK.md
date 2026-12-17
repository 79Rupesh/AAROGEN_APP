# AAROGEN — PRODUCTION-001 Operational Runbook

| Incident | Immediate Action | Verification | Escalation |
|---|---|---|---|
| **Service Outage / 5xx Spike** | Check `/api/v1/health`, `/api/v1/ready`, `/api/v1/metrics`; inspect `SafeLoggingMiddleware` route logs | `aarogen_database_up == 1` | Ops Lead |
| **Failed Migration** | Halt deploy (`staging_preflight.py`); do **not** run old binary against partial/newer schema | Restore pre-deploy snapshot | DBA + Backend Lead |
| **Database / Redis Outage** | Fail closed (503); verify PostgreSQL `pg_isready` & Redis fallback | Confirm RLS intact | Infra Owner |
| **Credential / Key Compromise** | Revoke `user_sessions`, rotate `SECRET_KEY` / gateway DPAPI keys | Audit log review | Security Lead |
| **Financial Discrepancy / Clinical Withdrawal** | Hold settlement / mark report withdrawn via authorized clinical/finance workflow | Dual-control audit event | Finance / Pathologist Lead |
