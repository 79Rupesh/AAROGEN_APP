# MedConnect India — Patient Consent Workflow

**Date:** 2026-11-25  
**Scope:** Explicit Patient Consent Lifecycle (`PENDING` -> `ACTIVE` / `REJECTED` -> `REVOKED` / `EXPIRED`)  

---

## 1. Consent API Endpoints

| Method & Endpoint | Authorized Caller | Purpose & Security Controls |
|:---|:---|:---|
| `GET /api/v1/consent/me` | Verified Patient (`global_patient_id`) | Lists all pending, active, rejected, revoked, and expired consent grants with doctor verification status (`is_doctor_verified`), disclosing lab, scope, purpose, and expiry (`Cache-Control: no-store`). |
| `GET /api/v1/consent/me/history` | Verified Patient | Returns auditable consent & doctor report access events from `audit_events` (`Cache-Control: no-store`). |
| `POST /api/v1/consent/{id}/approve` | Verified Patient ONLY | Activates a `PENDING` non-expired grant (`ACTIVE`). Explicitly blocks requesting doctors from approving their own request (`403`). |
| `POST /api/v1/consent/{id}/reject` | Verified Patient ONLY | Marks a `PENDING` grant as `REJECTED` with timestamp and audit event. |
| `POST /api/v1/consent/{id}/revoke` | Verified Patient, Disclosing/Requesting Lab, or Platform Admin | Immediately revokes an active grant (`REVOKED`), blocking all future report access. |

---

## 2. Permission Rules & Privacy Guarantees

- **Zero Shared-Phone Assumption:** A doctor and patient sharing a phone number or identifier never grants access; only an explicit `ConsentGrant` bound to `global_patient_id` and `requesting_doctor_user_id` authorizes access.
- **No-Store Caching:** All patient consent and encrypted report endpoints set `Cache-Control: no-store`.
- **Revocation Boundary:** Revoking consent blocks all future authorized API access immediately, but cannot retrieve copies already downloaded by a previously authorized recipient.
