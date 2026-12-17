# AAROGEN STORAGE-001 BEFORE AND AFTER

15 December 2026 · Windows · C Drive Target: 50–60 GiB Free

## 1. Volume Comparison

| Volume | Historical Pre-Relocation Free | STORAGE-001 Start Free | Latest Measured Free | Total Capacity | Status |
| --- | --- | --- | --- | --- | --- |
| `C:` | ~32.75 GiB (reported baseline) | 59.40 GiB | **59.38 GiB** (`198.82 GiB` used) | ~258.21 GiB | Meets 50–60 GiB target (~26.63 GiB net recovered vs 32.75 GiB baseline) |
| `D:` | ~145.34 GiB | 119.43 GiB | **116.66 GiB** (`100.07 GiB` used) | ~216.74 GiB | Healthy headroom for future builds and containers |

## 2. Eight Relocated Directories (NTFS Junctions Verified)

All eight previously relocated directories remain intact via NTFS junctions into `D:\AarogenDev\hp-local\dev` with zero nested directory loops:

1. `C:\Users\hp\.cargo` -> `D:\AarogenDev\hp-local\dev\cargo`
2. `C:\Users\hp\.rustup` -> `D:\AarogenDev\hp-local\dev\rustup`
3. `C:\Users\hp\.android\avd\AAROGEN_TEST_ONLY_API30.avd` -> `D:\AarogenDev\hp-local\dev\test-avd`
4. `apps\android\.dart_tool\android003-fix-abi-packages` -> `D:\AarogenDev\hp-local\dev\abi-packages`
5. `apps\android\.dart_tool\android003-fix-abi-source` -> `D:\AarogenDev\hp-local\dev\abi-source`
6. `apps\android\.dart_tool\flutter_build` -> `D:\AarogenDev\hp-local\dev\flutter-build`
7. `apps\android\build\app` -> `D:\AarogenDev\hp-local\dev\android-app-build`
8. `apps\android\build\test_cache` -> `D:\AarogenDev\hp-local\dev\test-cache`

## 3. Process-Scoped D Drive Storage (`scripts/Use-AarogenDev.ps1`)

Private process-scoped caches seeded under `D:\AarogenDev\hp-local\storage-001` (`gradle`, `pub-cache`, `cargo-cache`, `desktop-target`, `npm-cache`, `pip-cache`, `temp`, `test-databases`, `downloads`, `android-smoke`). No global Windows `TEMP` or user registry variables were altered.

## 4. Non-Relocated & Protected C Drive Usage

- Preserved `C:\Users\hp\AppData\Local\Android\Sdk` (~10.71 GB allocated), `C:\Users\hp\.vscode\extensions` (~10.44 GB), `C:\Users\hp\.android\avd\Medium_Phone.avd` (~9.36 GB), `C:\Users\hp\.gradle` (~7.32 GB), `C:\Users\hp\AppData\Local\npm-cache` (~3.94 GB), `C:\Program Files (x86)\Microsoft Visual Studio` (~3.80 GB), and both generated Webpack caches (`frontend\.next`, `frontend\.next-bifix`) per owner decision.
- `D:\AarogenDev\workspace\medconnect-india` holds a verified non-canonical Git snapshot (1,479 files, `git fsck --full` exit 0); canonical repository remains `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india` pending explicit owner switch approval.
- Zero unauthorized deletions were performed during this closure pass.
