# Technology selection decisions

## Retained decisions

| Decision | Why it fits MedConnect India | Modules using it |
|---|---|---|
| Next.js + React + TypeScript | Typed, maintainable portal with server/client rendering where appropriate. Existing portal already uses it. | Public site, authentication, patient, doctor and laboratory portals |
| Tailwind + reusable internal UI components | Keeps the professional healthcare design system consistent without adding a second component system. | Shared shell, forms, tables, status and feedback states |
| FastAPI + Pydantic | Async-friendly, OpenAPI-native API with validation. | All HTTP endpoints |
| SQLAlchemy + Alembic | Durable models and reviewable database evolution. | Users, labs, clinical core, consent, inventory, QC |
| PostgreSQL 16 + RLS | Strong tenant boundary enforced below application code. | Tenant-owned laboratory and clinical records |
| ReportLab | Existing tested PDF generator; no replacement justified. | Digitally signed diagnostic reports |
| `cryptography` primitives | Vetted implementation of the existing crypto design. No custom protocol is introduced. | Vault, report encryption, signatures, key capsules |
| Local gateway adapters | Keeps analyzer connectivity close to laboratory hardware and allows offline buffering. | ASTM, HL7, thermal barcode workflows |
| Docker Compose + Nginx | Matches current modular-monolith deployment and isolated database network. | Local/prod-like deployment |

## Deliberately not added

- **shadcn/ui / Radix UI:** no current accessibility or component gap requires a second UI system; introducing one would duplicate the existing internal primitives.
- **React Hook Form / Zod / TanStack Query / Recharts:** useful candidates, but not installed because the current forms and data loading are small and working. Add only while refactoring a specific complex workflow, with component and API tests.
- **Redis / Celery:** no broker or durable job workload has been implemented. Use a transactional outbox and a monitored worker only when delivery retries, report queues, or provider throughput require it.
- **WebSockets:** polling/refresh is sufficient for current portal views. Consider authenticated WebSockets or Server-Sent Events for live sample tracking only after tenancy and connection authorization are designed.
- **S3 SDK:** `app/services/storage.py` currently provides controlled local storage. Object storage is a future deployment adapter; do not imply that S3 is configured.

## Upgrade policy

1. Pin reproducible installs with `package-lock.json` and a Python lock/constraints file before deployment.
2. Upgrade one compatibility family at a time (for example Next + eslint-config-next), run build and tests, then record the result.
3. Major upgrades require an ADR/change record, migration plan, rollback plan, and security regression suite.
4. Clinical workflow and crypto changes require focused security review; passing UI tests alone is insufficient.

