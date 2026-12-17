# AAROGEN — SECURITY-003 Incident Response

## Incident Playbook Summary
| Scenario | Detection Source | Immediate Containment | Recovery & Escalation |
|---|---|---|---|
| Credential / JWT / Key Exposure | Secret scan, Audit log anomaly | Revoke `user_sessions`, rotate `SECRET_KEY` / provider secret, disable account | Audit review, issue fresh credentials, notify affected tenants per policy |
| Admin Privilege Abuse | `admin_audit_events` + MFA logs | Revoke `admin_role_grants` + active sessions | Independent platform reviewer audit |
| Gateway Key Compromise | Gateway 401 / quarantine spike | Revoke gateway credentials & rotate Ed25519/queue keys | Re-issue DPAPI-sealed gateway config |
| Database Isolation / RLS Failure | Health probe / integration alert | Fail closed (503), halt writes | Inspect `FORCE RLS` & `medconnect_app_user` privileges |
| Financial Reconciliation Exception | Settlement discrepancy queue | Hold automated settlement | Dual-control review + `resolveDiscrepancy` audit |
