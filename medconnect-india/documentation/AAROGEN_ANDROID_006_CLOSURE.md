# AAROGEN ANDROID-006 | 13 December 2026

**VERIFIED WITH LIMITATIONS** for isolated development. No real notification was sent, no clinical configuration was activated and nothing was published to Google Play.

| Area | Verdict | Evidence boundary |
|---|---|---|
| Software implementation | VERIFIED WITH LIMITATIONS | Isolated migration, FastAPI, Flutter, native bridge and synthetic transport |
| Security verification | VERIFIED WITH LIMITATIONS | Restricted roles, session, consent, staff, encryption and retry tests. Independent assessment and production infrastructure remain open |
| External provider delivery | BLOCKED | No approved Firebase, SMS or SMTP infrastructure or recipients |
| Android emulator acceptance | VERIFIED | API 30 live V1/V2 integration and packaged staff smoke test |
| Physical device | NOT EXECUTED | No authorized physical phone available |
| Production readiness | BLOCKED | Clinical, privacy, operations, hardware, provider and release approvals outstanding |

## A–G. Repository and backend

* **A. Audit** — Began on a shared checkout with 219 status entries. Inspected notification projections, provider code, security posture, version history and migration head. [Audit](AAROGEN_ANDROID_006_AUDIT.md).
* **B. Preservation** — Existing medical writers, staff and Doctor step-up, report verification, encrypted vault, web portals, read-only Nest compatibility, earlier APKs and in-progress work remain in place.
* **C. Architecture** — Store the authorized recipient event and optional outbox jobs in the same transaction as the source action. [Architecture](AAROGEN_ANDROID_006_ARCHITECTURE.md) and [API matrix](AAROGEN_ANDROID_006_API_MATRIX.md).
* **D. Database** — Alembic 0028_android_006 follows 0027_clinical_005. The private mobile_notice schema protects inbox, preference, device, outbox and attempt with FORCE RLS. Empty migration round-trip tested in disposable PostgreSQL.
* **E. Events** — Booking, home visit, appointments, consent, prescriptions, signed report lifecycle, branch activity, low stock, sample, QC, verification and correction work depend on source transitions. [Event matrix](AAROGEN_NOTIFICATION_EVENT_MATRIX.md).
* **F. Recipients** — Queries recheck active accounts, session, tenant, assigned branch, professional authority and Doctor consent. Cross-owner, cross-lab, wrong site, stale grant and revoked staff checks passed. [Authorization](AAROGEN_NOTIFICATION_SECURITY.md).
* **G. Outbox** — Rollback, duplicate suppression, concurrent claims, bounded retry, lost lease, revoked SMS recipient, invalid push token, dead letter and authenticated synthetic callback replay checks passed. [Outbox](AAROGEN_NOTIFICATION_OUTBOX.md).

## H–R. Mobile and security

* **H–I. FCM and push** — The tested port accepts synthetic device token updates. Live SDK, notification tap delivery, provider credentials and production addressing remain disconnected. [FCM boundary](AAROGEN_FCM_INTEGRATION.md).
* **J. SMS and email** — Opt-in jobs use generic messages. OTP/recovery remains separate. No external send, acceptance or delivery claim. [Transport details](AAROGEN_SMS_EMAIL_INTEGRATION.md).
* **K. Center** — All eight authenticated workspace entry points share pagination, unread badge, filters, mark/read-back, settings and localized help.
* **L. Reminders** — Superseded and cancelled appointment reminders closed in the timezone-aware fixture. Booking cancellation suppressed its reminder.
* **M. Report changes** — A release and correction have different events. The original notification returns a history destination. After withdrawal, both Patient and Doctor records showed WITHDRAWN and the original protected document returned 410. Safety escalation remains a laboratory responsibility. [Privacy](AAROGEN_NOTIFICATION_PRIVACY.md).
* **N. App lock** — Secure device-wide preference, system credential, strong biometric option with an enrollment marker, inactivity, resume and sign-out recovery. Native availability and simulated prompts were tested separately. [Limits](AAROGEN_ANDROID_BIOMETRIC_SECURITY.md).
* **O. Links** — Canonical opaque UUID, private entry, role allowlist and server checks. No URL or grant in a notification. [Navigation](AAROGEN_ANDROID_DEEP_LINK_SECURITY.md).
* **P. Network** — One transient read retry, cancellation on scope exit, no automatic network replay of writes, no offline clinical operations. [Offline policy](AAROGEN_ANDROID_OFFLINE_POLICY.md).
* **Q. UI** — Replaced the Patient shortcut, added scoped staff and Doctor access, readable state and time, Hindi/English content, permission explanation, version gates and support guidance. Full accessibility review remains open.
* **R. Remediation** — Removed the unused token-link logging helper, encrypted device tokens, bound them to sessions, separated worker rights and extended archive exclusions.

## S–Z. Execution and handoff

* **S. Backend and web** — ANDROID-006 8, CLINICAL-005 3, LAB-002 10, AUTH-004 177 plus diagnostic, branch 6, VAULT-002 98, CLINICAL-004 1, ANDROID-002 30, Nest 32 and Vite 66 passed. Dedicated runs covered intentionally skipped cases. Vite and Next checks passed.
* **T. Flutter** — Analyzer clean, 71 passed. The two live contracts also passed in a separate run. [Commands, failures and reruns](AAROGEN_ANDROID_006_TEST_REPORT.md).
* **U–V. Devices** — API 30 real-service V1/V2 integration and installed debug checks passed. Physical-device acceptance remains NOT EXECUTED. [E2E report](AAROGEN_ANDROID_006_E2E_REPORT.md).
* **W. APK** — com.aarogen.health 0.8.0+9, 214216197 bytes. SHA-256 `B30B2712DE7A9B93C6678B1DE404294D10DB6747C5EF34ABA4B682135492875D`. [Build record](AAROGEN_ANDROID_006_APK_BUILD.md).
* **X. Source** — The archive workflow checks CRC, 17 required documents, migration SQL, Kotlin, Dart, backend, lockfiles, permitted tracked source and excluded patterns. The matching SHA-256 files are kept outside the archive.
* **Y. Remaining work** — [Blockers](AAROGEN_ANDROID_006_REMAINING_WORK.md) and [checkpoint](AAROGEN_DEVELOPMENT_CHECKPOINT.md). Keep production gated.
* **Z. Recommendation** — ANDROID-007, Android performance optimization and physical-device acceptance. No work on that milestone has started.


## Archive verification record

The clean export contained 1285 files. ZIP CRC passed. Checks found all 17 requested documents, all 604 eligible tracked source paths, and the required new source, migrations and lockfiles. Zero archive entries matched the forbidden paths and signatures checked by the export verification. This is a bounded exclusion check. An independent secret review remains a release gate. The final ZIP and APK checksums are recorded beside the files under apps/android/build/verified.
