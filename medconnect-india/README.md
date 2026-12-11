# MedConnect India
## National Pathology Laboratory Management & Healthcare Platform

MedConnect India is an enterprise-grade, multi-tenant healthcare software platform connecting independent diagnostic pathology laboratories across India with strict tenant isolation, verified clinical review workflows, local analyzer edge gateways, Quality Control (QC) & Westgard rule evaluation, and client-side encryption for diagnostic reports.

See the [LIMS repository audit](documentation/LIMS_IMPLEMENTATION_AUDIT.md) and [local delivery and acceptance report](documentation/LIMS_DELIVERY.md) for the current implementation and remaining production checks.

## Developer handover

The [current migration tracker](documentation/AAROGEN_REMAINING_WORK.md) records the 14-digit Health ID rollout, the separate NestJS/Prisma readiness service and the remaining Vite, Flutter and Tauri work. See the [current audit](documentation/AAROGEN_EXISTING_PROJECT_AUDIT.md), [migration runbook](documentation/AAROGEN_DATABASE_MIGRATION_PLAN.md) and [verification results](documentation/AAROGEN_TEST_REPORT.md).

New contributors should start with the [developer documentation index](docs/README.md). It records the verified technology stack, compatibility boundaries, dependency-security findings, development workflow, and where each application concern is implemented.

---

## 1. System Architecture & Core Capabilities

1. **Multi-Tenant PostgreSQL Row-Level Security (RLS):**
   - Forced on all 10 tenant-owned tables (`lab_patient_records`, `test_catalog`, `test_orders`, `samples`, `test_results`, `diagnostic_reports`, `reagent_items`, `reagent_lots`, `qc_lots`, `qc_runs`).
   - Transaction-scoped context switching: `SELECT set_config('app.current_tenant_id', :id, true)`.
   - Application runs via restricted `medconnect_app_user` with `NOSUPERUSER` and `NOBYPASSRLS`.

2. **Three-Tier Database Role Separation:**
   - `medconnect_admin`: Initial provisioning and extensions (`uuid-ossp`, `pgcrypto`).
   - `medconnect_migrator`: Schema ownership & Alembic migrations execution.
   - `medconnect_app_user`: DML only, zero DDL privileges, strictly subject to RLS.

3. **Zero-Knowledge Cryptographic Foundation:**
   - **Client-Side Symmetrical Encryption:** AES-256-GCM with authenticated tags and random 96-bit nonces.
   - **Asymmetric Key Encapsulation (KEM):** Recipient-specific X25519 ECDH key exchange + HKDF-SHA256 for report key capsules.
   - **Digital Verification:** Ed25519 cryptographic signatures for pathologist-verified diagnostic reports.
   - **Privacy-Preserving Search:** HMAC-SHA256 blind indexing prevents unauthorized patient discovery across laboratories while enabling exact-match lookups.

4. **NABL & ISO 15189 Compliant Clinical PDF Engine:**
   - ReportLab Flowable engine generating official pathology report PDFs with institutional headers, NABL / ICMR accreditations, patient demographic boxes, tabular parameters with reference ranges and panic flags.
   - Embedded Ed25519 cryptographic certification block with verification QR link pursuant to Section 65B of the Indian Evidence Act & IT Act 2000.
   - Ephemeral AES-256-GCM encryption of PDF bytes and zero-knowledge encapsulation for patient X25519 public keys.

5. **Quality Control (QC) & Levey-Jennings / Westgard Engine:**
   - Evaluation of standard clinical laboratory Westgard multirules ($1_{2s}, 1_{3s}, 2_{2s}, R_{4s}, 4_{1s}, 10_x$).
   - Interactive SVG Levey-Jennings visual chart in the lab workspace.

6. **Automated Bill-of-Materials (BOM) Reagent Deduction:**
   - Automatically decrements reagents per test recipe (e.g. CBC consumes 0.030L Cellpack Diluent, 0.001L Lyse) upon verification using First-In, First-Out (FIFO) lot deduction based on earliest expiry date.

7. **Edge Lab Gateway (`lab-gateway/`):**
   - **ASTM E1381/E1394 Driver:** RS-232 / TCP serial receiver with standard BCC checksum verification.
   - **HL7 v2.x Driver:** Minimal Lower Layer Protocol (MLLP) receiver for `ORU^R01` diagnostic observation messages.
   - **Durable Local Buffer:** Offline-resilient WAL-mode SQLite buffer with SHA-256 idempotency deduplication.
   - **Thermal Barcode Spooler:** Generates and spools ZPL-II labels directly to raw-socket thermal barcode printers.

8. **Multi-Service Docker Containerization:**
   - Dual-network architecture (`public_net` and isolated `internal_db_net`).
   - Zero host exposure of database/internal services.
   - Nginx edge reverse proxy with TLS 1.2/1.3, rate limiting, and 15MB request limits.
   - Non-root containers (`UID 10001` backend, `UID 1001` frontend).

---

## 2. Directory Structure

```text
medconnect-india/
├── backend/                  # FastAPI Application & Alembic Migrations
│   ├── Dockerfile            # Multi-stage Python 3.12-slim non-root image
│   ├── entrypoint.sh         # Startup check & automated migration runner
│   ├── alembic/              # Database schema migrations
│   ├── app/                  # Application core, models, schemas, and API routes
│   └── tests/                # Automated pytest suite
├── frontend/                 # Next.js 15 Web Portal (TypeScript + Tailwind CSS)
│   ├── Dockerfile            # Multi-stage Node 20-Alpine standalone image
│   ├── next.config.mjs       # Standalone build output configuration
│   └── src/app/              # Next.js App Router (login, register, platform, lab, patient)
├── lab-gateway/              # Local Laboratory Edge Gateway (ASTM, HL7, SQLite, ZPL)
├── infrastructure/           # Multi-Service Orchestration
│   └── docker/
│       ├── docker-compose.yml     # Production Compose (Postgres, Backend, Frontend, Nginx)
│       ├── docker-compose.dev.yml # Local development Compose
│       ├── nginx/                 # Nginx reverse proxy configuration & TLS scripts
│       └── postgres/              # Database role & extension initialization scripts
├── documentation/            # Comprehensive guides (DEPLOYMENT.md, TESTING.md, ROADMAP.md)
├── .env.example              # Cryptographic secrets & environment template
└── README.md
```

---

## 3. Running the portals locally

### Windows PowerShell

From the project root, start the backend in its own terminal. The existing local PostgreSQL service must be running. For a new installation, use `backend/.env.example` to configure `backend/.env` with the runtime and migration database URLs for that installation.

```powershell
cd backend
python -m pip install -r requirements.txt
python -m alembic upgrade head
python run.py
```

For fast page opening, build the standalone frontend once and start that build in another terminal. Run `npm.cmd ci` on the first setup and when the lockfile changes. Rebuild when frontend source changes.

```powershell
cd frontend
npm.cmd ci
npm.cmd run build
Copy-Item -Path public -Destination '.next/standalone' -Recurse -Force
Copy-Item -Path '.next/static' -Destination '.next/standalone/.next' -Recurse -Force
$env:HOSTNAME = '127.0.0.1'
$env:PORT = '3000'
node .next/standalone/server.js
```

Open [AAROGEN](http://127.0.0.1:3000) and check the API through the [frontend health route](http://127.0.0.1:3000/api/v1/health). The frontend proxies browser requests to the backend on port 8000. For live code editing, run `npm.cmd run dev -- --hostname 127.0.0.1` inside `frontend/`. The development server compiles routes on first visit. Stop the other frontend before switching modes on port 3000.

### Database and files

On this Windows installation, the `postgresql-x64-18` service stores `medconnect_db` under `C:\Program Files\PostgreSQL\18\data` and accepts the application's connection at `127.0.0.1:5432`. The backend uses the restricted `medconnect_app_user` role in `backend/.env`. Patient and staff accounts, diagnosis entries, lab orders, financial records, audit events and new encrypted PDF payloads are stored in PostgreSQL. Older encrypted report payloads can live in `backend/data/reports`. Patient and doctor private vault keys are stored encrypted in the browser, and lab signing seeds are held by the signing staff. Keep backups of the database, legacy report directory and the separately managed recovery keys.

In Docker, PostgreSQL uses the `pgdata_prod` volume and legacy encrypted report files use `legacy_reports_prod`. Existing deployments with legacy files in a running container must export those files before replacing the container and restore them into the new volume. See [backup and restore instructions](documentation/LIMS_DELIVERY.md#database-and-backup).

### Where each workflow lives

| Area | Frontend | Backend and storage |
| --- | --- | --- |
| Login, sessions and routing | `frontend/src/app/(auth)`, `frontend/src/lib/auth-context.tsx` and `navigation.ts` | `backend/app/api/v1/auth.py` and `services/auth_service.py` handle account and session records. `api/deps.py` checks user, role and tenant on protected calls. |
| Patient and doctor portals | `frontend/src/features/patient` and `frontend/src/features/doctor` | `patients.py`, `doctors.py`, `consent.py` and `clinical_entries.py` handle identity, medical history, consent and report access. |
| Lab workspaces | `frontend/src/app/dashboard` and `frontend/src/features/laboratory` | `laboratories.py` covers staff and dashboard counts. `diagnostics.py` covers the catalog, orders, samples, results, verification and signing. `billing.py`, `inventory.py` and `qc.py` manage finance, reagent stock and quality control. |
| Database and deployment | `frontend/next.config.mjs` forwards same-origin API calls | `backend/alembic/versions` contains schema migrations. `infrastructure/docker` contains Compose and Nginx/TLS configuration. |

See the [latest delivery and verification report](documentation/LIMS_DELIVERY.md) for workflows exercised and production acceptance still required.

Patients can create a health ID, enroll their vault and manage report sharing. Doctors enroll their registration and a platform administrator records the independent verification. Patients explicitly approve clinical care before a doctor can record a consultation or order laboratory tests. Lab staff need a membership in an active lab. A platform administrator can assign the first lab owner when creating the lab.

Configure the SMTP settings in the backend environment for password reset email. Production phone delivery requires a configured SMS provider. Keep private keys and database credentials outside source control.

Use a separate PostgreSQL test database with migrations applied and the restricted runtime role. Set the test database URLs and `ENVIRONMENT=testing` in the test process. From `backend/`, run `python -m pytest tests`. To run the browser tests, set `E2E_BASE_URL` to the isolated test frontend's origin and run `npx.cmd playwright test` from `frontend/`. The browser suite checks for a healthy API in testing mode before creating test records.

## 4. Multi-Service Docker Deployment Quickstart

Detailed production deployment procedures and Windows PowerShell commands are documented in [documentation/DEPLOYMENT.md](documentation/DEPLOYMENT.md).

```powershell
# 1. Generate secrets & configure environment
Copy-Item .env.example .env

# 2. Generate development TLS certificates
& "infrastructure\docker\nginx\generate-certs.ps1"

# 3. Build & start multi-service stack
docker compose -f infrastructure/docker/docker-compose.yml up -d --build

# 4. Check container health
docker compose -f infrastructure/docker/docker-compose.yml ps
```
