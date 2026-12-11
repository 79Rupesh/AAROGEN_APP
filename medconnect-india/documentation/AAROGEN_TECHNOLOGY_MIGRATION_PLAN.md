# Staged technology migration

| Phase | Delivery boundary | Evidence required to change ownership |
| --- | --- | --- |
| 0 | Inventory code, migrations, uncommitted dependencies and existing contract. | Reproducible test baseline and explicit gaps. |
| 1 | Keep PostgreSQL, the existing clinical writer and a versioned API contract. | Per-route ownership, DB mapping and restoration plan. |
| 2 | Port shared styles, logo, API client, router and role boundaries to Vite. | Browser routes, cookies/CSRF, navigation and vault compatibility. |
| 3 | Run NestJS separately. Start with health, then read-only session and tenant authorization parity. | Contract and denial tests on representative PostgreSQL. |
| 4 | Map identity in place under Alembic. Baseline the completed schema for Prisma. | Preserve every UUID, alias, MRN and historical relation. Rehearse backups and DDL. |
| 5–6 | Move patient and doctor workflows one read or transaction at a time. | Identity ownership, consent, expiry, revocation, audit, and encrypted document access. |
| 7–8 | Move lab admin, reception, technician and pathologist operations. | Role, tenant, specimen state and signing denials for each route. |
| 9–10 | Port finance, catalog, reference intervals, analyzer and QC. | Retry-safe accounting, captured historical ranges and instrument acceptance. |
| 11 | Move release notifications, vault and signing integration behind verified backend contracts. | Private storage, delivery receipts, rotation/revocation and restore evidence. |
| 12–13 | Build Flutter Android and Tauri Windows against shared APIs. | Secure session and vault custody, mobile consent/booking and actual Windows printing. |
| 14–15 | Rehearse end-to-end scenarios, monitoring, restore and deployment. | Acceptance evidence, production credentials, operational owner and approved cutover. |

A single method/path has one production owner. Read-only comparison can run against an isolated database. Before moving a writer, compare status, body, audit rows, RLS behavior and idempotency on fixtures. Drain the old writer, apply compatible DDL, switch that route and observe it. Roll traffic back only to a version compatible with all IDs and records already issued.

The earlier Capacitor assessment is historical. The current target is Flutter on Android and Tauri using the shared React UI on Windows.
