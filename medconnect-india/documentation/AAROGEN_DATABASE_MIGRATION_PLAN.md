# PostgreSQL migration and ownership

Alembic owns DDL for the current writer. Revision `0019_numeric_health_ids` depends on `0018_audit_inbox_indexes`. The affected tables are `global_patients` and `audit_events`. Account links, lab records, orders, reports, invoices, consents and key capsules keep their existing UUID relationships. Historical signed bytes must remain intact.

## Rehearsal

1. Provision an isolated PostgreSQL database with the existing migrator/runtime grants, RLS and extensions. Set the explicit migration URL to that database. Restore a protected representative copy for a deployment rehearsal.
2. At revision 0018 inventory aggregate counts of issued/unissued cards and foreign-key links. Investigate unexpected old formats. Keep names, card numbers and row payloads out of logs.
3. On an **empty dedicated database ending in `_test`**, run `python -m alembic upgrade 0018_audit_inbox_indexes`, point `AAROGEN_MIGRATION_TEST_URL` at it and run `python tools/verify_health_id_migration.py` from `backend/`. The rehearsal rolls back its fixture transaction.
4. Drain application writers before the actual upgrade. Revision 0019 takes an exclusive table lock. It processes batches of 500 in one transaction. Measure elapsed time, lock waits, WAL and disk headroom on the representative copy before selecting the outage window.
5. For every previously issued legacy card the migration writes the alias and unique number on its existing row and inserts one `HEALTH_ID_MIGRATED` audit event. Unissued rows remain unissued. Check aggregate counts against preflight, validate UUID/MRN/order relationships, and test card, recovery, QR and consent using authorized fixtures.
6. Start only an updated, format-aware writer. Keep historical releases and restore keys available. A failed upgrade rolls back transactionally. Empty pre-issuance databases support downgrade. Once numbers exist, downgrade refuses to discard them; fix forward while preserving the mapping. Reverting to a pre-migration backup after issuing new numbers would lose those numbers.

Prisma baseline work requires a comparison against PostgreSQL catalogs for native column types, unique/partial/expression indexes, defaults, foreign keys, grants, immutable triggers and forced RLS. Catalog comparisons and restoration evidence are prerequisites to transferring DDL ownership. The target service currently has no Prisma migration history.
