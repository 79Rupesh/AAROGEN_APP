# AUTH-003 browser vault compatibility

Both services return two nullable fields on the authenticated `GET /api/v1/auth/me`. These fields let the browser recognize an existing encrypted envelope before assigning it to the signed-in account.

| Field | Source and selection |
| --- | --- |
| `patient_public_key` | X25519 public encryption key for the account's linked `global_patient_id`. Lookup uses the authenticated account UUID relationship. |
| `doctor_public_key` | X25519 public encryption key from the latest active, unrevoked registration for that doctor's user UUID. An account also linked to a patient can receive both keys. |

Each value represents exactly 32 bytes. Standard padded Base64, its unpadded historical spelling and surrounding whitespace are accepted. The profile trims surrounding whitespace and preserves the validated padding style for cached clients that compare strings. New patient enrollment writes canonical padded Base64. Missing, malformed, noncanonical or all-zero values yield null without preventing sign-in. A missing current doctor registration yields null even when a historical row exists. The profile contains no report signing field. Ed25519 signer metadata belongs to the authorized report bundle.

Nest reads the metadata after account and live-session validation inside the same read-only transaction. The lab authorization reader does not load vault metadata. FastAPI keeps its v1 field names and valid current values. Apply the additional restricted reader grants before deploying the profile implementation. No backfill or catalog migration is required. [Grant script](../backend-nest/prisma/auth-reader-grants.sql).

## Returning users and recovery

- For a matching legacy v1 envelope, the browser compares public key bytes, preserves the encrypted contents, and adopts it into an empty owner-specific slot. A different user or missing metadata leaves the unscoped envelope in place. Unlock derives the public key from the decrypted private bytes and checks it against the envelope.
- When the current patient key exists but the device lacks an envelope, the portal offers encrypted-backup restoration. A successful passphrase unlock is required before saving the matching backup. An explicitly imported historical backup can decrypt an older report in memory. The current registration and any different saved envelope are preserved. Test-only report generation refuses to replace an enrolled key.
- Doctor enrollment stages an encrypted candidate on the device before submitting proof of possession. The confirmed registration promotes the matching candidate and preserves the previous encrypted envelope. A subsequent authenticated profile read reconciles an accepted rotation if its HTTP response was lost. Historical doctor capsules stay inactive until the patient re-shares for the current doctor key under an effective consent.
- Patient/doctor envelope secrets and passphrases stay within the existing local cryptographic workflow. Authentication, Health ID recovery and registration of a new key cannot reconstruct an unavailable old private key.

## Reproduction

| Changed files | Responsibility |
| --- | --- |
| `backend-nest/src/auth/profile.ts`, `src/auth/session.ts`, `prisma/auth-reader-grants.sql` | Owner-bound read, response contract and column privileges. |
| `backend/app/core/public_keys.py`, `app/schemas/auth.py`, `app/api/v1/auth.py`, `app/api/v1/patients.py` | Validate public metadata and patient registration, and preserve enrolled keys during synthetic report generation. |
| `frontend/src/lib/crypto.ts`, `src/lib/keystore.ts`, `PatientVaultPanel.tsx`, `DoctorVaultPanel.tsx` | Legacy adoption, derived-key identity check, backup recovery and recoverable doctor rotation. |
| `frontend/e2e/auth-vault-compatibility.spec.ts`, `backend/tests/test_doctor_key_rewrapping.py`, `backend-nest/test/auth.test.mjs`, `backend-nest/test/run_parity.py` | Browser, profile, encrypted report, branch proposal and infrastructure regressions. |
| `documentation/AAROGEN_*.md` | AUTH-003 audit and implementation, session security, tenant authorization, test report, changelog, remaining work, phase status, deployment guide, API map and AUTH-002 supersession note. |

From `frontend/`, install the locked dependencies and build with `npm run build`. Install the Playwright Chromium binary matching the lockfile. From `backend-nest/`, run `python test/run_parity.py --browser` with the backend Python requirements, Node dependencies and PostgreSQL server utilities available. Set `PG_BINDIR` if needed. The runner provisions a new database cluster and temporarily starts all three services on loopback. Playwright forwards requests to the real test services. Tests deliberately omit signer metadata in one response and interrupt one committed doctor enrollment response to exercise error handling.

Production routing and key custody are separate deployment decisions. See the [audit](AAROGEN_AUTH_003_VAULT_COMPATIBILITY_AUDIT.md), [test results](AAROGEN_TEST_REPORT.md), and [branch proposal](AAROGEN_TENANT_AUTHORIZATION.md).
