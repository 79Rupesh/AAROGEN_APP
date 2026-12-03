# MedConnect India — Project Structure & Directory Inventory

## High-Level Repository Architecture

MedConnect India is organized as a unified monorepo consisting of:
1. `backend/`: High-performance FastAPI asynchronous backend with SQLAlchemy, Alembic, PostgreSQL 18 RLS, and cryptographic services.
2. `frontend/`: Responsive Next.js 15 (React 19, TypeScript, Tailwind CSS) Universal Application.
3. `documentation/`: Comprehensive system architecture, security audits, database schemas, and engineering guides.
4. `infrastructure/`: Database migration scripts, test data directories, and deployment configuration.

---

## Detailed Directory Tree

```
medconnect-india/
│
├── backend/
│   ├── alembic/
│   │   ├── versions/
│   │   │   ├── 0001_initial_schema.py
│   │   │   ├── 0002_rls_policies.py
│   │   │   ├── 0003_clinical_core_rls.py
│   │   │   ├── 0004_gateway_inventory_qc_consent.py
│   │   │   ├── 0005_phase5_patient_identity.py
│   │   │   └── 0006_recycled_sim_and_distributed_rate_limiting.py
│   │   ├── env.py
│   │   └── script.py.mako
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── auth.py
│   │   │       ├── clinical.py
│   │   │       ├── gateway.py
│   │   │       ├── health.py
│   │   │       ├── inventory.py
│   │   │       ├── patients.py
│   │   │       ├── qc.py
│   │   │       └── rbac.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── crypto.py
│   │   │   ├── database.py
│   │   │   ├── logging.py
│   │   │   ├── rls.py
│   │   │   └── security.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── clinical.py
│   │   │   ├── consent.py
│   │   │   ├── gateway.py
│   │   │   ├── inventory.py
│   │   │   ├── patient.py
│   │   │   ├── qc.py
│   │   │   └── user.py
│   │   ├── schemas/
│   │   │   ├── auth.py
│   │   │   ├── clinical.py
│   │   │   ├── consent.py
│   │   │   ├── gateway.py
│   │   │   ├── inventory.py
│   │   │   ├── patient.py
│   │   │   └── qc.py
│   │   ├── services/
│   │   │   ├── astm_parser.py
│   │   │   ├── bom_engine.py
│   │   │   ├── hl7_parser.py
│   │   │   ├── otp_service.py
│   │   │   ├── patient_id_service.py
│   │   │   ├── pdf_generator.py
│   │   │   ├── sqlite_buffer.py
│   │   │   ├── westgard_engine.py
│   │   │   └── zpl_generator.py
│   │   └── main.py
│   ├── tests/
│   │   ├── test_auth.py
│   │   ├── test_bom_consumption.py
│   │   ├── test_clinical_core.py
│   │   ├── test_crypto.py
│   │   ├── test_gateway.py
│   │   ├── test_health.py
│   │   ├── test_inventory_and_consent.py
│   │   ├── test_logging.py
│   │   ├── test_multitenant_rls.py
│   │   ├── test_patient_decryption.py
│   │   ├── test_phase5_patient_identity.py
│   │   ├── test_qc_and_westgard.py
│   │   ├── test_rbac.py
│   │   └── test_report_generator.py
│   ├── alembic.ini
│   ├── requirements.txt
│   └── .env
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── lab/
│   │   │   │   └── page.tsx
│   │   │   ├── login/
│   │   │   │   └── page.tsx
│   │   │   ├── patient/
│   │   │   │   ├── recover/
│   │   │   │   │   └── page.tsx
│   │   │   │   └── page.tsx
│   │   │   ├── platform/
│   │   │   │   └── page.tsx
│   │   │   ├── register/
│   │   │   │   └── page.tsx
│   │   │   ├── globals.css
│   │   │   ├── layout.tsx
│   │   │   └── page.tsx
│   │   ├── components/
│   │   │   ├── DigitalPatientCard.tsx
│   │   │   ├── PatientIdRecoveryModal.tsx
│   │   │   ├── Navigation.tsx
│   │   │   └── ...
│   │   └── lib/
│   │       ├── crypto.ts
│   │       └── api.ts
│   ├── package.json
│   ├── tsconfig.json
│   └── tailwind.config.js
│
├── documentation/
│   ├── DOCUMENTATION_INDEX.md
│   ├── PROJECT_STRUCTURE.md
│   ├── BACKEND_CODE_REFERENCE.md
│   ├── FRONTEND_CODE_REFERENCE.md
│   ├── DATABASE_SCHEMA_REFERENCE.md
│   ├── API_REFERENCE.md
│   ├── SECURITY_ARCHITECTURE.md
│   ├── ENVIRONMENT_CONFIGURATION.md
│   ├── TESTING_GUIDE.md
│   ├── DEVELOPMENT_GUIDE.md
│   └── PHASE_5_FINAL_REMEDIATION_AND_ORGANIZATION_REPORT.md
│
└── infrastructure/
    └── test_pgdata/
```
