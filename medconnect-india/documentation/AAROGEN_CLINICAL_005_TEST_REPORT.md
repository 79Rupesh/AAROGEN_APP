# CLINICAL-005 test report | 12 December 2026

All clinical and identity data in these tests was synthetic. PostgreSQL was disposable. The migration role set up fixtures. API and RLS tests used the constrained application role. Commands run from the repository root unless noted. Wrapper `python -u backend-nest/test/run_parity.py` is abbreviated below as **driver**. Each environment selection used a fresh process.

| Command | Result and scope |
|---|---|
| driver --auth004 with PYTEST_ADDOPTS=-rs | Exit 0. Historical schema 0019, 177 pytest passes, 32 skips, clinical diagnostic 1 pass, 32 NestJS passes. Includes backend/tests/test_security_001_hardening.py and test_security_001_fix.py. Includes a simulated Redis boundary. |
| driver --branch-review | Exit 0. 6 passed including tenant, branch policy, billing and clinical core. Repeated after 0027. |
| driver --vault002 | Exit 0. 98 passed including dedicated database and concurrency cases. |
| driver --android002 | Exit 0. 30 Python passes and both opt-in Flutter live registration, refresh, verification and recovery contract tests passed. |
| driver --lab002 with AAROGEN_CLINICAL004_ONLY=1 | Exit 0. 1 passed on the current migration chain. |
| driver --lab002 | Exit 0. 10 passed initially and 10 passed in 107.88 seconds on the later rerun. Includes Chromium, head downgrade and re-upgrade and preservation of the archived publication and analyzer. |
| driver --lab002 with AAROGEN_CLINICAL005_ONLY=1 | Exit 0. Three composite PostgreSQL cases in 88.50 seconds initially, 38.55 seconds with additional restricted-role immutability, rejection, metadata and administrative checks. |
| driver --lab002 with PYTEST_ADDOPTS=-s -k chromium | Browser amendment, synchronized emulator and packaged variants separately passed. One selected case and nine deselected per run. [Detailed environments and evidence](AAROGEN_CLINICAL_005_E2E_REPORT.md). |
| frontend-vite npm.cmd run typecheck, npm.cmd run lint, npm.cmd run build | All exit 0. Final ESLint run clean. Vite retained a large-chunk advisory. |
| frontend-vite npm.cmd run test -- --no-file-parallelism --maxWorkers=1 --pool=threads --testTimeout=30000 | Exit 0. 66 passed in 16 files, including signed V2 binding, altered lineage and withdrawn state. |
| frontend .\node_modules\.bin\tsc.cmd --noEmit and npm.cmd run lint | Both exit 0. Next lint emitted its migration advisory. |
| apps/android flutter analyze --no-pub | Exit 0. No issues. |
| apps/android flutter test --no-pub --concurrency=1 --reporter expanded | Exit 0. 60 passed, two opt-in live tests skipped here and passed under --android002. |
| apps/android flutter build apk --debug --no-pub with explicit environment | Exit 0. [Exact command and package checks](AAROGEN_CLINICAL_005_APK_BUILD.md). |
| python scripts/test_export_clean_source.py | Exit 0. Two exclusion and retention tests passed. |

The 32 historical skips were 31 opt-in VAULT cases and one CLINICAL-004 case requiring a later schema. Both sets have separate successful runs. Repeated runs are not additive. Test selection via -k is distinct from a skipped test.

## Findings during execution

1. An early migration/runner attempt during development encountered a missing corrections module. Completed the module and repeated the migration and full suite.
2. The first Vite build exited 2 on nullable queue state. Scoped the selected case type separately. Later signed-digest validation exposed the older Doctor JSON payload in one of 66 tests. The first run with that check exited 1. Verification now binds both ID and digest for that format and checks the exact digest field for the other supported formats. The unchanged Doctor test and complete suite passed.
3. Flutter analyzer initially exited 1 on five missing brace style findings. The formatted rerun and complete Flutter tests passed.
4. The initial activity wait timed out. The Android system subsequently recorded display and resumed state. The independent installed test launched successfully and exercised the staff UI.
5. No physical-device, hosted penetration testing, provider delivery or production execution was performed. The signed workflow, isolated database controls and audit evidence have no clinical approval effect.

## Final recipient feed checks

The same CLINICAL-005 driver selection was executed a third time after adding notifications. All three cases passed in 30.01 seconds with exit 0. Patient updates used a generic instruction and were absent from the other patient's feed. The Doctor received the event with an empty details object only while authorized. The event disappeared on revocation. Both withdrawal cases verified patient and Doctor warnings and distinguished an identity hold from an ordinary withdrawal. The recipient feed extension was tested at the API layer after the emulator run.


## Final full workflow rerun

After the notification changes, AAROGEN_CLINICAL005_BROWSER=1 with python -u backend-nest/test/run_parity.py --lab002 ran without a test filter. All 10 tests passed in 117.56 seconds, exit 0, including real Chromium amendment and the existing booking regressions. The documentation check found 18 requested files, the full A through Z table, 20 resolving Markdown references and five updated trackers.
