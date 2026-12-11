# VAULT-002 security test report

**8 December 2026. The final isolated run passed 70 tests, with 0 failures, 0 skips and 6 warnings.** Ruff and Mypy passed. The PostgreSQL server stopped and the runner exited 0. The warning summary covers four Windows event-loop deprecations and two pytest collection warnings about the imported SQLAlchemy model `TestOrder`.

| Suite | Passed | What the run exercised |
| --- | ---: | --- |
| `test_vault_002.py` | 46 | S3/KMS SDK request shapes with offline stubs, private bucket preflight, multipart abort/retry, version purge, scanner protocol, validation, corrupt inputs, rotated and missing keys, distinct recovery signatures, expiry and replay |
| `test_vault_002_api.py` | 18 | Real FastAPI, sessions, consent, RLS, idempotent concurrent upload, concurrent reads, signed access grants, interrupted publication, database rollback, audit failure, quarantine, legacy files, signed source digest, retention, delete retry, catalog and object restore |
| `test_phr_001.py` | 1 | Existing end-to-end PHR workflow, including the six forced-RLS tables, ownership, patient upload, lab link, clinical version history, consent withdrawal, timeline and pooled connection cleanup |
| `test_crypto.py` | 4 | Existing cryptographic primitives |
| `test_doctor_key_rewrapping.py` | 1 | Existing patient/doctor encrypted clinical report, recipient keys, consent and tamper checks |

## Results that affect release

- Revoking consent or a login session from a second transaction while a download was reading its object prevented the response from returning document bytes. Failure to commit the download audit also withheld the response. A bare Health ID, a wrong actor, an expired document grant and out-of-scope consent failed.
- Three simultaneous matching upload requests produced one document and one object. An injected rollback before staging produced no object. A failure after writing to storage left a durable pending intent. Retrying with the same request completed publication. A failed purge kept the document inaccessible and a subsequent delete completed cleanup.
- A tenant mismatch, different document binding, bad nonce, invalid GCM tag, corrupted ciphertext, digest mismatch, missing object, KMS timeout, storage timeout or revoked/missing key prevented release. Legacy decryption succeeded using the old wrapped tenant DEK and did not rewrite the stored file.
- A pending verdict or unavailable scanner kept documents in quarantine. A retry could mark a document clean or rejected. The PHR verification endpoint denied promotion while scanning was outstanding. The laboratory tests required source, signed digest, membership and applicable patient consent.
- An encrypted database snapshot was restored through `pg_restore` to a second temporary database. A separate object store received the verified backed-up ciphertext. Reopening it using restored metadata produced the original synthetic bytes. Key rotation and recovery tests separately exercised old and rotated capsules.
- The existing PHR-001 test was adapted to use a disposable DSN, an explicit mock vault, real login sessions, idempotency IDs and the document-grant endpoint. Its original workflow assertions ran, with an added wrong-patient lab-link check. The clinical crypto and doctor-key regression files used their existing entry points.

## Commands and output

From the repository root in PowerShell, run the following with the local PostgreSQL server utilities installed. The runner creates and tears down a temporary loopback server, generates role passwords and signing secrets and applies the pinned 19-revision clinical ancestry to that disposable database. A first restricted-shell invocation stopped at Windows `initdb` before tests started. The successful run below used permission to start the disposable server. It used no existing database endpoint.

```powershell
$env:PG_BINDIR='D:\Program Files\PostgreSQL\18\bin'
python backend-nest/test/run_parity.py --vault002
```

<details><summary>Complete final runner output</summary>

```text
waiting for server to start.... done
server started
Verified ancestry: 19 revisions. Outside lineage: ['0011_sync_model_columns']
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade  -> 0001_initial, Initial database infrastructure & UUID extension
INFO  [alembic.runtime.migration] Running upgrade 0001_initial -> 0002_auth_rls, Authentication, RBAC and Multi-Tenant Row-Level Security
INFO  [alembic.runtime.migration] Running upgrade 0002_auth_rls -> 0003_clinical_core_rls, Clinical Core, Patients, Diagnostics, Inventory & RLS Policies
INFO  [alembic.runtime.migration] Running upgrade 0003_clinical_core_rls -> 0004_qc_and_westgard_rls, Quality Control & Westgard Multirule RLS Policies
INFO  [alembic.runtime.migration] Running upgrade 0004_qc_and_westgard_rls -> 0005_phase5_patient_identity, Phase 5: Permanent Patient Health ID, Mobile OTP Verification, and Digital Card Schema
INFO  [alembic.runtime.migration] Running upgrade 0005_phase5_patient_identity -> 0006_recycled_sim_rate_limit, Phase 5 Security Hardening: Recycled SIM Support, Shared Phones, and Distributed Rate Limiting
INFO  [alembic.runtime.migration] Running upgrade 0006_recycled_sim_rate_limit -> 0007_critical_sec_remediation, Critical Security Remediation: Verified Patient Ownership, DEK Wrapping, Trusted Signer Keys, Immutable Audit Log
INFO  [alembic.runtime.migration] Running upgrade 0007_critical_sec_remediation -> 0008_pathologist_signing_keys, Pathologist Signing Key Registry for Trusted Provenance, Rotation & Revocation
INFO  [alembic.runtime.migration] Running upgrade 0008_pathologist_signing_keys -> 0009_doctor_consent_lifecycle, Doctor Portal Role Fields and Consent Lifecycle Extensions
INFO  [alembic.runtime.migration] Running upgrade 0009_doctor_consent_lifecycle -> 0010_doctor_key_rewrapping, Doctor X25519 Encryption Keys, PoP Challenges, and Re-Encrypted Capsules
INFO  [alembic.runtime.migration] Running upgrade 0010_doctor_key_rewrapping -> 0011_portal_account, Persist workspace preference and encrypted optional profile details.
INFO  [alembic.runtime.migration] Running upgrade 0011_portal_account -> 0012_clinical_entries, Patient-authorized clinician-authored records.
INFO  [alembic.runtime.migration] Running upgrade 0012_clinical_entries -> 0013_lab_finance, Order price snapshots and tenant-isolated financial records.
INFO  [alembic.runtime.migration] Running upgrade 0013_lab_finance -> 0014_sample_recollection, Keep rejected specimen provenance on replacement samples.
INFO  [alembic.runtime.migration] Running upgrade 0014_sample_recollection -> 0015_expenses, Tenant expense ledger.
INFO  [alembic.runtime.migration] Running upgrade 0015_expenses -> 0016_catalog_profiles, Preserve catalogue profile membership and result annotations.
INFO  [alembic.runtime.migration] Running upgrade 0016_catalog_profiles -> 0017_invoice_cancellation, Auditable cancellation without deleting financial history.
INFO  [alembic.runtime.migration] Running upgrade 0017_invoice_cancellation -> 0018_audit_inbox_indexes, Index patient and doctor notification feeds by their owner and event time.
INFO  [alembic.runtime.migration] Running upgrade 0018_audit_inbox_indexes -> 0019_numeric_health_ids, Issue numeric cards on the existing patient UUID and retain printed card aliases.
......................................................................   [100%]
============================== warnings summary ===============================
app\main.py:8
  C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\backend\app\main.py:8: DeprecationWarning: 'asyncio.WindowsSelectorEventLoopPolicy' is deprecated and slated for removal in Python 3.16
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

app\main.py:8
  C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\backend\app\main.py:8: DeprecationWarning: 'asyncio.set_event_loop_policy' is deprecated and slated for removal in Python 3.16
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

app\core\database.py:8
  C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\backend\app\core\database.py:8: DeprecationWarning: 'asyncio.WindowsSelectorEventLoopPolicy' is deprecated and slated for removal in Python 3.16
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

app\core\database.py:8
  C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\backend\app\core\database.py:8: DeprecationWarning: 'asyncio.set_event_loop_policy' is deprecated and slated for removal in Python 3.16
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

app\models\diagnostic.py:102
  C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\backend\app\models\diagnostic.py:102: PytestCollectionWarning: cannot collect test class 'TestOrder' because it has a __init__ constructor (from: tests/test_phr_001.py)
    class TestOrder(Base, TimestampMixin):

app\models\diagnostic.py:102
  C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\backend\app\models\diagnostic.py:102: PytestCollectionWarning: cannot collect test class 'TestOrder' because it has a __init__ constructor (from: tests/test_doctor_key_rewrapping.py)
    class TestOrder(Base, TimestampMixin):

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
70 passed, 6 warnings in 24.13s
Public relation/column/ACL snapshot matched before and after VAULT-002.
waiting for server to shut down........ done
server stopped
```

</details>

Additional commands from `backend/` and their results follow. The 46 provider/crypto tests in the first command are included in the total of 70.

```console
python -m pytest tests/test_vault_002.py -q -p no:cacheprovider --tb=short
46 passed, 4 warnings in 4.15s

python -m ruff check --ignore E712 app/phr tests/test_phr_001.py tests/test_vault_002.py tests/test_vault_002_api.py tests/vault_fixtures.py
All checks passed!

python -m mypy app/phr --ignore-missing-imports --follow-imports=silent
Success: no issues found in 11 source files

python -c "from app.main import app; paths=app.openapi()['paths']; print('Production PHR/vault paths:', [p for p in paths if p.startswith('/phr/') or '/download-authorization' in p or '/rescan' in p])"
Production PHR/vault paths: []
```

From the repository root, `git diff --exit-code -- backend/app/main.py backend/app/api/v1/diagnostics.py backend/app/core/crypto.py backend/app/services/storage.py backend/alembic` exited 0 with empty output. The disposable public relation, column and ACL snapshot matched before and after the suite.

Tool versions were pytest 9.0.3, SQLAlchemy 2.0.51, botocore 1.43.0, cryptography 49.0.0, Ruff 0.15.1 and Mypy 1.20.2. The SQL migration runner reported the existing orphan `0011_sync_model_columns` outside the selected ancestry. Windows browser clients, real cloud endpoints and live malware engines were outside this run. Provider paths used synthetic in-memory ciphertext stores, a cryptographic mock KMS, SDK stubs and synthetic scanner responses. [Production readiness](AAROGEN_VAULT_002_PRODUCTION_READINESS.md)
