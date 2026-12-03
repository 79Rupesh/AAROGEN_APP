# MedConnect India — Comprehensive Testing & Verification Guide

MedConnect India maintains an automated test suite consisting of **28 automated tests** executed against live PostgreSQL instances enforcing Row-Level Security:

---

## 1. Test Suite Modules (28 Tests Total)

### A. Authentication & Session Security (`tests/test_auth.py` — 4 Tests)
- `test_user_registration_and_login_flow`: User creation, Argon2id password hashing (hash never exposed in response), JWT access token generation, protected endpoint access, rotating refresh token cycle, and logout.
- `test_invalid_login_and_generic_error`: Generic authentication errors to prevent user enumeration.
- `test_brute_force_lockout_protection`: Progressive exponential lockout after 5 consecutive failed login attempts.
- `test_refresh_token_reuse_detection`: Automatic token-family revocation when an invalidated refresh token is replayed.

### B. Role-Based Access Control (`tests/test_rbac.py` — 1 Test)
- `test_rbac_member_management_permissions`: Enforces that `LAB_ADMIN` has `MANAGE_USERS` permissions while `TECHNICIAN` is denied (`HTTP 403`).

### C. Multi-Tenant PostgreSQL Row-Level Security (`tests/test_multitenant_rls.py` — 3 Tests / 9 Scenarios)
- `test_tenant_isolation_scenarios_1_to_7`:
  - Scenario 1: Lab A Admin accesses Lab A resources (`200 OK`).
  - Scenario 2: Lab A Admin denied Lab B resources (`403 Forbidden`).
  - Scenario 3: Lab B Admin denied Lab A resources (`403 Forbidden`).
  - Scenario 4: User without membership denied access (`403 Forbidden`).
  - Scenario 5: Deactivated user denied access (`403 Forbidden`).
  - Scenario 6: Anonymous/missing authentication denied (`401 Unauthorized`).
  - Scenario 7: Manipulating tenant ID in URL or body is blocked by backend context checks (`403 Forbidden`).
- `test_direct_database_queries_through_restricted_role_respect_rls`:
  - Queries using `medconnect_app_user` with no tenant context return 0 rows (fail-closed).
  - Setting Tenant A context returns strictly Tenant A rows.
  - Setting Tenant B context returns strictly Tenant B rows.
- `test_connection_and_transaction_reuse_does_not_leak_tenant_context`:
  - Connection pooling test: transaction-scoped `SELECT set_config('app.current_tenant_id', :id, true)` automatically purges on transaction commit/rollback, ensuring 0 leakage on connection reuse.

### D. Zero-Knowledge Cryptography (`tests/test_crypto.py` — 4 Tests)
- `test_aes_gcm_encryption_and_decryption`: Symmetrical AES-256-GCM authenticated encryption with random 96-bit nonces.
- `test_x25519_dek_encapsulation_and_decapsulation`: Ephemeral ECDH key agreement + HKDF-SHA256 for report key capsules.
- `test_ed25519_digital_signature_certification`: Asymmetric digital signatures for pathologist report certification.
- `test_blind_indexing_determinism_and_prevention_of_raw_search`: HMAC-SHA256 blind indexing for exact patient lookups without exposing identifiers.

### E. Clinical Core & Review Pipeline (`tests/test_clinical_core.py` — 1 Test)
- `test_full_clinical_laboratory_workflow`: Accessioning barcode generation, raw machine ingestion (`RAW_MACHINE_UNVERIFIED`), technician review, historical delta checks, and pathologist digital signing.

### F. Local Lab Edge Gateway (`tests/test_gateway.py` — 4 Tests)
- `test_astm_parser_and_checksum`: ASTM E1381 frame parser & BCC checksum validation.
- `test_hl7_oru_r01_parser`: HL7 v2.x MLLP parser for `ORU^R01` messages.
- `test_sqlite_durable_buffer_and_deduplication`: Offline WAL SQLite durable buffer with SHA-256 idempotency deduplication.
- `test_zpl_thermal_barcode_label_generation`: ZPL-II thermal label generation for barcode tube printers.

### G. Reagent Inventory & Sovereign Consent (`tests/test_inventory_and_consent.py` — 1 Test)
- `test_inventory_and_consent_workflows`: Reagent catalog creation, lot reception, inventory consumption, low-stock threshold alerting, cross-lab consent grants, and emergency break-glass audit logs.

### H. Automated Bill-of-Materials Deduction (`tests/test_bom_consumption.py` — 1 Test)
- `test_bom_reagent_consumption_fifo`: Automated deduction of reagents per test recipe (CBC consuming Cellpack Diluent & Lyse) with FIFO lot deduction based on earliest expiry.

### I. Quality Control & Westgard Rules (`tests/test_qc_and_westgard.py` — 2 Tests)
- `test_westgard_pure_rules_engine`: Unit test verifying all 6 clinical Westgard rules ($1_{2s}, 1_{3s}, 2_{2s}, R_{4s}, 4_{1s}, 10_x$).
- `test_qc_api_workflow_and_rls`: API test for QC lot registration, daily run evaluation, Levey-Jennings plot generation, and cross-tenant isolation.

### J. Clinical PDF Generation Engine (`tests/test_report_generator.py` — 1 Test)
- `test_clinical_pdf_generation_and_ed25519_encryption`: ReportLab PDF generation, Ed25519 digital signature embedding, Section 65B compliance, and AES-256-GCM encryption with X25519 KEM.

### K. PII Redaction & Health Checks (`tests/test_logging.py`, `tests/test_health.py` — 6 Tests)
- Redaction of phone numbers, Aadhaar numbers, Bearer tokens, and passwords from logs.
- Root and health probe validation.

---

## 2. Test Execution Commands

### Host-Based Test Execution (Windows PowerShell)
```powershell
cd "D:\minor project\Abhi\medconnect-india\backend"
$env:DATABASE_URL="postgresql+psycopg://medconnect_app_user:medconnect_app_pw@127.0.0.1:5433/medconnect_db"
python -m pytest -v
```

### In-Container Test Execution (Docker)
```powershell
docker compose -f infrastructure/docker/docker-compose.yml exec backend python -m pytest -v
```

### Frontend TypeScript Check & Production Build
```powershell
cd "D:\minor project\Abhi\medconnect-india\frontend"
npx tsc --noEmit
npm run build
```
