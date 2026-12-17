# ANDROID-004 security gate

Before implementation the gate was **PARTIAL**. FastAPI get_current_user checks JWT, subject, live session ownership, expiry, revocation and active user. Cookie mutations require CSRF. The refresh family rotates and detects reuse. MFA enrollment, activation, recovery and verification exist at revision 0025. Their success responses alone supplied no session-specific proof for doctor requests. The Android startup path constructed http.Client directly and the existing pin checker inspected the certificate after sending the request. The 0019 historical regression database lacks MFA.

Required changes include session-bound MFA at the API, fresh profession and grant checks, verification before sending sensitive HTTPS requests, bounded request rates, protected key material and doctor-specific report binding. Release is blocked pending independent security review, approved pins, integrity attestation, infrastructure, live providers and clinical acceptance. The synthetic test system cannot authorize a production rollout.


## Implemented gate

FastAPI now verifies the factor for the current live session as described in AAROGEN_ANDROID_004_SECURITY.md. Existing MFA functionality alone had left this requirement open. The mobile client is wired to the strict transport policy and checks pins before the first HTTP transmission. The standalone TLS test now fails if a test certificate cannot be created. The real local OpenSSL server test passed. The branch, MFA, recovery replay, key, revoked session and clinical isolation tests use disposable accounts.

Security implementation is VERIFIED WITH LIMITATIONS in isolated testing. Absence of approved production pins, managed infrastructure evidence, independent assessment and physical-device review keeps production blocked. See AAROGEN_ANDROID_004_TEST_REPORT.md for exact regression scope.
