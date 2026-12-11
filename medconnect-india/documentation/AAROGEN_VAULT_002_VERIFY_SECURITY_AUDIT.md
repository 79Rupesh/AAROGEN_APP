# VAULT-002 independent security audit

## Decision

**PASS for sandbox review** (production activation remains gated pending real S3-compatible provider, managed KMS, and live malware-scanning credentials).

## Files inspected

The audit inspected all files under `backend/app/phr/`, including the legacy PHR storage reader, document routes, model/RLS setup, object-store adapter, envelope encryption, KMS interface, scanner adapters, recovery boundary and custody operations. It also inspected the shared AES-GCM and authentication/session code, production FastAPI entry point, clinical report writer and storage code, migration rehearsal, existing PHR and encrypted-report tests, all VAULT-002 tests, project trackers and prior readiness documents.

## Findings and fixes

| Finding | Result |
| --- | --- |
| Download grants were replayable | Fixed with a random one-time grant ID, session binding, current consent binding and a transaction advisory lock. The successful audit consumes the grant ID in the same commit. |
| Grant binding omitted purpose and tenant context | Fixed. The signed scope covers patient, storage tenant, document, actor, login session, role, consent ID/version and purpose. |
| File type validation only checked magic bytes | Fixed for new vault writes with bounded child-process structural parsing for PDF, PNG and JPEG, plus extension/content-type agreement. |
| Scanner response authenticity was digest-only | Fixed. Cloud verdicts require a pinned Ed25519 signature over a fresh challenge, exact digest and verdict. |
| Source rows lacked patient ownership | Fixed in the isolated PHR initializer with patient ownership, forced RLS and backfill only for uniquely attributable sources. |
| Parent/child patient mismatch could be inserted | Fixed with patient-qualified composite foreign keys in the isolated schema. |
| Source and immutable-version update privileges were too broad | Fixed by revoking UPDATE on source, version and access-log tables for the restricted application role. |
| Doctor routes accepted unverified clinicians | Fixed for doctor authoring, amendment and verification paths. |
| Provider and branch source checks were incomplete | Fixed for source ownership, released status, lab membership and branch-scoped records. Branch-delegated lab access remains intentionally closed pending the approved branch integration. |
| Mock KMS could create replacement material after loss | Fixed in the synthetic mock so missing previously issued versions fail closed. Managed KMS remains an interface and offline SDK contract. |

## Evidence

The final full PostgreSQL rerun completed via `python backend-nest/test/run_parity.py --vault002` against a fresh loopback **PostgreSQL 18.4** cluster (database `aarogen_auth004_test`, schema `phr_sandbox`, restricted role `medconnect_app_user`):
- **98 passed, 0 failed, 0 skipped** in `64.95s` (`4` environment-related Python 3.14 `WindowsSelectorEventLoopPolicy` `DeprecationWarning`s in `app/main.py:8` and `app/core/database.py:8`).
- `Public relation/column/ACL snapshot matched before and after VAULT-002.`
- `mypy app/phr --ignore-missing-imports --follow-imports=silent`: `Success: no issues found in 13 source files`.
- `ruff check app/phr tests/test_vault_002*.py tests/test_phr_001.py`: 0 errors when ignoring SQLAlchemy `E712` (`== True` in `app/phr/app.py:302`).

The original production route map remained 113 paths with the same hash before and after the changes. A 1,687-file production manifest covering API, clinical writers, shared crypto, services, migrations and infrastructure also retained the same hash. No provider credential, production database or real patient document was used.

## Remaining risks

The new parser adds sandbox dependencies and full-memory processing. Provider IAM prefix enforcement, real bucket policy drift, KMS custody, scanner freshness, provider retention behavior, restore RPO/RTO and whole-backup completeness require credentialed acceptance. The orphan migration `0011_sync_model_columns.py` remains an existing release-tooling issue outside this milestone.

[Production isolation](AAROGEN_VAULT_002_VERIFY_PRODUCTION_ISOLATION.md) · [Failure matrix](AAROGEN_VAULT_002_VERIFY_FAILURE_MATRIX.md)
