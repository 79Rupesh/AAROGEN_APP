# AAROGEN Desktop 0.4.8 · TEST ONLY

Windows x64 development workspace for authorized laboratory staff. All user and business operations go to the existing FastAPI sandbox. No production host, database credential, workstation key or clinical signing integration is included. Use a dedicated test Windows user and synthetic fixtures. An ordinary launch has no server. The disposable acceptance harness supplies a temporary loopback port. Each launch requires login.

From medconnect-india in PowerShell on this workstation, reuse the installed tools. For prerequisites and measured disk usage see documentation/AAROGEN_DESKTOP_001_TOOLCHAIN.md.

```powershell
$env:Path="$env:USERPROFILE\.cargo\bin;$env:Path"
$env:CARGO_HOME="D:\AarogenDev\cargo-cache"
$env:CARGO_TARGET_DIR="D:\AarogenDev\desktop-target"
$env:CARGO_BUILD_JOBS="2"
$env:npm_config_cache="D:\AarogenDev\npm-cache"
$env:npm_config_audit="false"
Set-Location apps/desktop
# On a clean checkout only
npm.cmd ci --ignore-scripts --no-audit --no-fund --registry=https://registry.npmjs.org/
npm.cmd test
npm.cmd run build
cargo.exe test --locked --manifest-path src-tauri/Cargo.toml --features custom-protocol
npm.cmd run tauri -- build --debug --bundles nsis
Set-Location ../..
```

## Isolated acceptance

The existing backend and frontend test dependencies, PostgreSQL binaries and WebView2 must be present. Run from medconnect-india in a dedicated test shell. Use only the locally built executable. The WebView2 diagnostic port is process-specific and temporarily reachable by other local processes. Close other applications with access to the test profile. The native harness uses generated credentials over private pipes. It neither needs nor accepts a production API address. Use the supplied --lab002 runner for a disposable database. The harness deliberately revokes a synthetic session and tests loss of its local test server.

```powershell
$env:PG_BINDIR="D:\Program Files\PostgreSQL\18\bin"
$env:AAROGEN_DESKTOP001_ONLY="1"
$env:AAROGEN_DESKTOP_TEST_EXE=Join-Path $env:CARGO_TARGET_DIR 'debug\aarogen-desktop.exe'
python -u backend-nest/test/run_parity.py --lab002
```

For browser-only component tests run node frontend/e2e/desktop001-ui.mjs after npm run build. These use synthetic IPC responses. For backend-only checks use PYTEST_ADDOPTS="-k contracts" with the disposable desktop runner. Clear that filter before native checks. Do not use production accounts or distribute these binaries. See documentation/AAROGEN_DESKTOP_001_CLOSURE.md for actual execution status.
