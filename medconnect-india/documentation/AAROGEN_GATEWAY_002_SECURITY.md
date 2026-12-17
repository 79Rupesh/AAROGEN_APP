# AAROGEN GATEWAY 002 SECURITY

13 December 2026 · TEST ONLY · Production BLOCKED

## U · VERIFIED WITH LIMITATIONS

The review was local and scoped to synthetic software. No assurance of immunity to compromise is implied. No external service received source, package metadata or credentials for a new scan. Independent review and hosted scans remain required.

| Area | Evidence and limitation |
| --- | --- |
| Enrollment and staff separation | D7, MFA, scoped quality grants, distinct Ed25519 machine key and signed acknowledgments. Tests denied wrong role, unauthorized approval, tampered and expired requests, cross-site and cross-tenant access, rotation reuse and revoked credentials. No user JWT is minted for a gateway. |
| Restricted database | Six new FORCE RLS relations. The medconnect_app_user session saw zero frames with no scope or wrong site, then the eight fixture frames with correct scope. Backend authority checks are required in addition to transaction-local settings. The service role and its credentials remain a trust boundary. |
| Analyzer and review | Synthetic serial alone confers no authority. Approved branch binding, current mapping, valid handoff and sample status are required. Revoking the binding disables its associated registration. Staged values require human entry and ordinary QC-aware review. |
| Local storage | Windows user DPAPI scope tested, independent authenticated queue encryption, no raw observation or private signing bytes in tested files, bounded capacity and checked restart. No independent ACL audit, secure erase guarantee, off-host restore exercise or managed KMS. |
| Transport | Fixed loopback origin, Ed25519 request and response, explicit timeouts, no redirects or environment proxy, 4096-byte frame and 8192-byte envelope. HTTPS, mTLS, certificate/pin rotation, external availability and replay under hostile networks were not tested. Only synthetic data may travel over local HTTP. |
| Desktop | Typed IPC, strict CSP, incognito WebView, no arbitrary hardware, file or URL proxy. No native clinical signing. Local test harness attaches to a separate temporary loopback WebView2 diagnostic port and uses a disposable profile. Both builds are unsigned and unsuitable for distribution. |
| Parser and dependencies | No third-party wire parser, serial driver or printer package added. Local Ruff S rules passed for gateway Python, gateway API and virtual printer. Rule checks cannot establish absence of vulnerabilities. |
| Export | Filename and header checks exclude private formats, unknown captures under lab-gateway, keys, databases, spool files and build output. The separate manifest checker checks CRC, required paths, unsafe names, duplicates and common credential formats. Pattern coverage is limited. |

### Component review

The existing environment supplied Python 3.14.6, cryptography 49.0.0 (Apache-2.0 OR BSD-3-Clause), httpx 0.28.1 (BSD-3-Clause), qrcode 8.2 (BSD) and Pillow 12.3.0 (MIT-CMU). The installed metadata also reports BSD-3-Clause for colorama, idna, httpcore and pycparser, MIT for anyio and h11, MIT-0 for cffi and MPL-2.0 for certifi. Nine local Python versions matched the gateway runtime lock. The isolated print dependencies have a separate file. No redistributable third-party wheels are bundled. Use only approved mirrors and hashes for a future distribution.

Reviewed lock metadata showed 413 registry Rust packages with expected registry identifiers and SHA-256 fields and 113 resolved JS packages with npm registry origins and integrity entries. Rust tests and Clippy ran locked and offline. These checks verify metadata shape and local build compatibility. They do not compare to a fresh advisory database. Local cargo-audit, Bandit, pip-audit, Gitleaks, Semgrep and Trivy commands were unavailable. The repository's `.github/workflows/security.yml` defines Python, npm and Gitleaks steps. Its listed npm scopes omit desktop, and gateway and Rust coverage need independent CI review. No workflow or external package audit was triggered. Earlier approval denials were respected.

### Remaining risks

No vendor transport, qualified hardware, approved clinical mapping, production PKI or real spool service was tested. The current dashboard exposes the latest reported counts, without a live connectivity guarantee. The gateway does not have a managed service supervisor. Local users with the same security context and compromised backend service principals remain outside these software tests. Treat malformed or conflicting evidence as a hold. Never turn a quarantine disposition into clinical authorization.
