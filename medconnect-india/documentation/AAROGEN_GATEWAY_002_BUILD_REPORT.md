# AAROGEN GATEWAY 002 BUILD REPORT

13 December 2026 · TEST ONLY · Production BLOCKED

## X · Windows artifacts

PowerShell in `apps/desktop` with the installed Rust toolchain, Tauri CLI, Microsoft tools and local D-drive caches. The output target is `D:\AarogenDev\desktop-target`. The artifacts are separate copies in `apps/desktop/build/verified/`.

```powershell
npm.cmd run tauri -- build --debug --bundles nsis -- --offline
```

Both final builds exited 0. Format below is filename, bytes, product version, PE machine, Authenticode status and full SHA-256. 8664 identifies x64. 014C identifies the NSIS bootstrapper for the x64 payload. Both packages are unsigned TEST ONLY artifacts.

```
AAROGEN-DESKTOP-002-FIX.exe 17661952 0.2.1 8664 NotSigned C65CE5D27248800BB17D9C17D6D07BC1538640908E1CBC4DD80C41DBBBD16990
AAROGEN-DESKTOP-002-FIX-setup.exe 4323469 0.2.1 014C NotSigned B5B98C62A6A0231B7D08221EBD46B8A4172C0C58B38AB334B1B68F6CCBE893F0
AAROGEN-GATEWAY-002-DESKTOP.exe 17774592 0.3.0 8664 NotSigned 02A6FEAC3ADF45C257B317ACCD89F1932C990231759B484ED4C987DA913FE2C0
AAROGEN-GATEWAY-002-DESKTOP-setup.exe 4344788 0.3.0 014C NotSigned 9C92082086FE0646563995F105E97C054F7785E96EDF3CC2C96B81D5B1AB88D4
```

Each installer ran in current-user mode in a fresh D-drive test directory. The launcher confirmed the installed product version from the per-user uninstall entry. Both installed binaries matched their original EXE after Tauri's three differing bundle-marker bytes. WebView2 launched in the actual installed application, using a dedicated temporary profile and the synthetic loopback booking API. No administrator privileges or security exclusions were requested for test installation.

## Preserved previous artifacts

```
AAROGEN-DESKTOP-002.exe 17606144 11D34C77CAF1B52FED63F8C9349967360A4E2BCC88614EDF3EAD3780943817D9
AAROGEN-DESKTOP-002-setup.exe 4309341 5479B250957578C64DAEBE4D150AD4016BE38B51778C4341AB976FC4866BF82B
apps/android/build/verified/AAROGEN-ANDROID-007-FIX-02-debug.apk 189375318 c6addf635d09e15ef0602e36355eaca78be6b3fbf6a22881cb87cd1c8e577f1c
```

## Python distribution

```powershell
python scripts/package_gateway002.py ../AAROGEN-GATEWAY-002-TEST-ONLY.pyz
python ../AAROGEN-GATEWAY-002-TEST-ONLY.pyz --profile ASTM-TEST-1
python ../AAROGEN-GATEWAY-002-TEST-ONLY.pyz --profile HL7-TEST-1
```

All three commands exited 0. File size 17200 bytes, SHA-256 `42f4d78c7df959f087a86fe868afad8b887582b5ca2fca93c4c6dca4c6976e81`. The package uses an explicit source list, normalized text and fixed ZIP metadata. The two profiles each validated one synthetic observation offline. The entry point is an offline simulator. The delivery and DPAPI modules are a library. This artifact does not automatically enroll, sync, run a Windows service or operate hardware.

Tested using Windows x64, Python 3.14.6 and `lab-gateway/requirements-gateway002.lock`. No dependency wheels are bundled. The booking test app also needs `backend/requirements-gateway002-test.txt` and the gateway package directory on PYTHONPATH, which the disposable runner sets. Requirements were satisfied by the existing environment.

The configuration is a typed Scope with UUID lab, site, gateway and credential. A worker additionally needs a current-user protected Identity, the separately trusted acknowledgment public key, private queue directory and a local test API port. See [enrollment](AAROGEN_GATEWAY_002_DEVICE_SECURITY.md), [queue recovery](AAROGEN_GATEWAY_002_LOCAL_QUEUE.md) and [delivery](AAROGEN_GATEWAY_002_SYNCHRONIZATION.md). Stop the test process to end the simulator. Re-open the same scoped outbox and key after an interruption. No remote address, production key, inbound port or service installation is configured.

## Installation cleanup

Both per-user NSIS test uninstalls returned 0. The checked installation paths `D:\AarogenDev\install-fix002` and `D:\AarogenDev\install-g2` and the corresponding HKCU uninstall entry were absent after their respective tests. The copies under `build/verified` are preserved. The Android test installer was temporary. The original FIX-02 APK was restored and the installed package digest independently matched the preserved file after testing. No physical phone was targeted.

## Source export

From the project root, after updating the checkpoint and the 21 handover records

```powershell
python scripts/test_export_clean_source.py
python scripts/export_clean_source.py --out ../AAROGEN-GATEWAY-002-source.zip
python scripts/check_gateway002_export.py ../AAROGEN-GATEWAY-002-source.zip
```

The export is source-only. It excludes executables, APKs, private credentials, queue data, dumps, live data and test logs by path, extension and file signatures. The checker tests archive integrity, required sources and branding, unsafe names, duplicate paths and common secret formats. The final byte count, member count, check result and SHA-256 are recorded after packaging in the workspace [checkpoint](AAROGEN_DEVELOPMENT_CHECKPOINT.md). The archived checkpoint necessarily predates the digest of its own archive. Keep binaries and simulator separate from the source ZIP.
