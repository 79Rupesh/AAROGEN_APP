# LAB-002 takeover · 9 December 2026

The working tree at f5bc32a contains uncommitted clinical, portal, schema and documentation changes. The audit uses these files as the baseline. Git history also contains 4076164 and 8bc5343. No repository AGENTS.md was found. The environment contains installed Node dependencies, Python and PostgreSQL 18.4.

| Area | Finding at takeover |
|---|---|
| Clinical writer | FastAPI owns GlobalPatient, LabPatientRecord, TestOrder, samples, results, invoicing, signed report versions and release. Nest/Prisma handles readiness and authentication parity. The analyzer gateway and Docker deployment are separate. |
| Patient booking | billing.py creates an immediate LIMS order from the lab-wide catalog. It has no appointment record, branch schedule, branch prices or capacity. Both web clients have order-entry UI. The Vite page calls this a confirmed booking. |
| Clinical reuse | place_order expands package components, creates samples and commits internally. Appointment intake needs to share the transaction and preserve the confirmed price. |
| Identity | The existing patient UUID, permanent numeric ID and legacy alias are distinct from the lab MRN. The booking API must use the authenticated account's established patient link. |
| Authorization | The legacy staff worklist is lab-wide. BRANCH-001 D1–D8 requires explicit branch assignments for identifiable work. A verified owner gets governance authority. The current mandate vocabulary does not authorize a delegated price change. |
| Directory | An active laboratory and its license string do not establish eligibility. Sandbox branches have independent site status and verification. Public listing requires a separate lab verification decision. |
| Reports | The repos contain patient consent/recipient checks, a private PHR/VAULT app and signing code. The branch sandbox signs case evidence separately. No verified browser-to-branch-aware PDF signing and release path was found. |
| Database | `python -m alembic heads` from backend returned only 0020_branch_sandbox_schema. AUTH-004 and VAULT explicitly rehearse 0019, while --branch-review exercises head. A passing historical suite alone cannot validate a new migration. |
| Alerts | Sensitive-text filtering and canonical UUID audit handling are present in logging.py and audit.py. Negative alert tests and an independent clinical diagnostic exist. |
| Baseline verification | Disposable --branch-review passed 6 tests at 0020. Catalog inspection reported 16 forced public RLS tables and 17 policies. Next.js TypeScript/lint and Prisma validation exited 0. The consolidated test report records the other fresh runs separately. |

The existing implementation tracker, phase status, remaining work, changelog, test report, API matrices, security decisions, migration lineage, portal entry points, runner, gateway and infrastructure inventory informed this audit. Production branch activation, signed-PDF acceptance, custody providers and the clinical writer migration are distinct outstanding milestones.
