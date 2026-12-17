# ANDROID-006 | Authorization review

All five tables in `mobile_notice` have FORCE RLS. Only private, schema-qualified functions operate across recipients. Their search path is pg_catalog. Execution is revoked from PUBLIC. The application role can use the actor and read predicates but has no direct outbox or attempt grants. The isolated worker receives three explicit function grants. A migration owner remains privileged and must be controlled separately.

| Threat | Controls and validation |
|---|---|
| Stolen or guessed reference | Active actor and unrevoked session, workspace, owner, scope and current permission on every read and mark. Mixed-authority updates roll back. See test_scopes_and_read. |
| Old doctor access | Verified Doctor, assurance on inbox, matching current lab, patient, requesting doctor, grant ID, expiry and scope for report notices. Protected destination still checks the record. General revocation notice remains visible. |
| Wrong lab, branch or role | Lab-scoped owner tenure, current staff membership, verified site, branch role or unexpired professional term. Technical and professional notices require the named accepted order handoff. Collection requires the current worker. No assignment means no notice. |
| Cross-account device token | UUID installation and unique token digest. Encrypted token bound by AES-GCM associated data to owner, session and installation. The isolated encryption key uses a separate HMAC context. Production requires managed key versions, rotation and recovery. |
| Stale or stolen session | Logout/revocation removes devices. Expiry prevents dispatch. Flutter discards stale results after logout or account change. Offline sign-out may leave a server session valid until revocation/expiry. No live delivery is enabled. |
| Duplicate or fake delivery | Unique business key and channel constraint, leases, replay checks, expiry, retry ceiling, no public callback or real provider credentials. |
| Privilege escalation | No signing or verification action in notification routes. Existing TOTP, document encryption, signature, PDF checks and workstation controls still apply. |

Tests use synthetic fixtures only. Application requests run as medconnect_app_user and delivery as aarogen_notification_worker. Administrative fixture access creates data and inspects invariants. No external threat assessment, live pinned endpoint test or production deployment. Test coverage is listed in AAROGEN_ANDROID_006_TEST_REPORT.md.
