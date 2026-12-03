# MedConnect India
## National Pathology Laboratory Management & Healthcare Platform

MedConnect India is an enterprise-grade, multi-tenant healthcare software platform connecting independent diagnostic pathology laboratories across India with strict tenant isolation, verified clinical review workflows, local analyzer edge gateways, Quality Control (QC) & Westgard rule evaluation, and zero-knowledge privacy guarantees for patient records.

## Developer handover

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
│   ├── alembic/              # Database schema migrations (0001 to 0004)
│   ├── app/                  # Application core, models, schemas, and API routes
│   └── tests/                # Automated pytest suite (28 tests)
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

## 3. Automated Test Suite (28 Tests — 100% Passed)

```bash
cd medconnect-india/backend
$env:DATABASE_URL="postgresql+psycopg://medconnect_app_user:medconnect_app_pw@127.0.0.1:5433/medconnect_db"
python -m pytest -v
```

```text
======================= 28 passed, 2 warnings in 6.64s ========================
```
*Full test suite breakdown and RLS scenario details are documented in [documentation/TESTING.md](file:///D:/minor%20project/Abhi/medconnect-india/documentation/TESTING.md).*

---

## 4. Multi-Service Docker Deployment Quickstart

Detailed production deployment procedures and Windows PowerShell commands are documented in [documentation/DEPLOYMENT.md](file:///D:/minor%20project/Abhi/medconnect-india/documentation/DEPLOYMENT.md).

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
