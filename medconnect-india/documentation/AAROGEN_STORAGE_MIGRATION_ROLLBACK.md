# STORAGE-001 migration and rollback

15 December 2026 · No canonical switch

## Existing junctions rechecked

| Junction | Actual target | Files | Logical bytes | Allocated bytes |
| --- | --- | ---: | ---: | ---: |
| `C:\Users\hp\.cargo` | `D:\AarogenDev\hp-local\dev\cargo` | 16 | 179752113 | 179773624 |
| `C:\Users\hp\.rustup` | `D:\AarogenDev\hp-local\dev\rustup` | 168 | 664326747 | 664623688 |
| `C:\Users\hp\.android\avd\AAROGEN_TEST_ONLY_API30.avd` | `D:\AarogenDev\hp-local\dev\test-avd` | 46 | 15289626055 | 15289633976 |
| `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\apps\android\build\app` | `D:\AarogenDev\hp-local\dev\android-app-build` | 1652 | 2529969591 | 2532597224 |
| `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\apps\android\build\test_cache` | `D:\AarogenDev\hp-local\dev\test-cache` | 25 | 1591495336 | 1591562240 |
| `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\apps\android\.dart_tool\android003-fix-abi-packages` | `D:\AarogenDev\hp-local\dev\abi-packages` | 9 | 862281782 | 862306304 |
| `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\apps\android\.dart_tool\android003-fix-abi-source` | `D:\AarogenDev\hp-local\dev\abi-source` | 1719 | 630599224 | 633003624 |
| `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\apps\android\.dart_tool\flutter_build` | `D:\AarogenDev\hp-local\dev\flutter-build` | 1090 | 5850748101 | 5852040368 |

Each directory resolved to its existing target. The D trees contained no nested directory reparse point. The parent ACL allows SYSTEM, local administrators and the owner. The Cargo and Rustup directories additionally allow sandbox read and execute. Existing environment overrides for the nine cache and SDK variables were absent from the inspected baseline process. TEMP was user-local. The AVD descriptor stayed on C and the emulator enumerated AAROGEN_TEST_ONLY_API30. The earlier migration checkpoint describes the original two hash passes. Mutable build trees and device state have changed since that event. This verification does not assume a separate intact backup of every cache.

## Reversal

1. Close the project shell to drop all storage environment overrides. Existing C and D cache paths still work independently. Do not merge Gradle locks, running build state or two Pub metadata directories.
2. Keep C as the authoritative working tree. Do not edit or push the D snapshot. If a future cutover is authorized, refresh from the C revision and uncommitted edits, verify Git status, all file hashes and local trust files, reconfigure the IDE, regenerate derived files, then test before requesting any removal. Preserve earlier backups. A source ZIP alone does not preserve Git history.
3. If a previous junction needs reversal, stop the owning tool with authorization. Confirm the junction tag, actual target, available size, ACL and an independent backup. Use the tool's supported path mechanism and a fresh staging location. Validate the full file list and digests, then test the tool before switching the path. Never remove a link's contents recursively. Keep the D target until explicit approval. Never copy an active virtual disk or live database.
4. Docker and DockerData were empty destination directories at the last setup check. Leave them in place. No WSL VM disk requires transfer. If installation is later completed, use vendor-managed data relocation and an independent backup.

No source, key, APK, installer, database, original cache or recovery data is a cleanup target. The two optional Webpack caches were specifically retained by the owner.
