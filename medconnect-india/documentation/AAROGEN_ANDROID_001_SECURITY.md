# AAROGEN ANDROID-001 security

| Control | Implementation |
| --- | --- |
| Credentials at rest | Refresh token only in Android-backed `flutter_secure_storage`, keyed by environment and origin. Access/password in memory. Android backups and device transfer are disabled or explicitly excluded for storage. |
| Transport | Default trust validation, HTTPS for release, localhost and emulator host mappings in debug only, no redirect following, no raw input or response body in API errors. |
| Authorization | Bootstrap and resume from `/auth/me`; active server memberships only. Existing FastAPI session, consent, branch and RLS enforcement remain authoritative. |
| Sensitive UI | Android `FLAG_SECURE` on the main activity. Profile and medical summary state are tied to the active session, with cancellation/invalidation on context changes. |
| Data footprint | No persistent medical cache, PDF file, key material, clinical offline write queue, notification channel or analytics SDK. |
| Permissions | Internet for API and legal website links. Camera, location, biometrics, push and file-access permissions are deferred. |
| Clinical cryptography | Existing X25519, AES-GCM, Ed25519 and SHA-256 contracts untouched. Native implementation and cross-client evidence are ANDROID-006. |

Remaining review includes independent Android device acceptance, backup/restore behavior on managed devices, offline remote revocation expectations, release key custody and approved environment origins. Offline access never substitutes for live clinical authorization. Use synthetic data in local or isolated sandbox.

