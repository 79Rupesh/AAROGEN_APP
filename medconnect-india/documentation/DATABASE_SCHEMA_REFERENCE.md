# MedConnect India — Database Schema Reference

## Overview

The MedConnect India persistence tier is powered by PostgreSQL 18 with Row-Level Security (RLS) and cryptographic blind indexing. Migrations are managed deterministically via Alembic (`backend/alembic`).

---

## Migration History

| Revision | File | Description |
| :--- | :--- | :--- |
| `0001` | `0001_initial_schema.py` | Tenant organizations, users, roles, permissions, and audit logs. |
| `0002` | `0002_rls_policies.py` | PostgreSQL Row-Level Security policies enforcing tenant isolation. |
| `0003` | `0003_clinical_core_rls.py` | Diagnostic orders, test definitions, results, and lab patient records. |
| `0004` | `0004_gateway_inventory_qc_consent.py` | Analyzer ingestion buffers, BOM inventory, Westgard QC, and patient consent grants. |
| `0005` | `0005_phase5_patient_identity.py` | Global patients registry, OTP verification, and patient recovery audit events. |
| `0006` | `0006_recycled_sim_and_distributed_rate_limiting.py` | Multiple patients per mobile number, demographic challenge (`birth_year`), and `ip_rate_limits` table. |

---

## Key Tables

### 1. `global_patients`
Central, cross-laboratory patient identity directory.
- `id` (UUID, Primary Key): Internal unique global patient identifier.
- `permanent_patient_id` (VARCHAR(35), Unique, Indexed): Public Crockford Base32 Patient Health ID (`MC-P-...`).
- `full_name` (VARCHAR(255), Nullable): Legal name of patient.
- `birth_year` (INTEGER, Nullable): Birth year for demographic challenge verification.
- `blind_index_phone` (VARCHAR(64), Indexed, Non-Unique): HMAC-SHA256 blind index of normalized mobile number. Non-unique constraint allows multiple family members and recycled SIM holders to register distinct identities.
- `is_mobile_verified` (BOOLEAN): Mobile OTP verification status.
- `patient_public_key` (VARCHAR(128), Nullable): Base64-encoded X25519 public key.
- `card_status` (VARCHAR(32)): Status flag (`ACTIVE`, `SUSPENDED`).
- `card_issued_at` (TIMESTAMP WITH TIME ZONE): Issuance timestamp.

### 2. `ip_rate_limits`
Cross-worker distributed rate limiting table for OTP request throttling and toll fraud protection.
- `ip_address` (VARCHAR(64), Primary Key): Client IPv4 or IPv6 address.
- `request_count` (INTEGER): Number of OTP requests made within sliding window.
- `window_start` (TIMESTAMP WITH TIME ZONE): Start timestamp of current rate limit window.
- `updated_at` (TIMESTAMP WITH TIME ZONE): Last request timestamp.

### 3. `otp_verifications`
Ephemeral storage for OTP verification challenges.
- `id` (UUID, Primary Key): Record ID.
- `phone_blind_index` (VARCHAR(64), Indexed): HMAC-SHA256 of target mobile number.
- `otp_verifier_hash` (VARCHAR(64)): HMAC-SHA256(`phone:otp:purpose`, pepper). Zero plaintext OTPs are stored.
- `purpose` (VARCHAR(32)): Purpose string (`REGISTRATION`, `ID_RECOVERY`, `LOGIN`).
- `attempts` (INTEGER): Incorrect submission count (locks at `OTP_MAX_ATTEMPTS`).
- `expires_at` (TIMESTAMP WITH TIME ZONE): Expiration timestamp (default 5 minutes).
- `is_verified` (BOOLEAN): Verification status flag. Set to `True` immediately upon verification to prevent replay attacks.

### 4. `patient_recovery_events`
Immutable security audit log for Patient ID recovery and staff QR scanning.
- `id` (UUID, Primary Key): Event ID.
- `global_patient_id` (UUID, Foreign Key -> `global_patients.id`): Target patient ID.
- `event_type` (VARCHAR(64)): Event type (`SELF_SERVICE_VERIFIED_RECOVERY`, `SUSPECTED_RECYCLED_SIM_CHALLENGE_FAILED`, `STAFF_QR_SCAN_RESOLUTION`).
- `ip_address` (VARCHAR(64)): Request client IP.
- `user_agent` (VARCHAR(255)): Request user agent.
- `status` (VARCHAR(32)): Outcome (`SUCCESS`, `FAILED`).
- `created_at` (TIMESTAMP WITH TIME ZONE): Event timestamp.

---

## Row-Level Security (RLS) Configuration

- Dedicated database roles:
  - `medconnect_app_user`: Restricted runtime role subject to RLS policies.
  - `postgres` / `medconnect_admin`: Superuser role for running schema migrations.
- RLS Policies on Clinical & Laboratory Tables:
  ```sql
  ALTER TABLE lab_patient_records ENABLE ROW LEVEL SECURITY;
  CREATE POLICY tenant_isolation_lab_patients ON lab_patient_records
      USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid);
  ```
- RLS context is set dynamically per request via `app.core.rls.TenantContextManager`.
