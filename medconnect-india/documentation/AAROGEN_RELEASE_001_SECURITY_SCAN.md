# RELEASE-001 · Security checks

21 December 2026 · TEST ONLY · **PARTIAL**. Results apply to the checked files on this host. No production service, patient database, source upload or hosted security assessment was authorized.

| Check | Result | Scope and limitations |
|---|---|---|
| npm audit, Next | FINDINGS then PASSED | Original lock reported one critical cross-spawn entry. Updated lock from 7.0.6 to 7.1.2. Repeat returned zero findings. |
| npm audit, Vite | FINDINGS then PASSED | Two critical entries, vitest and tinypool, plus moderate @vitest/mocker. Updated the test runner from 3.2.7 to 4.1.12 and regenerated its dependency tree. tinypool removed. Repeat returned zero findings. |
| npm audit, desktop and Nest | PASSED | Each reported zero. These are registry results for lockfiles. |
| Python | PASSED for dependency consistency | pip check, 16 direct backend entries, nine gateway entries. Transitive dependency and vulnerability coverage incomplete. |
| Ruff | PASSED | ruff check --no-cache --select S backend/app lab-gateway/aarogen_gateway. Limited static rule set. |
| Cargo and Flutter | PASSED for selected checks | Locked Rust tests and Clippy with warnings denied. Flutter lock consistency and analyzer passed. |
| Android | PASSED for package checks | apksigner v2, jarsigner, keytool, aapt/aapt2, protobuf bundle metadata, ZIP integrity, backup, cleartext, permissions and selected private material patterns. Only test identities. |
| Web | PASSED for packaging checks | Runtime archive allowlist, CSP headers, selected secret and development URL markers, no packaged map files, packaged HTML references. |
| Windows | BLOCKED for trust | Get-AuthenticodeSignature returned NotSigned on five files. MSI metadata reviewed. No approved certificate. |
| Bandit, pip-audit, Semgrep | TOOL UNAVAILABLE | Executables and Python modules absent from this environment. No results claimed. |
| cargo-audit, Trivy, Gitleaks | TOOL UNAVAILABLE | No executable found on the build profile. No results claimed. |
| Hosted CI and independent review | NOT EXECUTED | External infrastructure, private deployment, legal authority and formal assessment outside this run. |

Ran `npm.cmd audit --package-lock-only --ignore-scripts --json` using the public npm registry on isolated package metadata. The four current audit summaries are zero. The original findings and failed exit codes are retained locally. Reinstalled both revised locks under the separate build root with scripts disabled. Existing development node_modules were not overwritten. Reproduce from the corrected locks before using any older development checkout.

The evidence ZIP includes eight CycloneDX 1.5 format inventories. The npm inventories contain 436 Next, 399 Vite, 113 desktop and 260 Nest components. Rust includes 414 and Flutter 86. Python counts above reflect direct entries. Each inventory includes its source hash. Review Gradle, operating system and container dependencies separately. No claim of exhaustive license review, signed provenance or a fully resolved universal SBOM.

The source export uses scripts/export_clean_source.py and scripts/check_gateway002_export.py. These filter paths, binary headers, credentials and selected high-confidence secret patterns. They cannot identify every possible sensitive string. Retain raw logs, ephemeral test driver inputs, WebView profiles and local keys outside distribution. Require independent scanning in trusted CI, a pinned toolchain and signed provenance before any external distribution. See [release gates](AAROGEN_RELEASE_001_RELEASE_GATES.md).
