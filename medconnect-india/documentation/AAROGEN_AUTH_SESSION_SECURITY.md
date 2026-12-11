# AAROGEN session security

## AUTH-003 authenticated vault metadata

Only the verified self profile projects public vault metadata. Session expiry, account deactivation and revocation are checked before lookup. A caller cannot supply a patient, doctor or key identifier for this operation. Only the linked patient key and the signed-in doctor's current active key are eligible. The Nest database role has column-level access to the two public values and the columns needed to identify their owners and status. It has no grant on device envelopes, recovery capsules, key challenges, private keys or report ciphertext. The audit continues to log only the existing allowlisted metadata. [Vault contract and recovery](AAROGEN_AUTH_003_IMPLEMENTATION.md).

## Session validation

FastAPI signs a 15-minute access JWT for an existing account and server session. Browser login sets the HttpOnly access cookie. Native login can return a bearer token. The Nest guard accepts either transport and reads the existing records on each request.

1. An explicit Authorization header takes precedence. A malformed header fails closed even when a valid cookie is present. Cookie-authenticated unsafe methods require matching `csrf_token` and `X-CSRF-Token` values. The profile GET is read-only.
2. JOSE verifies the signature against the configured HS256 key, enforces expiry and optional not-before, and requires an integer issued-at time in the past or present. The access type and both UUID claims are required. The current issuer signs neither issuer nor audience claims. Nest rejects both unexpected claims. Algorithm or issuer changes require coordinated updates. Configure the same strong `SECRET_KEY`, `ALGORITHM` and `ENVIRONMENT` in both services.
3. A read-only transaction obtains the account and a session linked by user UUID, session UUID, future expiry and active revocation state. The service rechecks access expiry after acquiring the connection. The reader sets and verifies its PostgreSQL time zone as UTC so the Prisma adapter receives an unambiguous timestamp even when the database default is Asia/Kolkata. Account deactivation yields 403. A missing user or invalid session yields 401. A password-login lock leaves an otherwise live session usable.
4. FastAPI rotates refresh tokens and revokes sessions on logout, session termination or refresh reuse. Each subsequent Nest request takes a fresh database snapshot. There is no authorization cache between requests. An operation already in progress uses the snapshot taken at the start of its transaction.

Nest sets no authentication cookies and stores no client credentials. Auth responses use `Cache-Control: no-store`, vary by Authorization and Cookie, and carry nosniff and no-referrer headers. The server exposes no cross-origin credential policy. Its process-local limiter permits 120 auth requests per minute per direct network peer. A reverse proxy appears as one peer and must be accounted for before routing browser traffic.

Structured `AUTH_ACCESS` and `AUTH_DENIED` events go to stdout/stderr. Fields are event ID, action, HTTP status and, once the session is confirmed, the account UUID. Request headers, credential values and profile data are excluded. Rate-limited requests end in middleware before the session audit. Durable collection and retention require an operations configuration.

HS256 uses a shared secret, so deployment access to the verifier's secret also confers signing capability. The service exposes only the verification path. A key rotation or a future asymmetric issuer needs coordinated client/session validation. The dedicated database role and its column grants are documented in the [deployment guide](AAROGEN_DEPLOYMENT_GUIDE.md).
