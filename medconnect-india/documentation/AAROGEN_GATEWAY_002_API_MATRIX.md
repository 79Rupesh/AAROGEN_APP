# AAROGEN GATEWAY 002 API MATRIX

13 December 2026 · TEST ONLY · Production BLOCKED

## O · Contracts and migration

Only the isolated FastAPI application in `backend/app/booking/app.py` mounts these routes. Prefix all suffixes with `/api/v1/lab-booking/labs/{lab}/branches/{site}`. The application injects the restricted runtime database role. Browser requests retain normal anti-CSRF handling, desktop staff use the authenticated session, and the machine uses only the signed frame contract.

| Method and suffix | Authorization | Result |
| --- | --- | --- |
| POST /gateway/register | MFA owner, D7, DRAFT, current branch binding | 201 machine ID and credential ID |
| POST /gateway/{machine}/rotate | Same grants and current registration | New public key, expiry and credential ID |
| POST /gateway/{machine}/revoke | Same human grants with reason | Revoked |
| POST /gateway/{machine}/mappings | Same grants | 201 exact catalog and unit version |
| POST /gateway/{machine}/mappings/{external}/{version}/approve | Current independent APPROVE | Version approved |
| POST /gateway/{machine}/frames | X-G2-Credential, X-G2-Time and X-G2-Proof | Signed 200 STAGED, QUARANTINED or DUPLICATE |
| GET /gateway | Owner, assigned VOID or WORKLIST plus OPERATE | Branch machines, mappings, quarantine metadata |
| POST /gateway/quarantine/{ident}/dismiss | Scoped APPROVE, required reason | Dismissed with evidence preserved |
| GET /gateway/worklist | OPERATE and named processing handoff | Assigned observations and QC state |
| POST /gateway/worklist/{result}/enter | Same plus current mapping, empty result and active binding | Existing bench entry only |
| POST /bench/{barcode}/receive, /result, /review | Existing technician permissions and sample checks | Original receipt, entry and QC-aware review |
| POST /print/request/{booking} | PAY on exact booking or current SIGN and current report for order UUID | 201 virtual proof, reference-bound digest and job |
| POST /print/{job}/{action} | Same current actor/session, submit or cancel | Checked virtual state |
| GET /bookings/{booking}/workflow | Original scoped workflow | Adds receipt_ids for print selection |

Foreign keys, unique constraints, immutable source fields, transaction advisory locks and six FORCE RLS tables live in `backend/alembic/versions/0029_gateway_002.py`. The previous revision remains 0028_android_006. The gateway-specific runner verifies upgrade, empty downgrade and re-upgrade. Downgrading populated evidence is intentionally refused. No migration was applied to existing user data. Unauthenticated, inactive, cross-scope, malformed, over-limit and conflicting operations return controlled denial or quarantine. A duplicate delivery never implies clinical approval.
