# AUTH-004 disposable regression report

The previous BRANCH-002 review recorded four failures involving `clinical_entries` on a shared test instance. The repository's declared 0019 lineage contains `0012_clinical_entries`. A separate file named `0011_sync_model_columns.py` declares a predecessor by filename, `0010_doctor_keys_and_reencrypted_capsules`, while the revision declared inside that file is `0010_doctor_key_rewrapping`. An initial unmodified `alembic upgrade head` against a new empty database failed during graph resolution with a `KeyError` before pytest ran. [Original failure report](AAROGEN_BRANCH_002_VERIFY_SECURITY_REPORT.md) · [clinical migration](../backend/alembic/versions/0012_clinical_entries.py).

The AUTH-004 runner traverses `down_revision` from `0019_numeric_health_ids`, copies those 19 unmodified migration files into a temporary version directory, and runs Alembic against the disposable database. It then queries both `alembic_version` and `to_regclass('public.clinical_entries')`. An earlier intermediate run passed all 91 pre-existing Python tests. Its Node harness expected the older test database name and rejected the AUTH-004 database. The harness now accepts exactly the appropriate disposable name for the selected mode and retains its loopback and role checks.

## Reproducible command

Run from `medconnect-india/backend-nest` in PowerShell with the existing backend dependencies, PostgreSQL utilities and local Nest dependencies installed.

```powershell
$env:PG_BINDIR = 'D:\Program Files\PostgreSQL\18\bin'
python test/run_parity.py --auth004
```

The runner executes `npm run build`, `python tests/auth004_migrate.py`, `python tests/auth004_setup.py`, the complete `python -m pytest tests -q --tb=short` suite with a generated temporary base directory and cache disabled, an independent clinical check with `python -m pytest tests/auth004_clinical_diagnostic.py -q -s --tb=short` in its own temporary pytest directory, and `node --test test/auth.test.mjs test/health.test.mjs`. A failed clinical diagnostic preserves a nonzero final exit while allowing the independent Node stage to run. The paired Python test also invokes `node test/branch_auth004.mjs` with the current test sessions. Existing FastAPI starts on a generated loopback port for the Node regression. [Runner](../backend-nest/test/run_parity.py) · [disposable migration setup](../backend/tests/auth004_migrate.py).

## Observed output

```text
Verified ancestry: 19 revisions. Outside lineage: ['0011_sync_model_columns']
Disposable schema confirmed: 0019_numeric_health_ids, public.clinical_entries
```

Final run on a fresh disposable cluster:

| Suite | Passed | Failed | Blocked |
| --- | ---: | ---: | ---: |
| Full Python suite, including all nine AUTH-004 tests | 100 | 0 | 0 |
| Node test runner | 32 | 0 | 0 |
| Independent clinical acknowledgement diagnostic | 0 | 1 | 0 |
| **Total** | **132** | **1** | **0** |

```text
100 passed, 8 warnings in 1266.21s (0:21:06)
Clinical control acknowledged=True, candidate acknowledged=False, candidate audit reference matches UUID=False, matches redactor=True
1 failed, 4 warnings in 1.53s
ℹ pass 32
ℹ fail 0
ℹ skipped 0
server stopped
Full Python suite exit 0, independent clinical diagnostic exit 1
```

The overall command exited **1**. The 13 paired branch decisions are assertions inside the Python suite and are counted once. All four files previously affected by missing `clinical_entries` passed on the final full Python run. AUTH-004 is ready for independent sandbox review with the clinical defect open.

An earlier full run with the case-reappointment check passed all nine AUTH-004 tests, but a separate assertion in the existing clinical workflow failed intermittently (99 passed, one failed). The existing test acknowledged a critical alert and then found it still unacknowledged in the feed. This failure occurred after the clinical table was verified and concerns a different code path. The earlier failing files were exercised in the full suite, covering real patient booking/billing, report signing/amendment, numeric Health ID mapping, clinical-history consent and portal handoff. The separate browser/Chromium suite was outside this API integration run. The eight standard-suite warnings concern Windows asyncio deprecations, pytest collection of mapped classes named TestOrder, and a deprecated Starlette status constant.

## Critical-alert acknowledgement

The existing acknowledgement handler records the alert UUID as a string in JSON audit details. The general audit helper passes strings through a privacy redactor. A UUID can contain a digit sequence that the redactor recognizes as a phone number. The alert feed joins the stored reference to the original UUID by exact text equality. A changed reference can leave an acknowledged alert displayed as outstanding. The original intermittent run did not retain its random UUID, so its precise input is unknown. The independent synthetic diagnostic uses two valid UUIDs and checks both the HTTP response and stored linkage. [Clinical test](../backend/tests/test_clinical_core.py) · [dedicated diagnostic](../backend/tests/auth004_clinical_diagnostic.py) · [alert read and acknowledgement paths](../backend/app/api/v1/billing.py) · [audit writer](../backend/app/services/audit.py) · [redaction rules](../backend/app/core/logging.py).

A repair to the existing clinical writer, audit link representation or feed requires separate approval. The sandbox work leaves those production paths intact.

## Change inventory

| Area | Inspected or changed |
| --- | --- |
| Existing authentication inspected | FastAPI `app/api/deps.py`, `app/api/v1/auth.py`, `app/core/security.py`, `app/models/auth.py`, `app/services/audit.py`. Nest `src/auth/credentials.ts`, `session.ts`, `tenant.ts` and `src/database.ts`. |
| Standalone FastAPI sandbox | Changed `backend/app/branch_sandbox/app.py`, `models.py` and `policy.py`. Added `integration.py` and `auth004.sql`. |
| Test harnesses | Changed `backend-nest/test/run_parity.py` and its isolated database assertion in `auth.test.mjs`. Added `backend-nest/test/branch_auth004.mjs`, `backend/tests/auth004_migrate.py`, `auth004_setup.py`, `branch_test_support.py`, `test_auth004.py` and `auth004_clinical_diagnostic.py`. Removed the hardcoded shared-server fallback from the three `test_branch_002*.py` modules. |
| Documentation | Seven AUTH-004 reports, BRANCH-001 approval wording where stale, and the remaining-work, changelog and phase trackers. |

Independent review should examine the lab-scoped write lock under realistic concurrency, trusted evidence provisioning, publication governance, SQL service credentials and remediation of the orphan Alembic revision. The sandbox test proves the pinned historical sequence. A deployment using the repository's unmodified default migration graph still needs its own resolution and approval.
