# MedConnect India — Database Schema Specification

## PostgreSQL Multi-Tenant Database (`medconnect_db`)

### 1. Database Roles
- `medconnect_admin`: DDL migrations owner (owns tables and extensions).
- `medconnect_app_user`: Application runtime user (`NOSUPERUSER`, `NOBYPASSRLS`, `NOCREATEDB`).

### 2. Core Tables Implemented in Phase 2

#### `users`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK, DEFAULT uuid_generate_v4() | Universal user identity |
| `email` | VARCHAR(255) | UNIQUE, NOT NULL, INDEX | Primary login identifier |
| `password_hash` | VARCHAR(255) | NOT NULL | Argon2id memory-hard password hash |
| `full_name` | VARCHAR(255) | NOT NULL | Full legal or professional name |
| `phone_number` | VARCHAR(32) | NULLABLE | Primary mobile number |
| `is_active` | BOOLEAN | NOT NULL, DEFAULT true | Account status flag |
| `is_platform_admin` | BOOLEAN | NOT NULL, DEFAULT false | Platform operator privilege |
| `failed_login_attempts` | INTEGER | NOT NULL, DEFAULT 0 | Counter for lockout detection |
| `locked_until` | TIMESTAMPTZ | NULLABLE | Temporary brute-force lockout timestamp |
| `password_reset_token_hash`| VARCHAR(64) | NULLABLE, INDEX | SHA-256 hash of active reset token |
| `password_reset_expires_at`| TIMESTAMPTZ | NULLABLE | Reset token expiry timestamp |
| `created_at` / `updated_at` | TIMESTAMPTZ | NOT NULL | Audit timestamps |

#### `laboratories`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Laboratory tenant identifier |
| `name` | VARCHAR(255) | NOT NULL | Laboratory legal registered entity name |
| `code` | VARCHAR(64) | UNIQUE, NOT NULL, INDEX | Lab abbreviation code (e.g. LAB-DEL-01) |
| `license_number` | VARCHAR(128) | NOT NULL | Clinical establishment registration license |
| `is_active` | BOOLEAN | NOT NULL, DEFAULT true | Operational state |
| `created_at` / `updated_at` | TIMESTAMPTZ | NOT NULL | Audit timestamps |

#### `laboratory_memberships`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Membership identifier |
| `laboratory_id` | UUID | FK -> laboratories.id, NOT NULL | Tenant foreign key |
| `user_id` | UUID | FK -> users.id, NOT NULL | User foreign key |
| `role` | VARCHAR(32) | NOT NULL | `LAB_ADMIN`, `PATHOLOGIST`, `TECHNICIAN`, `RECEPTIONIST` |
| `is_active` | BOOLEAN | NOT NULL, DEFAULT true | Active status in this laboratory |
| `uq_lab_user_membership` | UNIQUE | (laboratory_id, user_id) | Enforces single membership record per lab |

#### `user_sessions`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Session ID encoded in access token |
| `user_id` | UUID | FK -> users.id, NOT NULL | Authenticated user |
| `active_laboratory_id` | UUID | FK -> laboratories.id, NULLABLE | Currently selected laboratory workspace |
| `session_token_hash` | VARCHAR(64) | UNIQUE, NOT NULL, INDEX | SHA-256 hash of opaque session token |
| `ip_address` / `user_agent` | VARCHAR | NULLABLE | Client environment metadata |
| `is_revoked` | BOOLEAN | NOT NULL, DEFAULT false | Revocation state |
| `expires_at` | TIMESTAMPTZ | NOT NULL | Expiry timestamp |

#### `refresh_tokens`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Token record ID |
| `user_id` | UUID | FK -> users.id, NOT NULL | Authenticated user |
| `token_family` | UUID | NOT NULL, INDEX | Family identifier for replay attack detection |
| `token_hash` | VARCHAR(64) | UNIQUE, NOT NULL, INDEX | SHA-256 hash of rotating refresh token |
| `is_revoked` | BOOLEAN | NOT NULL, DEFAULT false | Revocation state |
| `expires_at` | TIMESTAMPTZ | NOT NULL | Expiry timestamp |

#### `audit_events`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Event ID |
| `laboratory_id` | UUID | FK -> laboratories.id, NULLABLE | Associated laboratory tenant |
| `user_id` | UUID | FK -> users.id, NULLABLE | Actor user ID |
| `event_type` | VARCHAR(64) | NOT NULL, INDEX | Security event code |
| `ip_address` / `user_agent` | VARCHAR | NULLABLE | Client metadata |
| `details` | JSONB | NULLABLE | Sanitized event parameters (No credentials/PII) |
| `created_at` | TIMESTAMPTZ | NOT NULL, INDEX | Event timestamp |

#### `laboratory_resources` (Tenant-Owned Resource)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | Resource ID |
| `laboratory_id` | UUID | FK -> laboratories.id, NOT NULL, INDEX | Tenant ID (Protected by RLS) |
| `name` | VARCHAR(255) | NOT NULL | Resource / equipment name |
| `resource_type` | VARCHAR(64) | NOT NULL | Equipment, Configuration, etc. |
| `data` | JSONB | NULLABLE | JSON parameters |
| `created_at` / `updated_at` | TIMESTAMPTZ | NOT NULL | Timestamps |

*Row-Level Security Policy:*
```sql
ALTER TABLE laboratory_resources ENABLE ROW LEVEL SECURITY;
ALTER TABLE laboratory_resources FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation_laboratory_resources ON laboratory_resources
FOR ALL
TO PUBLIC
USING (laboratory_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid)
WITH CHECK (laboratory_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid);
```
