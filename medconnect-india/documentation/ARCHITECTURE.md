# MedConnect India — Architecture Specification

## 1. Modular Monolith Architecture
MedConnect India is structured as a modular monolith inside an asynchronous FastAPI Python runtime, backed by PostgreSQL and Next.js 15:
- **Clean Logical Separation:** Logical layers for `core` (config, database, security, logging), `api/v1` (versioned controllers), `models` (SQLAlchemy ORM with RLS hooks), `schemas` (Pydantic validation DTOs), and `services` (business logic, auth, audit).
- **Tenant Context Injection:** Fast dependency injection via `TenantSecurityDependency` extracts server-side membership, validates active roles, and configures PostgreSQL transaction-scoped variables.

## 2. Segregated User Interfaces
The system provides four segregated user portals:
1. **Platform Operations:** Tenant onboarding, platform billing, global compliance audit logs.
2. **Laboratory Administrators:** Lab-level configuration, staff role assignment (RBAC), test catalog customization, local reference ranges.
3. **Laboratory Staff Workbench:**
   - Phlebotomist / Reception: Patient registration, sample collection, barcode label printing.
   - Lab Technician: Accessioning, bench worklists, raw analyzer result review.
   - Pathologist: Clinical result verification, delta checks, critical limit alerts, Ed25519 digital report signing.
4. **Patient Health Portal:** Passwordless/MFA-secured portal where patients manage their record access keys, view signed diagnostic reports, and approve or revoke cross-laboratory consent requests.

## 3. Database Isolation Architecture
- PostgreSQL Row-Level Security (RLS) is forced across all tenant-owned tables.
- Transaction-scoped variable `app.current_tenant_id` ensures connection pools never leak state across requests.
- The runtime database user `medconnect_app_user` has `NOSUPERUSER` and `NOBYPASSRLS` privileges.
