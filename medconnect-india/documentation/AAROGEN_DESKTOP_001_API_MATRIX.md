# Native contract matrix

Paths below use /api/v1. The server is backend/app/booking/app.py create_app, restricted to isolated tests. L means /lab-booking/labs/{lab}, B means L/branches/{site}, M means /lab-booking/mobile. All IDs are checked against server data and/or parsed as UUIDs.

| Interface | Real route and method | Authority |
|---|---|---|
| Sign in, rotate, revoke | POST /auth/login, /auth/refresh, /auth/logout | backend/app/api/v1/auth.py and schemas/auth.py |
| Identity and MFA | GET /auth/me, /auth/mfa/status and POST /auth/mfa/verify | Active session and TOTP or single-use recovery code |
| Recovery | POST /auth/password-reset/request and /auth/password-reset/confirm | Existing delivery policy |
| Directory | GET L/workspaces?offset= | staff.py, active membership, verified MFA and current grants |
| Administration | GET B/operations and B/booking-statistics | OWNER or VOID, profile gate for statistics, separate staff/dispatch grants |
| Catalog | GET B/catalog?day= | Current verified owner branch in UI, published schedule rules |
| Reception | GET B/queue?offset= and B/bookings/{booking}/workflow, POST B/resolve-card | PAY and scoped card validation. No general records |
| Collection | GET B/visits | home.py, assigned collector |
| Bench | GET B/bench | bench.py, assigned PROCESS work only |
| Review | GET B/review-tasks, B/assigned-cases, B/cases/{order}/details | staff.py, release.py, named assignment and existing SIGN checks. Project QC and report metadata only |
| Staff inbox | GET M/inbox, POST M/inbox/read and M/inbox/{notice}/open | mobile.py, workspace, lab, site, ownership, MFA and RLS. Only work destination |
| Preferences | GET and PUT M/preferences | Authenticated user, typed booleans and en/hi |

No desktop endpoint for privileged registration, sample mutation, payment, signing, report export, QC disposition, release or device control. Existing portal permissions and report verification remain intact.
