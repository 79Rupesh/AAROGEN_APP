# RELEASE-001 · Windows desktop

**0.4.8 · TEST ONLY · unsigned · x64**. Identity `in.aarogen.desktop.test`. Source in apps/desktop, including src-tauri/tauri.conf.json, icons/icon.ico, capabilities, src/lib.rs, src/security.rs and src/api.rs. The Tauri application retains its restricted window, native IPC, CSP, protected vault and offline default. Test HTTP and TLS injection require debug assertions. A release binary cannot use this harness as a clinical endpoint.

## Reproduce

Use scripts/Use-AarogenDev.ps1. The build used the existing Microsoft C++ toolchain, Rust 1.100.1, Node 24.19.0, locked packages, a D drive Cargo target, one Cargo build job and the installed WebView2 runtime 159.0.4402.72. NSIS skips runtime installation. Provision WebView2 independently on any new test host.

Run in apps/desktop. Each command exited 0. For MSI use a temporary JSON file containing `{"bundle":{"useLocalToolsDir":true}}` as $cfg.

```powershell
npm.cmd test
npm.cmd run build
cargo.exe test --locked --manifest-path src-tauri/Cargo.toml --features custom-protocol
cargo.exe clippy --locked --manifest-path src-tauri/Cargo.toml --features custom-protocol --all-targets -- -D warnings
npm.cmd run tauri -- build --debug --bundles nsis --no-sign
npm.cmd run tauri -- build --bundles nsis --no-sign
npm.cmd run tauri -- bundle --config $cfg --bundles msi --no-sign
```

Five Vitest tests and ten Rust tests passed. The compiled executable, NSIS and MSI product versions were checked. Windows Installer read-only queries returned AAROGEN Desktop Test, AAROGEN, 0.4.8. Get-AuthenticodeSignature returned NotSigned for all five outputs. See [manifest](AAROGEN_RELEASE_001_ARTIFACT_MANIFEST.json).

## Installation evidence

The only installation touched was the current user's known synthetic path `D:\AarogenDev\hp-local\na01-test-install`. Previous 0.4.7 binaries were copied and compared under release-001/prior-0.4.7. NSIS used /S and /D with this absolute directory. The test checked HKCU display name, directory and version, program shortcut, product version and executable bytes. Only the Tauri installation marker changed from UNK to NSS. Installed hashes consequently differ from loose EXEs.

| Procedure | Observation |
|---|---|
| 0.4.7 to debug 0.4.8 | Passed, previous install SHA-256 41EBF724EEABC7E735F4C7856D085136AD0B01A6880924B9246D174D6E7953C6 |
| Uninstall, fresh debug install, later reinstall | Passed, no executable, shortcut or HKCU entry after uninstall. Installed SHA-256 0199AFB882E1BF4AE6A6F18B3DCED49088C8308B5F27EADE0631DF9FAC41E12A |
| Installed debug desktop acceptance | Three passed. Verified version badge, sign-in, workspace roles, booking, inbox, token rotation, logout, switch, suspension, revocation, branch denial, offline/privacy and synthetic financial controls. |
| Release NSIS installation | Passed, installed SHA-256 9578ACE255CB8385B26C9C9060A8CFCDEC46D99E38EF7EFD20798D84ADC47490 |
| Release restart | Two responsive TEST ONLY windows using a separate WebView data directory. Both closed normally with exit 0. Release NSIS uninstalled cleanly. Debug test installation left for the authorized harness. |
| MSI | Package metadata inspected only. Machine installation, upgrade, repair and rollback require an isolated approved workstation. |

No authorized publisher certificate, trusted timestamp, managed deployment, independent endpoint-security review or second clinical workstation. Do not distribute for patient care.
