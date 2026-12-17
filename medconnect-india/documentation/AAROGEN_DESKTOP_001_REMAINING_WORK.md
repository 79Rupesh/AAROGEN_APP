# Remaining work and release gates

| Status | Scope |
|---|---|
| VERIFIED | Stable Windows x64 toolchain, compiler and SDK link, web and Rust build, targeted automated checks, local per-user NSIS installation, installed launch and uninstall, checksums |
| VERIFIED WITH LIMITATIONS | TEST ONLY FastAPI integration and six role views on the disposable server. Final installed and standalone runs passed. Debug measurements only |
| PARTIAL | Live acceptance of every role detail with nonempty worklists, Hindi coverage of backend status strings, preferences delivery, independent security assessment, Android startup stability |
| NOT EXECUTED | Physical Android device, real analyzers, barcode hardware, printers, production desktop environment, MSI and public distribution |
| BLOCKED | Clinical signing, release and production rollout |

Before release, resolve and verify Android focus ANRs on comparable hardware. Complete signed build testing, approved HTTPS and pin rotation, secure session and policy enforcement in production-like environments, independent security testing and approved offline scanners. Require production MFA and Redis, mobile integrity attestation, approved FCM/SMS/SMTP, KMS and private storage, live malware controls, backup and restore tests, signed workstation enrollment, signed update infrastructure, Authenticode, real hardware and vendor validation, approved SOPs and clinical controls, privacy, professional and legal review, and explicit authorization. No clinical defaults or signing credentials were added.

Next proposed milestone DESKTOP-002 should prioritize a populated, role-by-role synthetic acceptance matrix, explicit handoff history if an approved contract exists, and reception and laboratory operations under the same server gates. Keep GATEWAY-002 and clinical signing separate. Neither has started.
