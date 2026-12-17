# ANDROID-007 | Security scan log

Run locally in medconnect-india. No APK, diagnostic archive or dependency inventory was uploaded for review.

| Tool and scope | Invocation | Result |
|---|---|---|
| Flutter 3.50.2, Dart 3.14.2 | in apps/android, flutter analyze --no-pub | Initial exit 1, missing braces in private_pdf.dart. Corrected and rerun exit 0. |
| Python 3.14.6 and Android Build Tools 36.0.0 | python scripts/android007_apk_review.py apps/android/build/verified/AAROGEN-ANDROID-006-debug.apk apps/android/build/verified/AAROGEN-ANDROID-007-debug.apk | Exit 0. Both archives passed the scoped checks with zero flagged private-signature matches. |
| Android apksigner 36.0.0 | apksigner verify --verbose --print-certs apps/android/build/verified/AAROGEN-ANDROID-007-debug.apk | Exit 0, v2 and local Android Debug identity confirmed. |
| Local lock inventory | same APK review script, inventory() | 86 resolved Dart components, CycloneDX 1.5 JSON at apps/android/build/verified/AAROGEN-ANDROID-007-dart.cdx.json. Partial scope. No Maven, npm or Python inventory or advisory lookup. |
| Source policy | python scripts/test_export_clean_source.py | Exit 0, two tests. |
| npm audit | npm audit against external advisory service | BLOCKED by automatic approval review over external dependency metadata. No successful audit or finding count. |
| Bandit, pip-audit | temporary installation from PyPI requested, no operational scan | BLOCKED by automatic approval review over external dependency metadata. |
| MobSF, Semgrep, Trivy, Gitleaks | no available approved run | NOT EXECUTED. |
| .github/workflows/security.yml | inspected Bandit, pip-audit and Gitleaks steps | Hosted acceptance BLOCKED. No CI result claimed. |

OpenJDK 25 emitted a warning that apksigner uses a restricted System.loadLibrary method through Conscrypt. The warning is retained in the local run log. Check compatibility with future JDKs. The APK script uses aapt dump badging, xmltree and permissions, ZIP CRC, selected file signatures, SHA-256 resource duplicate detection and permission checks. It checks allowBackup, private inbox entry and unexpected fine/coarse location or wide storage. A negative pattern scan cannot detect all credentials, runtime leakage or dependency vulnerabilities. Use the attached SBOM as a limited inventory. Private keys and debug symbols must remain outside the clean export.

## Findings and response

* High impact if distributed. The emulator APK is debuggable, uses a test key and has narrowly scoped HTTP exceptions. Restrict it to authorized development. Block distribution until independently reviewed HTTPS, signing, storage, attestation and supply-chain checks pass.
* Important release gap. A missing signer binding now blocks configured non-debug startup. Actual server-bound integrity remains absent.
* Privacy. Late PDF rendering and document replacement now invalidate stale work and erase owned buffers. The lifecycle regression uses synthetic bytes. Full handset memory, clipboard, backup and screenshot validation is outstanding.
* Informational. Source lint corrected. APK duplicate bytes are too small to justify dropping required assets. No vulnerability rating can be inferred for scanners that did not run.

Keep the external scans pending for an approved environment. No scanner warning was suppressed to obtain a pass.
