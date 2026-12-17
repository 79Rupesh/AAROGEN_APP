# ANDROID-006 | FastAPI contracts

Root `/api/v1/lab-booking/mobile` in the isolated booking factory. See `backend/app/booking/mobile.py` and `apps/android/lib/features/mobile/mobile_repository.dart`. Use existing native bearer sessions, JSON, trusted origins and existing web CSRF checks. No credentials in paths.

| Method and relative path | Input | Result and gate |
|---|---|---|
| GET /inbox | workspace, optional lab, site, category, offset 0..100000 and limit 1..50 | Scoped unread, total and items ordered by due descending then ID. Each item contains id, kind, category, route, due and read. |
| POST /inbox/read | Same scope plus ids and boolean read | 1..50 distinct IDs. Any inaccessible row rolls the batch back. |
| POST /inbox/{notice}/open | Same scope and opaque UUID | Recheck current eligibility, mark read and audit. Returns allowed route and only for patient reports an order ID. |
| GET /preferences | Active actor | Account-scoped opt-ins and language. |
| PUT /preferences | Complete desired booleans push, sms, email, reminders, appointments, booking and operations plus language en or hi | Server returns saved state. Omitted fields use schema defaults. No safety suppression. |
| PUT /devices | installation UUID and token | Same session rotates the encrypted value. Cross-owner or different session conflicts return 409. No token is echoed. |
| DELETE /devices/{installation} | Installation UUID | Idempotent removal in own active session. |
| GET /version | Public metadata only | minimum, latest, maintenance and external_delivery. |

Patient and Doctor have no lab/site selector. Doctor requires verified status and session assurance. OWNER, BRANCH_ADMIN, RECEPTIONIST, PHLEBOTOMIST, TECHNICIAN and PATHOLOGIST require lab, site, factor and matching membership. The owner scope covers their lab. Branch admins use a branch grant on the LAB_ADMIN membership. A guessed UUID cannot change workspace. Wrong scope, stale session and invisible object return denial, never a protected redirect. Refresh on 401 follows the existing session controller. No client-supplied recipient, plaintext report, arbitrary URL or provider status endpoint.
