# Windows installer and verification | VERIFIED WITH LIMITATIONS

13 December 2026 IST. Development build only. No production activation, Windows signing credential or updater. Use the existing WebView2 runtime. An ordinary launch cannot reach a production service. Only an authorized local synthetic runner supplies the test port.

| Relative to apps/desktop/build/verified | Bytes | SHA-256 |
|---|---:|---|
| AAROGEN-DESKTOP-001.exe | 17,232,896 | C74A1649619ACDD446562A97E105F699807C8644B2811C62010D071F679FCD41 |
| AAROGEN-DESKTOP-001-setup.exe | 4,263,391 | 25B144737F78D7C05D9105204082F28457B30C7498B41BDBC306484B52E139EA |

Get-AuthenticodeSignature returned NotSigned for both and for the installed image. Get-FileHash SHA256 evidence also in SHA256SUMS.txt. Product AAROGEN Desktop Test 0.1.0. x64 application PE machine 8664, CompanyName AAROGEN. Installer PE 014C is an x86 NSIS bootstrapper with x64 payload. Installer CompanyName was blank. The installed HKCU record showed AAROGEN publisher, version 0.1.0 and the expected path. These metadata fields do not establish a signed publisher.

## Build and per-user lifecycle

From apps/desktop, npm run tauri -- build --debug --bundles nsis returned 0. Tauri fetched NSIS 3.13 and nsis-tauri-utils 0.6.1 from official tauri-apps releases and validated hashes. makensis /VERSION returned v3.13. D:\AarogenDev\desktop-target\debug\bundle\nsis\AAROGEN Desktop Test_0.1.0_x64-setup.exe was run in per-user mode with /S and /D=D:\AarogenDev\install-test-001. No previous registration or folder. Setup returned 0. The initial equality check failed. We checked all bytes against the package marker in tauri-utils 2.11.1 src/platform.rs lines 407–419. The only change was the three-byte suffix at decimal offset 13120400 of __TAURI_BUNDLE_TYPE_VAR_UNK to NSS, the official NSIS marker. A full binary comparison with this one expected marker substituted in memory passed. No executable was edited.

Installed aarogen-desktop.exe had 17,232,896 bytes and SHA-256 6CC5C28D613D8B5283C352131B6F2587B37ADA74B82370467DA783DE8E9951B3. It passed the isolated login and workspace flow. Ran only its registered uninstall.exe /S after checking path, registry, hash and folder contents. Exit 0. Application, test folder and HKCU registration absent afterward. Both archived build hashes rechecked. No MSI, production signature or public distribution.

## Storage

At 16:51 IST before test uninstall and final export, free space was 49,534,787,584 bytes on C and 156,389,306,368 bytes on D. Changes since initial audit were 4,593,135,616 and 2,461,278,208 bytes of additional occupied space respectively. These are machine-wide snapshots with unrelated system and test activity. See TOOLCHAIN for initial inventory and Microsoft paths. Logical file sizes, including any hard-linked files, were as follows.

| Path | Bytes |
|---|---:|
| C:\Users\hp\.rustup | 664,326,747 |
| C:\Users\hp\.cargo | 179,751,936 |
| C:\Users\hp\AppData\Local\tauri | 7,245,963 |
| D:\AarogenDev\cargo-cache | 372,678,151 |
| D:\AarogenDev\desktop-target | 1,836,655,286 |
| D:\AarogenDev\npm-cache | 197,189,501 |
| D:\AarogenDev\desktop-icons | 2,383,983 |
| apps/desktop/node_modules | 114,079,299 |
| apps/desktop/dist | 1,002,247 |
| apps/desktop/build | 21,496,475 |

The superseded staging binary under D:\AarogenDev\acceptance was removed after checking its exact hash. The stopped first run's partially removed synthetic temporary directory was cleaned up after verifying its identity, shutdown and absence of links. Only the two named files under build/verified are current.
