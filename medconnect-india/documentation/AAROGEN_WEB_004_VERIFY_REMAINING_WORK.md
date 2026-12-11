# AAROGEN — WEB-004-VERIFY Remaining Work

1. **BLOCKED BY BACKEND — Reconcile `0011_sync_model_columns` Alembic Lineage:** `run_parity.py --branch-review` failed on `alembic upgrade head` (`KeyError: '0010_doctor_keys_and_reencrypted_capsules'`). Reconcile migration lineage before running `--branch-review` or production migrations.
2. **BLOCKED BY BACKEND — `BRANCH-002` Production Cutover:** Mount branch management, site verification, ownership transfers, and branch-scoped assignments/voids in `router.py` after separate approval.
3. **BLOCKED BY BACKEND — `GET /laboratories/{id}/orders` & `LAB-002` Slots/Home Collection:** Add dedicated lab order listing and appointment/home-collection scheduling endpoints.
4. **MEDIUM — Pathologist Keystore Backup UX:** Port passphrase-encrypted keystore backup/restore (`keystore.ts`) for Pathologist Ed25519 keys if multi-session signing is required.
