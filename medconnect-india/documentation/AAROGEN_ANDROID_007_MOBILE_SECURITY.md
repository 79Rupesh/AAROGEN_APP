# ANDROID-007 | Security evidence

This is a first-party verification using synthetic accounts. No commercial or clinical activation. See TEST_REPORT and SECURITY_SCAN_REPORT for test scopes, paths and scanner constraints.

| Control | Status | Evidence and limits |
|---|---|---|
| JWT, refresh, revocation | IMPLEMENTED AND VERIFIED | Isolated AUTH-004 and ANDROID-002 plus Dart concurrent 401 and session tests. Release Redis and operations remain open. |
| MFA and authorization | IMPLEMENTED AND VERIFIED | Branch review, six staff widget scenarios, role denial, live MFA and clinical suites. Mobile does not sign or release lab reports. |
| Consent, isolation, encryption | IMPLEMENTED AND VERIFIED | Isolated scope tests, negative recipient, signature, version, ciphertext and signer tests. Actual provider controls and independent review remain open. |
| Refresh token storage | PARTIAL | Flutter secure storage with origin and environment binding. Access state invalidation tested. No hardware-backed storage certification. |
| Keystore, biometrics and credential | PARTIAL | See BIOMETRIC_ACCEPTANCE for marker invalidation and device limits. |
| TLS and pinning | IMPLEMENTED AND VERIFIED | Local real handshakes, scope in TLS_PINNING_TESTS. Deployment blocked. |
| Signature and root risk | PARTIAL | Non-debug local certificate binding plus native indicators. Play attestation missing. |
| Backup and device transfer | CONFIGURATION ONLY | allowBackup=false and sharedpref, file, database and root exclusions for cloud and transfer. Real restore not exercised. |
| Screens, clipboard, recents | IMPLEMENTED BUT NOT VERIFIED | MainActivity.kt sets FLAG_SECURE. No OEM capture, clipboard history or TalkBack privacy certification. |
| Inbox routing and notifications | IMPLEMENTED AND VERIFIED | Non-exported InboxEntryActivity, authorized lookup, unsupported destinations rejected, read state, lease, revocation, account changes and 410 tests. No real push delivery. |
| Viewer cleanup | PARTIAL | Late callback, replaced document, lifecycle and disposal assertions. Managed memory, GPU copies and OS page retention remain outside the guarantee. |
| Logging and local files | PARTIAL | No credentials in new timing labels. Marker scans are only a limited check. Historical logs, crash collection, private databases, downloads and manufacturer caches need separate review. |

The public version endpoint helps clients show maintenance state. A server must enforce any required minimum independently. Restricted booking and PHR origins stay confined to development. Existing encryption, clinical checks, TOTP, consent, rollback and audit boundaries are unchanged. Keep unattended diagnostics free of real data.
