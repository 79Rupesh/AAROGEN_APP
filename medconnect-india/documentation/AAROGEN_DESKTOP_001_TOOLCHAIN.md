# Windows development toolchain

13 December 2026 IST. Start free bytes C 54,127,923,200 and D 158,850,584,576. Estimated total downloads 4–8 GB and working space including caches 15–25 GB. The initial bootstrapper processes were already underway when the additional estimate and D drive requirements arrived. No replacement installation. Microsoft setup was the only admin-approved operation. No UAC bypass, system security setting change, reboot, IDE, unrelated workload or WebView2 reinstall.

| Component | Observed version and location |
|---|---|
| Windows package manager | WinGet 1.30.320, verified both installer hashes |
| Microsoft C++ Build Tools | Microsoft.VisualStudio.2022.BuildTools package 17.14.46. vswhere installationVersion 17.14.37930.15 under C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools |
| Compiler | VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\cl.exe product 14.44.35230.0 |
| Windows SDK | C:\Program Files (x86)\Windows Kits\10, Lib\10.0.26100.0 x64 kernel32 and UCRT, bin\10.0.26100.0\x64\rc.exe |
| Existing WebView2 | C:\Program Files (x86)\Microsoft\EdgeWebView\Application\158.0.4370.61\msedgewebview2.exe |
| Rust | Rustup 1.29.3, Stable rustc 1.100.1 and Cargo 1.100.1, x86_64-pc-windows-msvc, LLVM 23.1.5. C:\Users\hp\.cargo\bin and C:\Users\hp\.rustup\toolchains\stable-x86_64-pc-windows-msvc |
| Rust QA | rustfmt 1.11.0-stable and Clippy 0.1.100 via rustup component add rustfmt clippy |
| Existing JS runtime | Node 24.19.0, npm 11.17.0 |
| Desktop JS | apps/desktop/node_modules, Tauri CLI 2.13.1 and API 2.13.0, React and React DOM 19.3.1, Vite 7.3.8, TypeScript 5.9.3, Vitest 4.1.12, lucide-react 0.474.0 |

Installation commands in PowerShell, already executed. No need to rerun on this machine.

```powershell
winget install --id Microsoft.VisualStudio.2022.BuildTools --exact --source winget --silent --accept-source-agreements --accept-package-agreements --override "--quiet --wait --norestart --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
winget install --id Rustlang.Rustup --exact --source winget --silent --accept-source-agreements --accept-package-agreements --override "-y --default-toolchain stable-x86_64-pc-windows-msvc --profile minimal"
```

Both WinGet installations exited 0. Only the VCTools workload and its recommended components were selected. Microsoft setup completed at 16:07 IST. Rust setup completed by 16:10. A TEST ONLY program compiled with rustc, linked and ran on x64 MSVC. Keep Cargo and npm caches isolated from the Android and database tools. npm install --ignore-scripts --no-audit --no-fund used registry.npmjs.org, with zero other resolved hosts in package-lock.json. No package registry audit submissions. Generated only the Windows ICO and PNG in the project. Intermediate icons were produced on D by the Tauri CLI.

Logical file sizes after setup include 3,584,794,800 bytes in BuildTools, 182,854,541 in the Microsoft installer, 1,808,593,939 in Windows Kits, 1,320,086,885 in the Microsoft package cache, 197,185,174 in the D npm cache, 2,383,983 in D intermediate icons, 114,079,299 in desktop node_modules. Shared directories and hard links mean these totals are not net allocation. See INSTALLER_BUILD for later measurements.

Reference links for maintainers include [Tauri prerequisites](https://v2.tauri.app/start/prerequisites/), [Tauri Windows installers](https://v2.tauri.app/distribute/windows-installer/), [Cargo build environment](https://doc.rust-lang.org/cargo/reference/environment-variables.html) and [Windows user protection](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata).
