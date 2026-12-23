# RELEASE-001 · Implementation notes

All outputs belong to the synthetic release-readiness exercise. Production is blocked.

| Source | Change |
|---|---|
| backend/app/core/release_gate.py and backend/app/main.py | Five targets. Separate local execution from deployment authority. Reject staging and production startup and omit protected API registration on those app instances. |
| backend/app/integration.py | Verify observation history, review relation and cross-branch hold function at TEST ONLY startup in addition to the migration head and existing schema checks. |
| backend/tests/test_release_001.py | Reject unapproved deployment, fabricated local approvals, missing secrets, unknown targets and mode confusion. |
| backend-nest/test/run_parity.py | The current branch rehearsal checks the exact reviewed public branch fields and forced RLS on all seven finance and invoice tables. The historical 0019 branch-free assertion remains separate. |
| backend/tests/test_endpoint_coverage_audit.py | The doctor fixture now tests denial before approval and self-approval rejection, followed by a second MFA-authenticated reviewer's decision using existing APIs. The historical pre-admin path remains covered. |
| apps/android/lib/app/configuration.dart, test/foundation_test.dart and pubspec.yaml | 0.10.6+18. Production compilation settings cannot authorize the app. Non-debug remote origins exclude emulator, local and numeric hosts. Preserve pin and certificate checks. |
| apps/desktop/package.json, package-lock.json, src-tauri/Cargo.toml, Cargo.lock, tauri.conf.json, tests/desktop.test.ts and README.md | 0.4.8. Keep the current-user TEST ONLY identity, strict CSP and original signing boundary. |
| frontend/next.config.mjs | Bounded build workers. Use internal backend service for built rewrites. Reject arbitrary build upstreams and disable public production browser source maps. |
| backend/tests/integration_fix.py, release001_web.py and frontend/e2e/release001-smoke.mjs | Optional packaged browser smoke path under the disposable integration harness. Production credentials and locally configured development origins are excluded. |
| scripts/release001_inventory.py | Generate five separate OpenAPI files, CSV operation index, direct Python dependency checks and eight CycloneDX-format inventories. |
| scripts/Build-Release001Android.ps1, release001_web.py | Dedicated D build paths and allowlisted source mirrors. Runtime-only web packaging and public output checks. |
| scripts/release001_manifest.py and test_release001_manifest.py | Package size, SHA-256, CRC and inventory checks. Reject substitutions, missing and unlisted artifacts and unsafe archive entries. |
| Parent .github/workflows/security.yml and nested .github/workflows/staging-deploy.yml | CI boundary checks, revision matching and explicit denial. Review the root workflow separately when moving this subproject. |
| frontend/package-lock.json, frontend-vite/package.json, frontend-vite/package-lock.json | Updated cross-spawn and Vitest after registry findings. Both clean installations, type checks, tests, builds and repeated audits passed. The parent workflow now audits all four locks including development packages. |
| scripts/android007_apk_review.py and scripts/Test-Release001Android.ps1 | Profile must use the strict network configuration even though Android permits debugging. Check version, backup, permissions, test signer consistency, bundle identity and target ABIs. |
| scripts/release001_links.py | Resolve packaged HTML references against the actual Next routes, optimized image sources, static files and declared Vite top-level paths. |
| scripts/release001_evidence.py | Package only named schemas, inventories, reviewed Markdown and numeric exit records. Verify lockfile hashes, ZIP contents and high-confidence sensitive markers. |
| scripts/release001_offline.py | Confirm a known welcome APK on the dedicated test AVD. Reserve the loopback port without serving traffic, submit a disposable synthetic value, and check the visible error and locked workspace. |
| scripts/release001_manifest.py and scripts/test_release001_manifest.py | The CLI requires the complete set of 13 outputs. Reject missing ABIs and hidden configuration files. Preserve failed attempts and interrupted checks separately. |

The project status and development checkpoint index this release. The clean source export preserves the Git parent workflow as an inert snapshot in documentation/release-001-parent/security.yml. The active copy belongs at the Git repository root in .github/workflows/security.yml. No hosted CI run was triggered.

For human decisions, preserve the prior production and clinical approval registers. A build can demonstrate software behavior without providing any authority to process real clinical data. No credential migration, real provider activation or database migration was performed on existing databases.

## Evidence workflow

Work in an unused output directory. Keep the private D drive profile, source mirrors, logs and test certificates outside packages. Set $root to the chosen release folder and $logs to the separate local run-log directory. Use the same approved versions listed in the manifest. A new release requires its own inventory and environment review.

1. Run the component procedures and produce the reviewed Markdown reports. Regenerate the contract and dependency directories using scripts/release001_inventory.py. Verify lockfile hashes after all dependency edits.
2. Run `python scripts/release001_evidence.py $root $logs`. Only the log ending markers of the form `END <tag> exit=<integer> elapsed=<integer>s` are summarized. Failed and interrupted runs are retained. No raw test output is included.
3. Review all 13 outputs. Supply a local verification.json object keyed by exact filename. Each entry requires a previously checked lowercase sha256, a verification description and limitations. Do not generate a pass decision merely by hashing an unchecked file.
4. Run `python scripts/release001_manifest.py "$root\packages" --evidence "$root\verification.json"` once after review. This writes the D and documentation manifests and SHA256SUMS.txt. For rechecking omit --evidence to avoid regenerating reference values. Compare the manifest digest against an independent copy. Retain the source digest separately.
5. Export source from medconnect-india only. Use `python scripts/export_clean_source.py --out <unused-source-path>` followed by `python scripts/check_gateway002_export.py <unused-source-path>`. Check all 14 release files against the project and hash the final ZIP separately. Avoid including any private approval or signing inputs.
