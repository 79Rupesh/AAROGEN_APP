# AAROGEN system architecture

The existing browser portals call a same-origin `/api/v1` endpoint. Nginx or the Next development server forwards requests to FastAPI. Sessions, role and membership checks, clinical transitions and consent are server-side. The restricted application role accesses one PostgreSQL database. Laboratory storage access uses a transaction-local tenant context.

The target is a NestJS modular monolith backed by Prisma/PostgreSQL. Route groups are identity/session, organization and membership, consent, orders/specimens/results, billing, reports, audit and delivery. Vite React, Flutter and Tauri will consume those contracts. Each write remains assigned to one service during migration. The gateway stays an edge process for instrument protocols, offline buffering and printing. Redis is reserved for durable work that needs retries. Private object storage will hold encrypted, versioned documents.

The current frontend crypto, authenticated report reads and signed historical versions remain dependencies of any port. See [route ownership](AAROGEN_API_MIGRATION_MAP.md), [the migration sequence](AAROGEN_TECHNOLOGY_MIGRATION_PLAN.md) and [database ownership](AAROGEN_DATABASE_MIGRATION_PLAN.md).
