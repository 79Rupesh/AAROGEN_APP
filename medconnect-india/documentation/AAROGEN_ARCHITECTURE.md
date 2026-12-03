# AAROGEN Architecture — Observed Baseline

```text
Next.js 15 frontend (App Router, React, Tailwind, PWA)
  ├─ public / patient / doctor / laboratory pages
  ├─ supplier / printing-partner / platform-admin UI pages
  └─ API client -> FastAPI /api/v1

FastAPI backend
  ├─ auth, patients, consent, doctors
  ├─ laboratories, diagnostics, inventory, QC, resources
  ├─ crypto, OTP, reports, notifications, local storage
  └─ SQLAlchemy models and Alembic migrations

PostgreSQL 16 with tenant/RLS-oriented migrations
Lab gateway: ASTM/HL7 parsing, SQLite buffer, ZPL spooler
Deployment intent: Nginx -> Next.js + FastAPI -> PostgreSQL
```

Observed boundaries: supplier, printing-partner and dedicated platform-admin backend contexts are absent; report storage is local disk rather than durable shared storage; frontend advertises routes the backend does not mount; customer-facing branding remains mixed AAROGEN/MedConnect. Runtime RLS enforcement requires a real PostgreSQL deployment to prove.

