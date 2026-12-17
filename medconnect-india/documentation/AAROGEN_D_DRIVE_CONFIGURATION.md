# AAROGEN development storage on D

15 December 2026 · Per PowerShell process only

From the canonical medconnect-india directory, dot-source the profile in a fresh PowerShell terminal. This is an opt-in profile. An IDE launched before the shell will retain its previous settings.

```powershell
. .\scripts\Use-AarogenDev.ps1
```

The script uses `D:\AarogenDev\hp-local\storage-001` for new build activity. This private parent allows the owner, SYSTEM and administrators. It avoids the inherited Modify access for Authenticated Users observed on D:\AarogenDev and older shared caches. The earlier D folders are retained. No registry write, system TEMP change, permanent PATH edit or shared SDK move was made.

| Setting | Location and reason |
| --- | --- |
| GRADLE_USER_HOME | storage-001\gradle. Copied only modules-2 and the project's 9.5.0-bin wrapper, omitting locks, gc.properties and partial downloads. No daemon or transformed cache copied |
| ANDROID_HOME | C:\Users\hp\AppData\Local\Android\Sdk. Preserve the installed SDK. D:\AarogenDev\Android is unnecessary |
| ANDROID_AVD_HOME | C:\Users\hp\.android\avd. Both original descriptors remain visible. The test AVD data is on D through its existing junction |
| PUB_CACHE | storage-001\pub-cache. Hosted packages and hashes only. Global activations, credentials and Pub scratch data are not transferred |
| Flutter | Existing D:\downloads\flutter_windows_3.50.2-stable\flutter. No second SDK or Flutter folder needed |
| CARGO_HOME and RUSTUP_HOME | storage-001\cargo-cache for package metadata and crate archives, hp-local\dev\rustup for the working toolchain. The existing .cargo junction supplies command shims. No Cargo credentials copied |
| CARGO_TARGET_DIR | storage-001\desktop-target for future artifacts. The existing D:\AarogenDev\desktop-target is retained without reusing untrusted compiled objects |
| npm_config_cache and PIP_CACHE_DIR | storage-001\npm-cache and storage-001\pip-cache. Existing offline sources on C stay available in an unmodified shell. The D npm content cache was selected for seeding. pip starts with an empty project-specific cache |
| TEMP, TMP, TMPDIR | storage-001\temp within the project shell only. Use storage-001\test-databases for new parity test subprocesses. Never redirect PGDATA |
| Artifacts and downloads | Keep the existing hp-local\artifacts. Use storage-001\downloads for approved new development packages |
| Docker, DockerData and WSL | See the [installation report](AAROGEN_WSL_DOCKER_INSTALLATION.md). No VM disk is in use |

Gradle is limited to two workers, a 1536 MiB JVM, no parallel project builds and no persistent daemon requested. Cargo uses two jobs. The profile does not change unrelated processes. On this 8 GiB host, run one heavy operation at a time and check free RAM before an emulator or build.

To isolate database scratch in a fresh project shell, use the following before invoking an approved disposable runner.

```powershell
$env:TEMP = Join-Path $aarogenProfileRoot 'test-databases'
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
```

The inspected development process initially had none of the nine requested overrides. The profile resolved all nine to existing paths in a new shell. Android emulator -list-avds returned both devices. The offline wrapper reported Gradle 9.5.0 using JetBrains JVM 25.0.4 with a native-access warning. rustc and Cargo were 1.100.1 using stable-x86_64-pc-windows-msvc. npm config get cache and python -m pip cache dir returned the private D paths. CLI discovery also confirmed Flutter 3.50.2, Dart 3.14.2, ADB 37.0.1, Python 3.14.6, Node 24.19.0, npm 11.17.0, PostgreSQL 18.4 and Nginx 1.30.9. Version probes do not certify a release build.

Configuration references include [Gradle cache transfer](https://docs.gradle.org/current/userguide/dependency_caching.html), [Android variables](https://developer.android.com/tools/variables), [Pub variables](https://dart.dev/tools/pub/environment-variables), [Cargo variables](https://doc.rust-lang.org/cargo/reference/environment-variables.html), [npm cache](https://docs.npmjs.com/cli/v11/using-npm/config/) and [pip caching](https://pip.pypa.io/en/stable/topics/caching/).
