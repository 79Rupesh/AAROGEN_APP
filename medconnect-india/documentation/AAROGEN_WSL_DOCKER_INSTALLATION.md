# AAROGEN WSL and Docker installation

15 December 2026 · BLOCKED

The previous attempts were cancelled by Windows. The owner supplied new and separate approvals this turn for Microsoft WSL 2 with the required Virtual Machine Platform and the verified Docker installer. Windows still reported no installed WSL and no running engine. An initial PowerShell parsing error was corrected before any Docker installer was launched. Each component then had a single actual elevation request. Windows reported cancellation on both. Neither operation was repeated. No restart, license acceptance or subscription was performed.

| Item | Evidence |
| --- | --- |
| WSL | Microsoft Windows signature valid. System32 wsl.exe --status exit 50 before and after the attempt. No distribution installed. D:\AarogenDev\WSL is a proposed location only |
| Docker | D:\AarogenDev\bifix\DockerDesktopInstaller.exe, 4.102.0.247973, 605,010,864 bytes. Authenticode Valid, Docker Inc. SHA-256 2316010b90643b9b762b57bb3b1711994a1b508478513d24cb63d6b24a9e2862 |
| Target | D:\AarogenDev\Docker and D:\AarogenDev\DockerData were created with restricted access and verified empty. No application or VHDX was installed there |
| Existing CLI | D:\AarogenDev\hp-local\docker-cli\bin\docker.exe reported client 29.10.1. Compose v5.8.1. Explicit local named-pipe version and info probes returned 1. No engine |
| Memory | Physical 8 GiB and 7.65 GiB visible. Initial free memory 0.88 GiB. No concurrent heavy build or emulator requested. No .wslconfig changes. Verify memory headroom before considering a Linux build |

The attempted arguments below are an audit record. New privileged attempts require a fresh decision. The [Microsoft WSL command reference](https://learn.microsoft.com/en-us/windows/wsl/basic-commands) distinguishes platform installation from distribution location. The [Docker Windows guide](https://docs.docker.com/desktop/setup/install/windows-install/) documents the all-users program and WSL disk options. Mandatory Windows components keep their supported locations. No generic Linux distribution is required for this platform-only request.

```text
wsl.exe --install --no-distribution --web-download
DockerDesktopInstaller.exe install --backend=wsl-2 --installation-dir=D:\AarogenDev\Docker --wsl-default-data-root=D:\AarogenDev\DockerData
```

Before any future installation, revalidate the publisher and supported path ACLs. Keep program binaries protected against modification by untrusted accounts. The owner must review any license and any restart separately. Verify WSL version and status, local Docker server version, Compose plugin version and actual VHDX location before running acceptance. Do not copy a running disk or attach existing data.
