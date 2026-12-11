# AAROGEN BRANCH-003 — API Matrix

All endpoints are served under the isolated `create_branch_sandbox_app()` factory (`/sandbox/laboratories/{lab_id}/...`).

## New Endpoints Added in `BRANCH-003`

| Method | URL | Auth / Permission | Audit / Error Behavior |
| --- | --- | --- | --- |
| `GET` | `/sandbox/laboratories/{lab_id}/branches` | Verified owner/reviewer (all) or active member (assigned only) | `403` cross-lab or forged `x-sandbox-*` |
| `GET` | `/sandbox/laboratories/{lab_id}/branches/assigned` | Active lab member | Returns only active `SandboxBranchMembership` / `SandboxPathologistAssignment` branches |
| `PATCH` | `/sandbox/laboratories/{lab_id}/branches/{branch_id}` | Verified owner or `BRANCH_ADMIN` with `BRANCH_PROFILE` mandate + 5m step-up | Atomic `BRANCH_UPDATED` audit; `409` on revision conflict |
| `POST` | `/sandbox/laboratories/{lab_id}/branches/{branch_id}/verify-site` | Verified owner + 5m step-up | Sets `site_verified=True`, atomic `BRANCH_SITE_VERIFIED` audit |
| `POST` | `/sandbox/laboratories/{lab_id}/branches/{branch_id}/deactivate` | Verified owner + 5m step-up | Sets `status='DEACTIVATED'`, atomic `BRANCH_DEACTIVATED` audit; `409` if already deactivated |
| `GET` | `/sandbox/laboratories/{lab_id}/branches/{branch_id}/audit-history` | Verified owner or assigned `BRANCH_ADMIN` (`VOID`) | Returns newest-first `SandboxAuditEvent` rows for `(lab_id, branch_id)` |
| `POST` | `/sandbox/laboratories/{lab_id}/branches/{branch_id}/pathologist-assignments/{assignment_id}/revoke` | Verified owner + 5m step-up | Sets `revoked_at`, atomic `PATHOLOGIST_ASSIGNMENT_REVOKED` audit |
| `GET` | `/sandbox/laboratories/{lab_id}/branches/{branch_id}/handoffs` | Verified owner or assigned branch staff/pathologist (`WORKLIST`) | Lists incoming/outgoing `SandboxWorkHandoff` rows |
| `POST` | `/sandbox/laboratories/{lab_id}/legacy-attributions/{record_origin_id}/resolve` | Verified owner or `RECORDS_REVIEWER` + 5m step-up | Preserves `LEGACY_UNASSIGNED` on conflict or `<2` sources/reviewers; `ASSIGNED` only when verified |

*(Plus all 21 existing `BRANCH-002` endpoints: `owner-claims`, `branches` POST, `activate`, `admin-mandates`, `staff-assignments`, `staff-assignments/{id}/revoke`, `pathologist-assignments`, `invoices/{id}/void`, `invoices/{id}/refund`, `invoices/{id}/payments`, `ownership-reviews/{id}/decisions`, `operations/summary`, `ownership-transfers`, `ownership-transfers/{id}/decisions`, `worklist`, `signing-keys/enroll`, `signing-keys/{id}/revoke`, `cases/sign`, `work-handoffs`, `work-handoffs/{id}/acknowledge`, `access/{operation}`.)*
