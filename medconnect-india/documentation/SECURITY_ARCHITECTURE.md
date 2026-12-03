# MedConnect India — Security Architecture

## 1. Authentication Security
- **Argon2id Password Hashing:** `time_cost=2`, `memory_cost=65536` (64 MB RAM per hash), `parallelism=4`.
- **Brute-Force Lockout:** Automatically locks accounts after 5 consecutive failed login attempts for 15 minutes.
- **Constant-Time Verification on Non-Existent Users:** Prevents timing side-channel attacks for username enumeration.
- **Short-Lived Access Tokens:** Signed JWT tokens expiring in 15 minutes.
- **Rotating Refresh Tokens:** 48-byte cryptographically secure random tokens. When refreshed, the old token is marked revoked and a new token is generated within the same `token_family`.
- **Replay Attack / Token Reuse Detection:** If an already-revoked refresh token is presented, the system detects a potential token theft and revokes **all** active tokens in that `token_family`.

## 2. Multi-Tenant Row-Level Security (RLS)
- Forced at the PostgreSQL kernel level (`FORCE ROW LEVEL SECURITY`).
- Application connects strictly as `medconnect_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`).
- Context injection: `SELECT set_config('app.current_tenant_id', :tenant_id, true)` binds the tenant ID strictly to the active transaction (`is_local=true`), automatically resetting when the transaction commits or aborts.
- Fail-Closed: When no tenant context is set, `NULLIF('', '')` evaluates to `NULL`, returning 0 rows.

## 3. Role-Based Access Control (RBAC) Permission Matrix

| Role | Manage Members | View Resources | Manage Resources | Enter Results | Verify Results | Manage Patients |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **PLATFORM_ADMIN** | Yes (Global) | - | - | - | - | - |
| **LAB_ADMIN** | **Yes** | **Yes** | **Yes** | **Yes** | No | **Yes** |
| **PATHOLOGIST** | No | **Yes** | **Yes** | **Yes** | **Yes** | No |
| **TECHNICIAN** | No | **Yes** | No | **Yes** | No | **Yes** |
| **RECEPTIONIST** | No | **Yes** | No | No | No | **Yes** |

## 4. Audit Trail & Log Sanitization
- Every security-sensitive action (`LOGIN_SUCCESS`, `LOGIN_FAILED`, `LOGOUT`, `ROLE_CHANGED`, `AUTHZ_CROSS_TENANT_BLOCKED`) creates an immutable record in `audit_events`.
- Automated regex filters scrub passwords, bearer tokens, Aadhaar numbers, phone digits, and emails from all stdout logs.
