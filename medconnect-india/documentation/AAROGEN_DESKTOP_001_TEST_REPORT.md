# ANDROID-007-FIX and DESKTOP-001 | Regression record

13 December 2026. All database suites below use the existing disposable PostgreSQL 18 runner, elevated sandbox access for local test tooling and synthetic records. No live laboratory. Command output was redirected under apps/android/.dart_tool/fix-*.log for this run and excluded from export. Warnings were retained. Overlapping test counts should not be summed.

| From project root unless stated | Exit | Evidence |
|---|---:|---|
| python -u backend-nest/test/run_parity.py --auth004 | 0 | 177 passed, 32 skipped on historical schema. 31 PHR/Vault cases require separate runner and 1 CLINICAL-004 case requires newer schema. Diagnostic 1 passed. NestJS parity 32 passed |
| same runner --branch-review | 0 | 6 passed including branch checks |
| same runner --android002 | 0 | 30 Python checks including critical security, identity and endpoint coverage, 2 opt-in Flutter contracts passed |
| same runner --vault002 | 0 | 98 passed and public snapshot preserved |
| same runner --lab002 with AAROGEN_CLINICAL004_ONLY=1 | 0 | 1 passed |
| same with AAROGEN_CLINICAL005_ONLY=1 | 0 | 3 passed |
| same with AAROGEN_ANDROID006_ONLY=1 | 0 | 9 passed. TEST ONLY RLS page median 43.884 ms, badge 4.036 ms across five each |
| same with AAROGEN_CLINICAL005_BROWSER=1 | 0 | 10 passed including LAB-002 browser |
| same with AAROGEN_ANDROID005_EMULATOR=emulator-5556, AAROGEN_ANDROID005_INSTALLED=1 and AAROGEN_ANDROID007_INSTALLED=1 | 0 | PYTEST_ADDOPTS=-s -k chromium. 1 passed, 9 deselected. Real installed development APK |
| same with emulator and AAROGEN_CLINICAL005_LIVE=1, AAROGEN_ANDROID006_LIVE=1, AAROGEN_ANDROID007_LIVE=1 | 0 | Same selector, 1 passed, 9 deselected. Eight workspaces, MFA, wrong branch, Health ID, desk, D7, assigned role flows, versioned PDF and inbox. See ANDROID_007_STABILITY_TEST_REPORT |
| apps/android, dart format integration_test/lab005_live.dart | 0 | Formatted test file |
| apps/android, flutter analyze --no-pub and flutter test --no-pub --concurrency=1 --reporter expanded | 0 each | Analyzer clean, 79 passed, 2 opt-in live checks skipped here and passed under --android002 |
| python scripts/test_android007_measure.py | 0 | 1 passed. Startup acceptance itself failed with ANRs |
| frontend-vite, npm run typecheck, npm run lint, npm run build | 0 each | Vite large chunk advisory remains |
| frontend-vite, npm run test -- --no-file-parallelism --maxWorkers=1 --pool=threads --testTimeout=30000 | 0 | 66 passed in 16 files |
| frontend, npx --no-install tsc --noEmit and npm run lint | 0 each | Next lint clean with command deprecation notice |
| python scripts/test_export_clean_source.py | 0 | 3 passed including desktop exclusions |
| apps/desktop, npm run build and npm test | 0 each | Initial TypeScript preference narrowing failure corrected. Four unit tests. Tauri CLI icon options corrected to generate default sizes in the D drive cache |
| node frontend/e2e/desktop001-ui.mjs | 0 | Local browser with simulated IPC, English/Hindi, role challenge, 1190 and 720 widths, offline cleanup |
| python -u backend-nest/test/run_parity.py --lab002 with AAROGEN_DESKTOP001_ONLY=1, PYTEST_ADDOPTS=-k contracts | 0 | 1 passed, 1 deselected. Six role grants, scoped endpoints, missing MFA, recovery code, wrong branch, token rotation and server logout |

## Native checks

From apps/desktop/src-tauri, cargo build --features custom-protocol returned 0. The initial cargo test --locked --offline --features custom-protocol returned 101 with four passed and one failed at the changed DPAPI header byte. Added a per-rotation MAC over the full encrypted blob. The first Tauri build overlapped that dependency change and failed with unresolved ring. The fresh cargo test --offline --features custom-protocol run passed all five Rust tests, including every byte mutation and a different account. cargo fmt --check and cargo clippy --locked --offline --features custom-protocol --all-targets -- -D warnings exited 0. The final npm run tauri -- build --debug --bundles nsis succeeded. Lockfile inspection found no external registries other than crates.io and registry.npmjs.org. No vulnerability-free claim. See E2E_REPORT and INSTALLER_BUILD for actual application checks.

## Security gate

See ANDROID_007_FIX_SECURITY_REPORT for eight Ruff findings and blocked tools. The functionality tests above do not substitute for missing vulnerability scans. No production release decision is based on aggregate pass counts. Native Windows acceptance and installer behavior are tracked separately in E2E_REPORT and INSTALLER_BUILD.
