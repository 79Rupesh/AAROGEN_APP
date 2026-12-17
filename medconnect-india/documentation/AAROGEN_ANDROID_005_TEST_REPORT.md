# ANDROID-005 | Verification register

Run on 12 December 2026. All results below come from this work session. Commands start in medconnect-india unless another directory is named. Test logs stay in apps/android/.dart_tool and are excluded from the export. Individual suites share cases and their totals must not be added.

| Command | Exit | Result |
| --- | --- | --- |
| python -u backend-nest/test/run_parity.py --auth004 | 0 | 177 passed, 32 skipped and 7 warnings against the historical schema. Clinical diagnostic 1 passed. NestJS parity 32 passed, zero failed or skipped |
| python -u backend-nest/test/run_parity.py --branch-review | 0 | 6 passed, 5 warnings |
| python -u backend-nest/test/run_parity.py --vault002 | 0 | 98 passed, 4 warnings |
| python -u backend-nest/test/run_parity.py --android002 | 0 | 30 passed, 5 warnings and both dedicated live Flutter account scenarios passed |
| python -u backend-nest/test/run_parity.py --lab002 | 0 | 10 passed including Chromium, 4 warnings. 444.16 seconds. Source snapshot before adding the optional Android fixture branch. Also exercised the migration preservation check |
| AAROGEN_CLINICAL004_ONLY=1 with --lab002 | 0 | 1 composite passed after fixture repair, repeated after signing checks. 4 warnings on the final run |
| AAROGEN_ANDROID005_EMULATOR=emulator-5556 and PYTEST_ADDOPTS='-s -k chromium' with --lab002 | 0 | Successful repeat after two failed attempts. 1 passed, 9 deselected, 4 warnings, 303.19 seconds. Includes Vite Chromium, native UI and real repository calls |
| frontend-vite, npm.cmd run typecheck, npm.cmd run lint, npm.cmd run build | 0 each | TypeScript, ESLint, Vite build |
| frontend-vite, npm.cmd run test -- --no-file-parallelism --maxWorkers=1 --pool=threads --testTimeout=30000 | 0 | 65 tests, 16 files |
| frontend, TypeScript tsc --noEmit and npm.cmd run lint | 0 each | Next.js type and lint checks. next lint reports deprecation |
| apps/android, flutter analyze --no-pub | 0 | No issues after scoped fixes |
| apps/android, flutter test --no-pub --concurrency=1 --reporter expanded | 0 | First run 56 passed, 2 skipped. Dedicated live account runner above covers both |
| python scripts/test_export_clean_source.py | 0 | 2 archive tests using isolated synthetic files |

## Interpreting the evidence

- The historical AUTH-004 runner runs pytest tests including backend/tests/test_security_001_fix.py and test_security_001_hardening.py. Its skips are schema-specific CLINICAL-004 and dedicated PHR or VAULT tests. The lab and vault runners cover those settings. No CI workflow or independent assessment result is inferred. Windows asyncio policy deprecation warnings were present.
- Backend coverage includes branch assignment and mandate controls, identity, receipt, invalid sequences, named assignment, home custody, QC scope, missing levels, warning holds, policy replacement and revocation, credential and signing restrictions. The concurrent release test expects one creation and one conflict while policy activation races. No claim of exhaustive coverage of all possible schedules.
- Flutter tests use isolated doubles for the six role views, branch selection and revocation, duplicate submit, check-in, invoice tasks, controls and unavailable signing. The integration test exercises actual mutations. The accepted response and UI assertions are described in [E2E](AAROGEN_ANDROID_005_E2E_REPORT.md). Physical camera and hardware-backed storage were not established.
- Initial failures retained for traceability. The first CLINICAL-004 test constructed a nonexistent model field. The first analyzer run reported style and protected-state diagnostics. The initial Android composite expected only one reservation despite two extra staff reservations. The next attempt tapped a patient before the list finished loading because the dashboard carried the same heading. The corrected assertion verifies the expected fixture count and a unique matching reference. The corrected UI wait targets the patient row. Subsequent runs passed.
- Alembic head remained 0026_clinical_004. The parity runner exercises disposable schema installation and LAB-002 preservation. No new migration or production data changes were required.


## Scope of security checks

The two backend security modules exercise Argon2id helper and transparent login migration, TOTP lifecycle and replay, production configuration guards, no-store and error headers and archive exclusions. The Redis test uses a local RESP responder plus an unavailable endpoint to check atomic client behavior and fail-closed handling. It does not validate a real Redis cluster. The Flutter TLS pin test used live local TLS connections. Application integrity tests evaluated missing pins and debug mode. Real provider attestation has no acceptance evidence.

Dedicated Flutter account tests are test/live_account_test.dart and test/live_contract_test.dart. They need the isolated account service. Run them through the --android002 parity mode. The default suite's two skips are expected. The --auth004 skips were independently matched to the dedicated --vault002 and CLINICAL-004 runners.

The debug build command and install checks are in [APK build](AAROGEN_ANDROID_005_APK_BUILD.md). See [source export](AAROGEN_ANDROID_005_APK_BUILD.md) for ZIP integrity. The selected tracked application and workflow files passed git diff --check.


Installed package acceptance used the --lab002 command with AAROGEN_ANDROID005_EMULATOR=emulator-5556, AAROGEN_ANDROID005_INSTALLED=1 and PYTEST_ADDOPTS='-s -k chromium'. Exit 0, 1 passed, 9 deselected and 4 warnings in 256.71 seconds. This is another execution of the selected Chromium case with a different device driver. It must not be added to the LAB-002 suite count.


## Final Flutter and source checks

After the first 56-test run, two staff cases were added. The initial rerun ended with 57 passed, 2 skipped, 1 failure and exit 1. Revalidating the same account had been incorrectly modeled as changing logins. The existing picker lifecycle intentionally keeps the same login across foreground revalidation. The corrected test signs out and signs in as a different account holding an identical lab role. It asserts the old repository cannot load branches and the new one can. A separate test checks expiry removes the open booking form and identity input. Branch void eligibility and approved QC fields also have UI assertions.

Final flutter analyze --no-pub exited 0 with no issues. Final flutter test --no-pub --concurrency=1 --reporter expanded exited 0 with 58 passed and 2 intentional live skips. The --android002 service runner separately passed both skipped cases. Only test and documentation changes followed the verified APK build. The production app code was unchanged during these final checks.

The source ZIP was verified using Python zipfile.testzip, the exporter exclusions and a separate inventory comparison. All 1105 Git-tracked project files were present along with the new source, migrations, application branding, lockfiles, 18 reports and closure index. All internal Android-005 report links resolved. No raw database, common private-key signatures, known credential patterns or excluded build files were found in these checks. This limited inspection does not establish a hosted security scan result.
