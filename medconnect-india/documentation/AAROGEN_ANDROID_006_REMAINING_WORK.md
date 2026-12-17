# ANDROID-006 | Remaining work

The following gates remain independent of isolated software verification. Do not enable real notifications, release signing, production medical services or Play publication as part of this milestone.

| Status | Decision and evidence needed |
|---|---|
| BLOCKED | Approve Firebase project, Android package registration, data processor terms, server credentials, Flutter SDK wiring, current-contact resolution, token stream and authorized test devices. Verify actual background, terminated and foreground push, receipt and failure handling. |
| BLOCKED | Approve SMS and SMTP credentials, senders, routing, recipients, opt-outs and receipt protocols. Exercise real delivery, duplicate reconciliation and bounce handling. |
| NOT EXECUTED | Physical Android acceptance. Cover system prompt success and lockout, credential fallback, changed enrollment, API 33+ runtime permission, notification channels, settings, verified taps, offline transitions, token rotation, account switch, secure logout, accessibility and OEM behavior. |
| PARTIAL | English/Hindi widget coverage and emulator workspaces. Expand TalkBack and keyboard review, text scaling on more phones, rare event-specific UI tests and production-like load tests. No approved support ticket endpoint, contact directory, verified App Link domain or store rollout. |
| BLOCKED | Independent security assessment, hosted security scanners, production MFA, Redis, TLS, SPKI rotation, mobile integrity, controlled release signing and store approval. Verify revocation when an offline device returns. |
| BLOCKED | Managed KMS with rotation and disaster recovery, private objects, live malware scanning, backup/restore rehearsal, retention/deletion schedule, audit controls and privacy/legal review. |
| BLOCKED | Approved laboratory SOPs and QC values, amendment and recall governance, licensed diagnosis catalog where applicable, professional escalation, clinical validation and explicit production release approval. |

## Recommended next milestone

**ANDROID-007 — Android performance optimization and physical-device acceptance.** Begin with reproducible profile builds on authorized devices. Measure startup, frame latency, memory, PDF handling, app size, request counts, background work and battery use. Recheck every security boundary when optimizing. Run the hardware matrix and isolate provider validation behind approved test infrastructure. This is a recommendation only. ANDROID-007 has not started.
