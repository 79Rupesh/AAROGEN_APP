# ANDROID-005 | Security gate

The earlier security work includes credential hashing and rehash in backend/app/core/security.py and backend/app/services/auth_service.py, live token and session checks under backend/app/api/deps.py, MFA routes under api/v1/auth.py, and rate limits in core/rate_limit.py. Regression results are listed separately. Managed Redis infrastructure, real provider delivery, production TLS material and CI status require external evidence.

## Controls exercised or preserved

- The LAB-002 actor checks the live account and session. Staff requests also require current membership and server-recorded MFA for the same session. A verified factor is a baseline requirement. Privileged operations retain the separate D7 password proof, valid for at most 300 seconds. A doctor factor does not attest a workstation. Branch access decisions use current actor, session and transaction-local tenant settings. Mutations retain advisory and row locks.
- Ordinary patients use their own booking permissions. The doctor order paths retain their own grant and factor dependencies. No controlled operation relies on a local role string.
- Branch, sample, quality and clinical queries keep their restricted PostgreSQL runtime. Fixture creation and the independent simulated workstation issuer are separate from tested HTTP requests. The normal release server does not mount the booking or branch testing factories.
- Existing Android session storage, FLAG_SECURE, backup exclusions, protected private PDF renderer and pre-transmission SPKI checks are retained. Debug uses explicit local HTTP. Production pins are not configured. R8, hardware-backed storage and live device attestation require independent release testing.
- Clinical access requires explicit patient authority. A health card is an identifier. Address visibility is assigned and time-limited. Encrypted laboratory release still depends on professional credential validity, a current named case, on-site workstation evidence, QC and signature validation.
- MFA setup displays secrets only to the enrolling user. No staff credentials are embedded in the build. Device tests use disposable inputs through a private app mailbox. Diagnostic reports omit private inputs, individual results and keys. Browser mutations retain CSRF validation.
- Audit coverage includes existing authentication, clinical, billing, custody and release events plus LAB_STAFF_ACCESS_DENIED, LAB_WORKSPACES_VIEWED, LAB_OPERATIONS_VIEWED, LAB_REVIEW_TASKS_VIEWED and LAB_CARD_RESOLUTION_DENIED. No claim of externally immutable audit storage is made.

The evidence is scoped to the isolated environment. Independent assessment, privileged access acceptance, physical devices and production controls are outstanding.


## Security evidence from this run

The Flutter regression included security_001_fix_pinning_test.dart with real TLS connections, security_001_integrity_test.dart with production debug and missing-pin rejection, concurrent 401 refresh, revoked refresh, secure deletion retry, expired grants and workspace changes. The local trust test verifies the pinning implementation for its test certificate. No production certificate or deployed endpoint was used. Staff MFA supplements the case, role and D7 checks. On the device, the restricted caller failed before MFA, after losing authority or outside the permitted site.

Both .github/workflows/security.yml in the project and the parent repository workflow were inspected. The configured jobs reference Bandit, pip-audit, dependency checks, export verification and Gitleaks. A successful hosted run for this checkout is unverified. Local bandit, pip-audit, gitleaks and gh executables were unavailable. No external source upload, remote CI dispatch or production credentials were used. Source path exclusion and limited local signature checks do not substitute for those scans. The physical hardware security policy, real Redis failover and deployment trust chain remain open.
