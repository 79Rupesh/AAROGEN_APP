# MedConnect India — Complete System Documentation Index

## Overview

Welcome to the MedConnect India Architecture, Engineering & Security Documentation. MedConnect India is a nationwide, zero-knowledge, multi-tenant digital healthcare ecosystem connecting patients, doctors, independent diagnostic laboratories, medical suppliers, and platform administrators across India.

This index serves as the centralized directory for all architectural references, code-level documentation, database schemas, cryptographic specifications, API references, testing instructions, and operational manuals.

---

## Documentation Directory

| Document | Category | Scope & Purpose |
| :--- | :--- | :--- |
| [MASTER_PROJECT_AUDIT_REPORT.md](./MASTER_PROJECT_AUDIT_REPORT.md) | Master Audit | Comprehensive master audit report covering Phases 1-5, architecture, and security evaluation. |
| [MASTER_SECURITY_FINDINGS_REGISTER.md](./MASTER_SECURITY_FINDINGS_REGISTER.md) | Security | Complete register of audited security vulnerabilities (SEC-01 to SEC-08) and status. |
| [MASTER_REMEDIATION_REPORT.md](./MASTER_REMEDIATION_REPORT.md) | Remediation | Detailed code-level remediation report documenting all applied security fixes. |
| [MASTER_TEST_EVIDENCE.md](./MASTER_TEST_EVIDENCE.md) | Verification | Automated test evidence: 59/59 passing Pytest tests and Next.js 15 production build evidence. |
| [MASTER_PRODUCTION_READINESS_REPORT.md](./MASTER_PRODUCTION_READINESS_REPORT.md) | Operations | Production readiness checklist, operational requirements, HSM setup, and deployment guides. |
| [MASTER_REPOSITORY_ORGANIZATION_REPORT.md](./MASTER_REPOSITORY_ORGANIZATION_REPORT.md) | Repository | Complete repository inventory, component layout, and dependency health report. |
| [PROJECT_STRUCTURE.md](./PROJECT_STRUCTURE.md) | Architecture | Complete directory tree, workspace inventory, and component breakdown. |
| [BACKEND_CODE_REFERENCE.md](./BACKEND_CODE_REFERENCE.md) | Engineering | In-depth module-by-module reference of FastAPI backend, services, security, and models. |
| [FRONTEND_CODE_REFERENCE.md](./FRONTEND_CODE_REFERENCE.md) | Engineering | Next.js 15 App Router architecture, responsive UI components, QR rendering, and crypto modules. |
| [DATABASE_SCHEMA_REFERENCE.md](./DATABASE_SCHEMA_REFERENCE.md) | Database | PostgreSQL 18 relational schema, RLS policies, blind indexing, and Alembic migrations (0001-0006). |
| [API_REFERENCE.md](./API_REFERENCE.md) | API | Complete OpenAPI/REST API endpoint catalog, authentication, request/response models, and error states. |
| [SECURITY_ARCHITECTURE.md](./SECURITY_ARCHITECTURE.md) | Cybersecurity | Zero-Knowledge architecture, X25519/Ed25519 cryptography, recycled SIM defense, rate limiting, and DISHA/DPDP compliance. |
| [ENVIRONMENT_CONFIGURATION.md](./ENVIRONMENT_CONFIGURATION.md) | Operations | Production and development environment variables, secret management, Pepper rotation, and security guards. |
| [TESTING_GUIDE.md](./TESTING_GUIDE.md) | Quality Assurance | Pytest test suite (48 tests), TypeScript typechecking, Next.js build verification, and test execution procedures. |
| [DEVELOPMENT_GUIDE.md](./DEVELOPMENT_GUIDE.md) | Development | Local setup instructions, database migrations, running tests, frontend development, and contributing workflows. |
| [PHASE_5_FINAL_REMEDIATION_AND_ORGANIZATION_REPORT.md](./PHASE_5_FINAL_REMEDIATION_AND_ORGANIZATION_REPORT.md) | Audit & Milestones | Executive and technical completion report for Phase 5 security remediation and repository organization. |

---

## Architectural Principles

1. **Universal App (One Application)**: Single responsive Progressive Web Application (PWA) built on Next.js 15, React, and TypeScript serving patients, doctors, laboratories, and suppliers.
2. **Zero-Knowledge Encryption**: Medical diagnostic test data is encrypted client-side using hybrid X25519 key encapsulation and AES-256-GCM authenticated ciphertexts. The platform backend never possesses or stores private decryption keys.
3. **Permanent Patient Health ID**: Globally unique, 130-bit entropy, Crockford Base32-encoded identifier (`MC-P-XXXXX-XXXXX-XXXXX-XXXXX-XXXXX-C`) featuring 100% single-character mutation detection and adjacent transposition detection.
4. **Recycled SIM & Shared Phone Protection**: Multiple family members and recycled mobile number holders can register distinct identities under a single phone number without collision or cross-account data leakage. Identity recovery requires demographic challenge verification.
5. **Multi-Tenant Row-Level Security**: PostgreSQL 18 Row-Level Security (RLS) guarantees absolute cryptographic isolation between diagnostic laboratory tenants.
