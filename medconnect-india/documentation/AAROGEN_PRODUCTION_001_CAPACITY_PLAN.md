# AAROGEN — PRODUCTION-001 Capacity Plan

## Measured Baseline (`run_production001_workload_and_e2e.py`, 30 sequential requests/endpoint, isolated localhost FastAPI + PG 18.4)
- `/api/v1/health`: `p50=2.59 ms`, `p95=3.56 ms`, `errs=0`
- `/api/v1/metrics`: `p50=2.59 ms`, `p95=3.52 ms`, `errs=0`
- `/api/v1/patients/me/bills`: `p50=7.53 ms`, `p95=8.95 ms`, `errs=0`
- `/api/v1/finance/laboratories/{id}/summary`: `p50=10.16 ms`, `p95=14.89 ms`, `errs=0`
- Backup/Restore (`pg_dump` + `psql`): `0.41 s` backup, `1.52 s` restore on synthetic schema + sample rows.

## Proposed Deployment Profiles (Unverified Sizing Assumptions)
| Profile | vCPU / RAM | Storage | Concurrent Users (Assumed) | Purpose |
|---|---|---|---|---|
| **A. Developer Staging** | 2 vCPU / 4–8 GB RAM | 40 GB SSD | 1–5 | Local/CI functional & security verification |
| **B. Synthetic Pilot Staging** | 4 vCPU / 8–16 GB RAM | 100 GB SSD + 50 GB backups | 20–50 | Multi-role synthetic lab + mobile + desktop pilot |
| **C. Future Production** | 4–8 vCPU / 16–32 GB RAM (App) + Managed PG/Redis | 250+ GB DB + S3 object growth | 100–500+ (requires load test) | Live clinical & diagnostic operations (after approval) |
