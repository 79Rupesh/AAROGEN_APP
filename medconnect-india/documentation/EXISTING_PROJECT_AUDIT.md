# MedConnect India — Comprehensive Existing Project Inventory & Code Audit

## 1. Executive Audit Overview
This audit examines the actual physical code in the workspace (`C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india`), evaluating every subsystem, database migration, cryptographic module, backend endpoint, and user interface.

No claims from previous progress reports have been assumed without direct source inspection.

---

## 2. Workspace & Application Structure Inventory

```
medconnect-india/
├── backend/                  # FastAPI 0.115+, Python 3.12+ Modular Monolith
│   ├── alembic/              # Database schema migrations (0001 to 0004)
│   ├── app/
│   │   ├── api/v1/           # Versioned controllers (auth, labs, patients, diagnostics, inventory, qc, consent)
│   │   ├── core/             # Config, logging, security, database session, async event loop
│   │   ├── models/           # SQLAlchemy 2.0 ORM models (22 PostgreSQL tables)
│   │   ├── schemas/          # Pydantic v2 DTOs and validation
│   │   └── services/         # Business logic (encryption, report generation, RBAC, BOM, Westgard)
│   ├── data/                 # Local filesystem storage for encrypted report PDFs
│   ├── tests/                # Pytest integration suite (15 test modules, 38 test suites)
│   └── run.py                # Windows SelectorEventLoop wrapper for psycopg async execution
├── frontend/                 # Next.js 15.1.7 (React 19, TypeScript 5.7, Tailwind CSS 3.4)
│   ├── src/
│   │   ├── app/              # App Router route groups ((auth), lab, patient, platform)
│   │   ├── components/       # UI Components (Navbar, ProtectedRoute)
│   │   └── lib/              # Frontend Auth context, Web Crypto API envelope, PBKDF2 keystore
│   └── .env.local            # Frontend backend API configuration
├── lab-gateway/              # Standalone Python edge gateway for laboratory analyzers
│   ├── buffer/               # SQLite local offline buffer (sqlite_buffer.py)
│   ├── connectors/           # ASTM E1381/E1394 & HL7 v2.x analyzer serial/TCP drivers
│   ├── print_agent/          # Spooler for local direct thermal/barcode printing
│   └── sync/                 # Background synchronization daemon
├── infrastructure/           # Docker Compose, Nginx reverse proxy, and PostgreSQL configurations
│   ├── docker-compose.yml    # Multi-service container orchestration
│   ├── docker-compose.prod.yml
│   ├── nginx/                # Reverse proxy with TLS and security headers
│   └── postgresql/           # Init scripts and RLS configuration
└── documentation/            # Architecture specifications, security audits, and ADRs
```

### Critical Workspace Finding Regarding Mobile Application:
- **Actual State:** The current workspace contains a single **Next.js 15 web application** (`frontend/`) and a **Python FastAPI backend** (`backend/`).
- **Finding:** There is **no separate standalone Android (Kotlin/Java/Gradle), iOS (Xcode/Swift), Flutter, or React Native repository** inside the current workspace.
- **Classification:** The existing frontend is built with mobile-responsive design principles (Tailwind CSS breakpoints `sm:`, `md:`, `lg:`), functioning as a responsive web app accessible from mobile browsers. It is architected such that it can either be converted into an official Progressive Web App (PWA) with offline service workers or connected to a dedicated cross-platform mobile app (React Native / Flutter) consuming the shared FastAPI backend REST APIs.

---

## 3. Subsystem Audit & Verification Status

Every module is classified strictly according to actual code inspection:

| Module / Capability | File Location | Functional Description | Verification Status | Notes / Limitations |
| :--- | :--- | :--- | :--- | :--- |
| **Modular FastAPI Setup** | `backend/app/main.py` | FastAPI 0.115 application factory, lifespan, CORS, custom safe logging middleware | **IMPLEMENTED AND VERIFIED** | Healthy; responds at `/api/v1/health` and `/api/v1/docs` |
| **Windows Psycopg Event Loop** | `backend/run.py` | Overrides default Proactor loop with `SelectorEventLoop` for async psycopg | **IMPLEMENTED AND VERIFIED** | Solves Windows async DB probe crash |
| **PostgreSQL Multi-Tenant Schema** | `backend/app/models/` | 22 relational tables covering users, labs, memberships, test catalog, orders, QC, inventory | **IMPLEMENTED AND VERIFIED** | Fully migrated via Alembic 0001–0004 |
| **PostgreSQL Row-Level Security (RLS)** | `backend/alembic/versions/` | Tenant isolation forced at DB level using `app.current_tenant_id` session variable | **IMPLEMENTED AND VERIFIED** | Tested across 7 cross-tenant intrusion scenarios |
| **Argon2id Authentication** | `backend/app/api/v1/auth.py` | Secure password hashing, brute-force lockout, JWT access & refresh tokens | **IMPLEMENTED AND VERIFIED** | Robust; passes token rotation tests |
| **Default Seed Script** | Missing | Seed data for default Super Admin, Demo Lab, and Doctor | **NOT IMPLEMENTED** | DB has 367 pytest-generated users, but no standard manual login seed |
| **Laboratory Workbench** | `backend/app/api/v1/diagnostics.py` | Barcode sample tracking, panic value checks, technician review, pathologist verification | **IMPLEMENTED AND VERIFIED** | Backend routes complete and tested |
| **Laboratory UI Workbench** | `frontend/src/app/lab/page.tsx` | Next.js interface for sample scanning, result review, and inventory | **PARTIALLY IMPLEMENTED** | Working UI, but contains hardcoded `http://127.0.0.1:8000` URLs and mock QC state |
| **Inventory & BOM Consumption** | `backend/app/services/bom_service.py` | Automated reagent lot deduction when tests are accessioned/verified | **IMPLEMENTED AND VERIFIED** | Verified with test suite `test_bom_consumption.py` |
| **Quality Control & Westgard Engine**| `backend/app/services/qc_engine.py` | Evaluates 1_2s, 1_3s, 2_2s, R_4s, 4_1s, 10x rules on Levey-Jennings data | **IMPLEMENTED AND VERIFIED** | Tested via `test_qc_and_westgard.py` |
| **Patient Permanent Identity** | `backend/app/models/patient.py` | `global_patients` and `lab_patient_records` with blind index matching | **PARTIALLY IMPLEMENTED** | Schema and discovery exist; lacks user-friendly ID format (e.g. `MC-P-XXXXX`) and SMS OTP recovery |
| **Doctor Portal & Role** | Missing | Dedicated doctor dashboard, doctor registration, and clinical record viewer | **NOT IMPLEMENTED** | Needs `DOCTOR` role in RBAC and `/doctor` route in frontend |
| **WhatsApp / SMS Delivery** | Missing | Dispatching authenticated report access links to patient mobile numbers | **NOT IMPLEMENTED** | Relies on simulated endpoints; no live SMS/WhatsApp provider integration |
| **Digital Printing Partner Network** | Missing | Ephemeral one-time print authorization tokens for cyber cafes | **NOT IMPLEMENTED** | Core printing concept defined; partner endpoints and UI not yet built |
| **B2B Equipment Marketplace** | Missing | Bulk reagent and diagnostic equipment procurement catalog | **NOT IMPLEMENTED** | No supplier schema, vendor catalog, or purchase order workflows |
| **Patient Zero-Knowledge Crypto** | `frontend/src/lib/crypto.ts` | X25519 key agreement, HKDF-SHA256, AES-256-GCM browser-side decryption | **IMPLEMENTED AND VERIFIED** | Fully compatible with backend envelope |
| **Patient Key Vault** | `frontend/src/lib/keystore.ts` | PBKDF2-derived passphrase vault for private keys | **IMPLEMENTED AND VERIFIED** | Verified; audited against XSS risks |
| **Encrypted PDF Storage** | `backend/app/services/storage.py` | Local filesystem storage for encrypted report payloads | **PARTIALLY IMPLEMENTED** | Works for single-node; not S3/MinIO cloud-ready |
| **Laboratory Analyzer Gateway** | `lab-gateway/` | ASTM E1381/E1394 and HL7 v2.x serial/TCP drivers with SQLite buffer | **IMPLEMENTED BUT NOT VERIFIED** | Python code exists in repo, but not running as a continuous background daemon |
| **Docker Compose Orchestration** | `infrastructure/` | Containerized setup for PostgreSQL, Redis, FastAPI backend, Next.js frontend, Nginx | **IMPLEMENTED BUT NOT VERIFIED** | Config files created; current live run is native Windows host |

---

## 4. Key Gaps & Inconsistencies Requiring Attention
1. **Frontend API Hardcoding:** `frontend/src/app/platform/page.tsx` and `frontend/src/app/lab/page.tsx` reference `http://127.0.0.1:8000` directly rather than `process.env.NEXT_PUBLIC_API_URL`.
2. **Missing Doctor Role in Database Enum:** PostgreSQL `user_role` enum currently contains `PLATFORM_ADMIN`, `LAB_ADMIN`, `PATHOLOGIST`, `TECHNICIAN`, `PATIENT`. It must be extended to include `DOCTOR`, `SUPPLIER`, and `PRINT_PARTNER`.
3. **No Direct WhatsApp / SMS Service Connector:** The system needs an abstraction layer (e.g., `NotificationService`) supporting WhatsApp Business Cloud API / Twilio / Gupshup with an offline mock mode for development.
4. **Permanent Health ID Numbering Scheme:** The current `global_patients` table stores UUIDs and blinded hashes. A user-friendly, verifiable permanent identifier (e.g. `MC-P-YYYY-XXXXXX` with Luhn check digit) must be added.
