# AAROGEN Android remaining work

| Milestone | Scope and exit gate |
| --- | --- |
| ANDROID-002 | Complete native authentication, account verification, enrollment and recovery delivery, session management, and backend integration. Validate the approved native contract and multiple legitimate staff contexts using isolated fixtures. |
| ANDROID-003 | Complete Patient App with permanent ID, QR, appointments and bookings, consent and medical history. Prove patient ownership and approved scope in synthetic tests. |
| ANDROID-004 | Complete Doctor App. Verify credentialed access, actions scoped by patient consent and server audit. |
| ANDROID-005 | Complete Laboratory and staff apps, including named branch/collector assignments, test-only QC policies and signed report workflow. Obtain clinical approval separately. |
| ANDROID-006 | Add camera and QR, secure documents, encryption compatibility and notification integration. Verify web/native key interoperability and avoid PHI in notifications. |
| ANDROID-007 | Full-stack security tests and Android device acceptance across supported OS/device classes, accessibility and orientation. |
| ANDROID-008 | Prepare release APK/AAB and authorized signing, with approved package ID, environment configuration, repeatable artifact checks and signing key custody. |
| ANDROID-009 | Production acceptance and authorized Google Play publishing after clinical, privacy, operational and release approvals. |

The next milestone is ANDROID-002. Before starting it, resolve any ANDROID-001 build or smoke-test limits recorded in the [APK report](AAROGEN_ANDROID_001_APK_BUILD.md). Production workflows and sandbox clinical configuration require their own approvals.

