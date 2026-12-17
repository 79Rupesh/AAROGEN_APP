# AAROGEN STAGING RUNTIME REPORT

15 December 2026 · TEST ONLY · Production BLOCKED

## Host audit and installation

Windows 11 Pro x64 build 26300, about 8 GB RAM. The first storage check measured 37.6 GiB free on C and 146.1 GiB on D. Existing PostgreSQL binaries were under `D:\Program Files\PostgreSQL\18\bin`. Python 3.14.6, Node 24.19.0, Cargo 1.100.1, the existing Flutter and Android SDK, WebView2 and the D-drive Rust and npm caches were reused. Hardware virtualization flags were inconclusive with a hypervisor already present.

Before download, the estimates communicated were 3–6 MB download and 15–30 MB disk for [portable Nginx](https://nginx.org/en/download.html), and 1–3 GB download and 12–25 GB including future images for [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) and [Microsoft WSL](https://learn.microsoft.com/en-us/windows/wsl/basic-commands). The owner separately approved tools and limited elevation. No restart was performed.

| Tool | Observed evidence |
| --- | --- |
| Nginx | D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe. Official ZIP 2,777,101 bytes. SHA-256 db2abd0f1a9fcee92a07ecaeb929a721fe40efe1171ea8cecb3317297791559a. Version 1.30.9 |
| WSL | Administrator launch of wsl.exe --install --no-distribution --web-download was cancelled by Windows UAC, exit 1. No bypass. wsl --status exit 50 |
| Docker Desktop | D:\AarogenDev\bifix\DockerDesktopInstaller.exe, 4.102.0.247973, 605010864 bytes. Valid Docker Inc Authenticode. SHA-256 2316010B90643B9B762B57BB3B1711994A1B508478513D24CB63D6B24A9E2862. HTTPS download interrupted and resumed. Per-user setup exit 0 |
| CLI and Compose | Initially installed in %LOCALAPPDATA%\Programs\DockerDesktop\resources. See relocation below. CLI 29.10.1. Compose 5.8.1. No license was accepted for the owner. No image or external service activation |

## Relocation after the storage request

At the start of relocation, C reported 32.746 GiB free and D 145.339 GiB. A new D:\AarogenDev\hp-local directory limits access to the owner, local administrators and SYSTEM. Subsequent sandbox temp files and disposable databases use its tmp directory. The existing SDK locations, production services, keys, PostgreSQL installation and verified APKs were preserved.

The [Docker installation guide](https://docs.docker.com/desktop/setup/install/windows-install/) distinguishes per-user and all-users setups. The owner approved uninstalling only today's unused per-user setup in order to change installation mode. The registered install matched the Docker Inc signature, version and location. There was no running Docker process, older data in the checked folders or VM disk. The CLI and Compose executables were copied and hash-matched to D before the uninstall. The registered per-user uninstaller returned 0. The new administrator launch was cancelled by Windows. **Docker Desktop is now absent**. WSL setup also returned Windows cancellation on the authorized second attempt. No automatic restart or UAC bypass was attempted.

The following commands describe the cancelled operations. The Windows feature uses its system-managed location. A D-only application target and WSL image data target were requested. The setup executable is retained for the owner. Confirm its recorded hash and Authenticode before any approved retry.

```powershell
Start-Process -FilePath "$env:SystemRoot\System32\wsl.exe" -ArgumentList '--install','--no-distribution','--web-download' -Verb RunAs -Wait
Start-Process -FilePath 'D:\AarogenDev\bifix\DockerDesktopInstaller.exe' -ArgumentList 'install --quiet --backend=wsl-2 --installation-dir="D:\Program Files\Docker\Docker" --wsl-default-data-root=D:\AarogenDev\hp-local\docker-data' -Verb RunAs -Wait
```

Post-move evidence from `D:\AarogenDev\hp-local\docker-cli` includes verified CLI 29.10.1 and Compose 5.8.1. Revalidation exited 0, Linux engine pipe lookup exited 1 and wsl --status exited 50. The standalone binaries are available by full path.

The [Android AVD manager](https://developer.android.com/tools/avdmanager) failed to move the stopped emulator between volumes. No source was lost. A checked copy to D and NTFS junction preserved its path. For the AAROGEN AVD, 44 files totalling 15,274,028,129 logical bytes matched SHA-256 twice. The sparse image size is not the free-space change. The independent Medium_Phone AVD was untouched. Rustup and Cargo moved with 168 and 16 file hashes verified twice, respectively. rustc and cargo reported 1.100.1. The [Rust installation](https://rust-lang.github.io/rustup/installation/index.html) uses the same paths through the junctions. All relocation destinations are below D:\AarogenDev\hp-local\dev. See the checkpoint for final measurements.

## Container boundary

```powershell
DockerDesktopInstaller.exe install --user --quiet --backend=wsl-2 --wsl-default-data-root=D:\AarogenDev\bifix\docker-data
docker-compose.exe --project-name aarogen-bifix-audit -f infrastructure/docker/docker-compose.staging.yml config --quiet
docker.exe --host npipe:////./pipe/dockerDesktopLinuxEngine info --format '{{.ServerVersion}}'
wsl.exe --status
```

The config check used random process-local values for POSTGRES_ADMIN_PASSWORD, POSTGRES_MIGRATOR_PASSWORD, POSTGRES_APP_PASSWORD, POSTGRES_READER_PASSWORD, POSTGRES_WORKER_PASSWORD, REDIS_PASSWORD, SECRET_KEY, OTP_PEPPER, G2_TEST_SOURCE_KEY and G2_TEST_ACK_KEY. TEST_ONLY_CERT_DIR was a local placeholder for configuration validation. Actual test TLS material was generated only under temporary directories. Config exit 0. Engine probe exit 1 with no Linux named pipe. Image builds, volume initialization, Compose service ordering and internal DNS remain BLOCKED.

Compose gives the PostgreSQL, migration, API, worker and Nest processes a shared network namespace. PostgreSQL listens only on that namespace's loopback, preserving the existing sandbox guard. Redis has a separate internal network. No data, API, worker or Nest port is published. Only the Nginx host bindings are exposed on 127.0.0.1. For a future container rehearsal, use a new project name, fresh random hex credentials, distinct 32-byte gateway secrets encoded as hex and a private ephemeral certificate directory. Do not reuse an older volume.

## Native Windows alternative

The real disposable test uses `backend-nest/test/run_parity.py` and `backend/tests/integration_stage.py`. PostgreSQL, FastAPI, Nest, Vite preview, Next start and Nginx are real processes. The Windows runner substitutes scoped ports and temporary certificate and PID paths. The [edge report](AAROGEN_NGINX_HTTPS_ACCEPTANCE.md) records observed coverage. Live Redis was absent. Cleanup stops only the processes the runner launched.

## 15 December storage verification

After restoring the verified app and shutting down the emulator, C had 60.14 GiB free and D had 119.29 GiB free. C gained about 27.39 GiB compared with the start of relocation. These readings include changes to temporary files and ordinary Windows activity. Eight development directories were observed below `D:\AarogenDev\hp-local\dev`. Alongside cargo, rustup and test-avd, the five generated Android directories are android-app-build, test-cache, abi-packages, abi-source and flutter-build. The original build and .dart_tool entries resolve to those D targets. The two verified desktop files are also preserved under `D:\AarogenDev\hp-local\artifacts`. Shared SDK installations remain at their existing paths. The user's PostgreSQL databases, backups, clinical keys and older builds were left in place.
