# AAROGEN SANDBOX ROUTING SECURITY

14 December 2026 · TEST ONLY · Production BLOCKED

## Route ownership

`backend/app/main.py` and `backend/app/api/v1/router.py` remain independent of the integration app. Only `app.integration:create_app` constructs the isolated service. It validates the explicit profile, credential isolation, database, runtime role, schema revision, PHR and notification metadata before serving requests. It uses one SQLAlchemy session factory with the existing service-specific dependency overrides and transaction-local actor, patient and tenant contexts.

| Path and method | Owner on the test edge | Restriction |
| --- | --- | --- |
| GET /api/v1/health and /api/v1/ready | Integration root using api/v1/health.py | DB probe and Redis probe when configured |
| POST /api/v1/auth/login, /refresh, /logout and MFA routes | Booking application using api/v1/auth.py | Single cookie or bearer login surface, Secure cookie flag, original CSRF, MFA and session validation |
| /api/v1/lab-booking/* | booking/app.py and scoped booking routers | Assignment, branch, workstation, QC and consent. Gateway proofs authorize frames only |
| /api/v1/lab-booking/sandbox/laboratories/* | booking/staff.py install_staff | Only four named branch mutations from the existing adapter. No general branch mount here |
| /api/v1/patients/me/reports and /api/v1/patients/reports/{report_id}/encrypted | booking/app.py | Version and visibility-aware patient access |
| /api/v1/doctors/*, /api/v1/consent*, /api/v1/appointments/* | Explicit booking aliases and clinical routers | Existing actor, doctor and grant boundaries. No automatic fallback to general diagnostic APIs |
| /phr/patients/* | phr/app.py | Separate PHR audit and consent. No managed Vault instance injected. Protected document operations needing it remain unavailable |
| /sandbox/laboratories/* | branch_sandbox/app.py | Independent membership, RLS and denial logging |
| GET /nest-health | Nginx local-only alias to Nest /api/v1/health | Authorization and cookies stripped. Compose NAT clients may receive 403. Internal healthcheck uses loopback |
| Remaining web pages | Port 18443 Vite or 18444 Next | No automatic switch between portal implementations. Unrecognized service prefixes fail |
| Root /lab-booking, /docs, /openapi.json, /internal/worker and API-prefixed PHR/branch aliases | No public owner | HTTP 404 confirmed for sampled wrong paths |

`tests/integration_fix.py` checks production-route and OpenAPI segments recursively and refuses an unconfigured integration factory. The Nginx smoke sends actual HTTP requests through the mounted dispatcher, including protected root-level and prefixed paths. The booking app shares identity, consent, versioning and notifications. The full production API is deliberately not reachable as a fallback from this test edge. No external grant or automatic release is implied.
