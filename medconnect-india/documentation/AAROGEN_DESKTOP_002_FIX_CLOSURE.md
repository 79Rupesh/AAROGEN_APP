# AAROGEN DESKTOP 002 FIX CLOSURE

13 December 2026 · TEST ONLY · Production BLOCKED

## Verdict

VERIFIED WITH LIMITATIONS on installed Windows 0.2.1. See [the native test matrix](AAROGEN_DESKTOP_002_FIX_TEST_REPORT.md). Artifact names are separate from DESKTOP-001 and DESKTOP-002. No production signing, real payment, patient or hardware operation was enabled. Clinical detail access and signing still require the authorized browser workstation.

The earlier 0.2.0 closure was present. Separate DESKTOP_002_TEST_REPORT, DESKTOP_002_E2E_REPORT and DESKTOP_002_REMAINING_WORK files were absent at handover. The closure and actual implementation were used. The prior IPC coverage alone did not establish UI acceptance. The unfiltered LAB-002 run, CLINICAL-004 and CLINICAL-005 had 10, 1 and 3 passes respectively before the gateway migration.

## Changes

- In `apps/desktop/src-tauri/src/commands.rs`, use the actual booking, branch, review, billing and inventory contracts with current grants and bounded projections.
- In `apps/desktop/src/main.tsx` and `operations.tsx`, use references from active work and request password reauthentication for D7. A local preview of an arbitrary worklist cannot establish document permission and was removed.
- In `backend/tests/desktop001_acceptance.py`, `lab002_browser.py`, `lab002_acceptance.py`, `frontend/e2e/desktop002.mjs` and `lab002-browser.mjs`, coordinate the installed executable and authorized browser against one disposable lab. The workstation issuer attests only the designated browser login. No credentials are placed in the handshake files.

## Artifacts

Under `apps/desktop/build/verified/`

```
AAROGEN-DESKTOP-002-FIX.exe 17661952 0.2.1 8664 NotSigned C65CE5D27248800BB17D9C17D6D07BC1538640908E1CBC4DD80C41DBBBD16990
AAROGEN-DESKTOP-002-FIX-setup.exe 4323469 0.2.1 014C NotSigned B5B98C62A6A0231B7D08221EBD46B8A4172C0C58B38AB334B1B68F6CCBE893F0
```

NSIS installed per user in `D:\AarogenDev\install-fix002`. Installed x64 image matched the EXE after the three bytes identifying the NSIS bundle. The installer uses an x86 bootstrapper. Test uninstall returned 0 and both the test directory and uninstall key were absent. Earlier verified builds were preserved.
