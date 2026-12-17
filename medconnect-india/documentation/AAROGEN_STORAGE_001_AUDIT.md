# AAROGEN STORAGE-001 audit

15 December 2026 · Windows · read-only inventory before cleanup

Both volumes were healthy NTFS. PowerShell Get-PSDrive reported C 258.209 GiB total, 198.810 used, 59.399 free. D was about 216.735 GiB total, 97.309 used, 119.426 free. CIM showed 8 GiB installed, 7.65 GiB visible and 0.88 GiB free. Four Java processes included three Gradle-related JVMs. Ten PostgreSQL processes were left untouched. No active Docker, WSL, emulator, node, cargo or rustc build was found. The initial 59.399 GiB is 0.411 GiB below the earlier checkpoint reading. Historical free space cannot be measured retrospectively.

## Top 30 measured C directories

The scan only visited selected development trees and named project temp roots. It used Windows GetFileInformationByHandleEx with FileStandardInfo for allocation, avoided offline placeholders and junctions, and counted a multiply linked file once per inventory. The first pass used GetCompressedFileSizeW, which is insufficient for ordinary uncompressed NTFS files. Parent and child sizes overlap. Do not sum the rows. These are file allocations excluding directory metadata. They can change during a build. Eleven directory reads could not be completed, including protected cache or temporary locations. No access controls were overridden.

| # | Path | Files | Logical bytes | Allocated bytes |
| ---: | --- | ---: | ---: | ---: |
| 1 | `C:\Users\hp\AppData\Local\Android\Sdk` | 61745 | 10595286696 | 10713563200 |
| 2 | `C:\Users\hp\.vscode\extensions` | 86161 | 10331791810 | 10443803040 |
| 3 | `C:\Users\hp\.android` | 845 | 9915248210 | 9852801176 |
| 4 | `C:\Users\hp\.android\avd` | 59 | 9426628606 | 9362876200 |
| 5 | `C:\Users\hp\.android\avd\Medium_Phone.avd` | 57 | 9426628346 | 9362875936 |
| 6 | `C:\Users\hp\.gradle` | 46895 | 7281495650 | 7317728560 |
| 7 | `C:\Users\hp\.gradle\caches` | 42218 | 6448095012 | 6476240520 |
| 8 | `C:\Users\hp\AppData\Local\Android\Sdk\system-images` | 50 | 6184318308 | 6184394392 |
| 9 | `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india` | 75115 | 5300348063 | 5412112416 |
| 10 | `C:\Users\hp\.android\avd\Medium_Phone.avd\snapshots\default_boot` | 2 | 4295032843 | 4295032848 |
| 11 | `C:\Users\hp\.android\avd\Medium_Phone.avd\snapshots` | 2 | 4295032843 | 4295032848 |
| 12 | `C:\Users\hp\AppData\Local\npm-cache` | 12385 | 3904167408 | 3935730744 |
| 13 | `C:\Users\hp\AppData\Local\npm-cache\_cacache` | 12372 | 3903136067 | 3934669880 |
| 14 | `C:\Users\hp\AppData\Local\npm-cache\_cacache\content-v2\sha512` | 6688 | 3890683048 | 3904331776 |
| 15 | `C:\Users\hp\AppData\Local\npm-cache\_cacache\content-v2` | 6688 | 3890683048 | 3904331776 |
| 16 | `C:\Program Files (x86)\Microsoft Visual Studio` | 15889 | 3774527656 | 3801221416 |
| 17 | `C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools` | 14831 | 3584794800 | 3609471976 |
| 18 | `C:\Program Files (x86)\Microsoft Visual Studio\2022` | 14831 | 3584794800 | 3609471976 |
| 19 | `C:\Users\hp\AppData\Local\Android\Sdk\system-images\android-30\default\x86_64` | 17 | 3342356467 | 3342374360 |
| 20 | `C:\Users\hp\AppData\Local\Android\Sdk\system-images\android-30\default` | 17 | 3342356467 | 3342374360 |
| 21 | `C:\Users\hp\AppData\Local\Android\Sdk\system-images\android-30` | 17 | 3342356467 | 3342374360 |
| 22 | `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\apps` | 10801 | 3269731862 | 3288645552 |
| 23 | `C:\Users\hp\.gradle\caches\9.5.0` | 24318 | 3142477721 | 3161160320 |
| 24 | `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\apps\android` | 6226 | 3043456296 | 3055013344 |
| 25 | `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\apps\android\build` | 5594 | 2918567047 | 2929147400 |
| 26 | `C:\Users\hp\.gradle\caches\9.5.0\transforms` | 18251 | 2922711334 | 2928567696 |
| 27 | `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\apps\android\build\verified` | 28 | 2847881738 | 2847932832 |
| 28 | `C:\Users\hp\AppData\Local\Android\Sdk\system-images\android-37.0\google_apis_playstore\x86_64` | 33 | 2841961841 | 2842020032 |
| 29 | `C:\Users\hp\AppData\Local\Android\Sdk\system-images\android-37.0\google_apis_playstore` | 33 | 2841961841 | 2842020032 |
| 30 | `C:\Users\hp\AppData\Local\Android\Sdk\system-images\android-37.0` | 33 | 2841961841 | 2842020032 |

## Coverage and smaller roots

| # | Path | Files | Logical bytes | Allocated bytes |
| ---: | --- | ---: | ---: | ---: |
| 1 | `C:\Users\hp\AppData\Local\Android\Sdk` | 61745 | 10595286696 | 10713563200 |
| 2 | `C:\Users\hp\.vscode\extensions` | 86161 | 10331791810 | 10443803040 |
| 3 | `C:\Users\hp\.android` | 845 | 9915248210 | 9852801176 |
| 4 | `C:\Users\hp\.gradle` | 46895 | 7281495650 | 7317728560 |
| 5 | `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india` | 75115 | 5300348063 | 5412112416 |
| 6 | `C:\Users\hp\AppData\Local\npm-cache` | 12385 | 3904167408 | 3935730744 |
| 7 | `C:\Program Files (x86)\Microsoft Visual Studio` | 15889 | 3774527656 | 3801221416 |
| 8 | `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\apps\android\build\verified` | 28 | 2847881738 | 2847932832 |
| 9 | `C:\Program Files (x86)\Windows Kits` | 9373 | 1811933787 | 1830546784 |
| 10 | `C:\Users\hp\AppData\Local\pip\Cache` | 1534 | 1114395714 | 1117939792 |
| 11 | `C:\Users\hp\AppData\Local\ms-playwright` | 606 | 778810372 | 779261656 |
| 12 | `C:\Users\hp\AppData\Local\Pub\Cache` | 31942 | 638405186 | 700458840 |
| 13 | `C:\Users\hp\AppData\Local\Temp\aarogen-sdk-api30-closure` | 1 | 676379777 | 676380672 |
| 14 | `C:\Users\hp\AppData\Local\Google\AndroidStudio2026.2.2` | 1492 | 591443689 | 592036232 |
| 15 | `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\frontend\.next` | 303 | 574854592 | 575366240 |
| 16 | `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\frontend\node_modules` | 23443 | 456653997 | 491426168 |
| 17 | `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\backend-nest\node_modules` | 19794 | 361762619 | 389098384 |
| 18 | `C:\Program Files\Git` | 9214 | 346621211 | 362378832 |
| 19 | `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\frontend\.next-bifix` | 3814 | 328198439 | 333768536 |
| 20 | `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\frontend-vite\node_modules` | 13383 | 173334218 | 193983984 |
| 21 | `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\apps\desktop\node_modules` | 4529 | 114079300 | 121362136 |
| 22 | `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\apps\desktop\build\verified` | 11 | 109644311 | 109662584 |
| 23 | `C:\Users\hp\OneDrive\Desktop\Abhi\.git` | 6050 | 95635495 | 104823648 |
| 24 | `C:\Users\hp\AppData\Local\Temp\aarogen-auth-6vhnbqfe` | 1696 | 72226533 | 72241136 |
| 25 | `C:\Users\hp\AppData\Local\Temp\aarogen-auth-dvdawypp` | 1562 | 53905279 | 53923240 |
| 26 | `C:\Users\hp\AppData\Local\Temp\aarogen-auth-rijfcqj3` | 1553 | 53778976 | 53795816 |
| 27 | `C:\Users\hp\AppData\Local\Temp\aarogen_backend_001__rx0mej_` | 977 | 41713984 | 41725296 |
| 28 | `C:\Program Files (x86)\Microsoft SDKs` | 36 | 25321986 | 25377024 |
| 29 | `C:\Users\hp\AppData\Local\Microsoft\VisualStudio` | 4 | 18072434 | 18079816 |
| 30 | `C:\Users\hp\AppData\Local\Microsoft\TypeScript` | 440 | 8403831 | 9239320 |
| 31 | `C:\Users\hp\AppData\Local\Temp\aarogen-vault-verify-pdf-deps` | 125 | 4122923 | 4347448 |
| 32 | `C:\Users\hp\AppData\Local\Docker` | 27 | 516700 | 551272 |
| 33 | `C:\Users\hp\AppData\Local\Temp\aarogen-q2-2910cdf5-daee-4231-a182-a0694cb495f7` | 4 | 42614 | 45352 |
| 34 | `C:\Users\hp\AppData\Local\Temp\bifix-worker-28042c1e-11ae-4a7e-9a26-5b162656f6d2` | 4 | 42614 | 45352 |
| 35 | `C:\Users\hp\AppData\Local\Temp\aarogen-q2-1f8e0816-f346-4e33-9823-9e825c04cb4f` | 3 | 42320 | 45056 |
| 36 | `C:\Users\hp\AppData\Local\Temp\aarogen-qa-3165f66c6b6a4d7fbfeedcd9ecb53c98` | 2 | 22516 | 24576 |
| 37 | `C:\Users\hp\OneDrive\Desktop\Abhi\.pytest_cache` | 4 | 542 | 552 |
| 38 | `C:\Users\hp\.docker` | 6 | 405 | 416 |
| 39 | `C:\Users\hp\AppData\Local\Temp\pytest-of-hp` | 0 | 0 | 0 |

The existing SDK, independent Medium_Phone AVD, extension libraries, Visual Studio Build Tools and Windows Kits remain in use or are shared installations. No system component was selected for manual relocation. No separate project Python virtual environment was identified. Python is under `D:\Users\hp\anaconda3`. The named Android temp SDK and Vault dependency folders have not been classified as expendable. Four old AAROGEN PostgreSQL folders had PID files but returned pg_ctl status 3. They remain protected. The Android .dart_tool top level contained 402 logs totalling 11,684,104 logical bytes. Downloads was filtered by known development installer names only, with no cleanup selected. Windows Temp was not forced open. Personal files and other application data were outside scope.

## Prior storage and evidence

The eight relocation junctions still resolve to protected D targets, without nested directory links. D hp-local/dev accounted for 27605541048 allocated bytes at this measurement. The previous ZIP had 1,468 entries, a passing CRC and SHA-256 `ef2a9fc0d994623eb4e157c3ec2499f255bb1d684e3bfecbc12831d9b13d9261`. Before this milestone, only the later checkpoint differed from extracted source bytes. Historic combined15 and final15 logs confirmed the selected scenario pass and 10/10 release-to-restore suite respectively. These are host results.

The Git root is `C:\Users\hp\OneDrive\Desktop\Abhi` and the project is its medconnect-india child. The initial branch was main at a03abf7. The project had 90 modified and 364 untracked files. The parent also contained the root workflow, README, source archives and gateway output. No Git submodules, tracked symlinks or offline placeholders were found in the working set. No OneDrive sync process was observed. Sync completion is unknown. No matching hardcoded original user path was found in the examined PowerShell, Python, JSON and TypeScript files. Generated Gradle, Flutter and IDE state can still store absolute paths. Do not point IDE sessions at the D snapshot until a separate cutover is approved.
