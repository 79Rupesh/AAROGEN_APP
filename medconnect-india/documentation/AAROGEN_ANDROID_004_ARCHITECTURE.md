# ANDROID-004 | Native doctor workspace

The existing Android package is com.aarogen.health. Flutter Material, SessionController, the protected workspace selector, ApiClient, secure refresh storage and the existing theme are shared with the patient app. FastAPI remains the clinical writer. The NestJS compatibility service has no new writes.

| File under apps/android/lib | Responsibility |
| --- | --- |
| app/app.dart | Select DoctorWorkspace only from the current server workspaces. Resume revalidates the session. |
| main.dart, app/integrity_policy.dart, app/pinned_http_client.dart | Explicit origin configuration, strict TLS and current plus backup SPKI checks in strict environments. |
| app/doctor_strings.dart, app/strings.dart | English and Hindi display text. Server names and identifiers retain their original values. |
| features/doctor/doctor_workspace.dart | Session gate, navigation, short-lived screen state, cleanup, consent revalidation and expiry timers. |
| features/doctor/doctor_repository.dart | Guarded API access, typed resource identifiers, per-session cancellation and grant selection. |
| features/doctor/access_panels.dart | MFA, profile, sessions, consent, dashboard, vault and patient selection. |
| features/doctor/clinical_panels.dart | Timeline, review, unsigned record capture and laboratory workflow. |
| features/doctor/doctor_vault.dart | Encrypted envelope persistence, proof of key ownership and in-memory unlocking. |
| features/patient/report_crypto.dart, features/patient/private_pdf.dart | Shared cryptographic primitives and private Android rendering. |

The app keeps protected pages within the current workspace. No deep link grants permissions. Losing the session or workspace removes its subtree and cancels outstanding operations. The active patient is always selected from an authenticated grant. No offline record cache or queued clinical mutations are enabled.

The sandbox application factory backend/app/booking/app.py requires the testing environment. It mounts the same doctor handlers against the disposable database, including clinical entries, consent decisions and session checks. Production FastAPI never mounts the sandbox router. No new migration or parallel key protocol is introduced by ANDROID-004.
