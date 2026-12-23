# NATIVE-ACCEPTANCE-001 artifacts

20 December 2026 · Local TEST ONLY · No distribution

Root `D:\AarogenDev\hp-local\artifacts\`. Prepend `AAROGEN-NATIVE-ACCEPTANCE-001-` to each filename after its directory. Earlier APKs, installers, signing keys and backups were preserved.

## Android 0.10.5+17

Package `com.aarogen.health`. Previous development version 0.10.4+16. The APK checks used Android Build Tools 36.0.0, `aapt dump badging <apk>` and `apksigner verify --verbose --print-certs <apk>`. V2 signatures verified. The TEST ONLY signer fingerprint is `A2307AE3A3574D5ADF8588357CE2F5D83D8A5CABD1DA1EA0F248331C49630E05`. No production origin was configured.

| File | Code | ABI | Bytes | SHA-256 |
|---|---:|---|---:|---|
| universal-TEST-ONLY.apk | 17 | ARMv7, ARM64, x86_64 | 176406665 | BCF6924CFDAABD44DA1FD65A04F245925DB4DC18FE0C0F973B1414ABDA9643FB |
| armeabi-v7a-TEST-ONLY.apk | 1017 | armeabi-v7a | 85510723 | 76F943628AF8333B9078809C705EC51E5D079E17D6DC5873266B475135910F28 |
| arm64-v8a-TEST-ONLY.apk | 2017 | arm64-v8a | 92655573 | A31D68516762596B6D87D37460DC507B238EF98942DE7FE9C139C3E2E41DCB8A |
| x86_64-TEST-ONLY.apk | 4017 | x86_64 | 94474198 | EA7EED323EA0071C3B740CE03B2352AAF7EF63F7E39CD7F09922D6255BABB9A6 |
| TEST-ONLY.aab | 17 | ARMv7, ARM64, x86_64 | 68211525 | D76AE84323780B98A1630E13EE26EAD3720E519208085E1B218305B9451EE200 |

The bundle passed JAR verification with a self-signed Android test certificate. Its fingerprint matches the APK signer. Native001Bundle.java checked package, version and ABI contents. Only the universal APK was installed from this table. Its expected screen with no configured origin is “App configuration is unavailable”. Separate installed test drivers exercised authenticated functionality. See measure25 and bundle25 in the [test report](AAROGEN_NATIVE_ACCEPTANCE_001_TEST_REPORT.md).

No physical ARM handset or Play installation was tested. The integration drivers are temporary debug packages with different entrypoints, a private test mailbox and short-lived certificates. Do not distribute them. The API 30 driver in combo21 had SHA-256 `C68CF99F9172ECCFD47AF460E958D02356961E49333AC3BDA046FD1ED6FF6911`. The rebuilt driver in combo22 and combo23 had SHA-256 `8FD4129AAE33E8F7A4E4F6972DE30C2FEC16D36DE095276CF979DEC5051ECE64`. The device hash matched the staged file.

## Windows x64 Tauri and WebView2

Unsigned TEST ONLY debug builds. Version metadata is synchronized in both npm files, the Cargo manifest, Cargo lockfile and tauri.conf.json. NSIS patches its copy of the executable with installer metadata, so installed and standalone byte counts agree but hashes differ. Installed path was `D:\AarogenDev\hp-local\na01-test-install\aarogen-desktop.exe`.

| File or installed version | Bytes | SHA-256 |
|---|---:|---|
| 0.4.6\DESKTOP.exe | 18044928 | 29E61B2311DCA99C5B03F78ED78D131BA09B1BEE5EAE00BE76826ECAC3722D2C |
| 0.4.6\DESKTOP-setup.exe | 4382301 | DF046EB8AB8C284529B37E90C61441CEEEAFE24DD703DAA773D31856E176CD90 |
| Installed 0.4.6 | 18044928 | E1358F4326383BEC101D64C382BF91548C241B7B9D5D197942EE5229CC8D7300 |
| 0.4.5\DESKTOP.exe | 18044928 | A62F0DA2A41AD9DF176C7C398362B1FB3FE6BBD31FB9AAE6DD07098954943BEA |
| 0.4.5\DESKTOP-setup.exe | 4383749 | 8A97B2DAD368F26A5760C548F5642033FDFBE91BBB024512809F4ECFB2D440B0 |
| Installed 0.4.5 | 18044928 | C303D55E3C54E6D9628FC5FF831CC76CFB596BDB24A8ABF7C87EA20EC4390896 |
| DESKTOP.exe · 0.4.4 | 18044416 | 35E4C5EE3800454DE07906BA573EAE13EC263E1B37FA9EF62E4674B7AFA24CE1 |
| DESKTOP-setup.exe · 0.4.4 | 4381801 | 75CBA1E0C2D344E21F2FDC941BDD637450F01982B0964F14F0FCC0D3299D7F15 |
| Installed 0.4.4 | 18044416 | 47BF994F2B191126AC3C4BB3C42FB36BD63785F9E177350B9731B649EC18C256 |

NSIS current-user installation used `/S /D=D:\AarogenDev\hp-local\na01-test-install`. All three installs exited 0. The 0.4.4 test uninstaller exited 0, the binary disappeared and the test registration was removed before installing 0.4.5. Avoid using 0.4.4 for settlement decisions. Its display can report an error after a successful database commit.

0.4.5 still showed 0.4.1 on screen. A verified copy of its installed EXE and uninstaller is retained in `0.4.5\installed` under the artifact root. The 0.4.6 current-user upgrade corrected the badge. Windows registration, file version, installed login screen and package metadata agree on 0.4.6. Use the versioned 0.4.6 directory for this TEST ONLY build.

## Clean source

The destination is `D:\AarogenDev\hp-local\AAROGEN-NATIVE-ACCEPTANCE-001-source.zip`. A companion `.zip.sha256` records the digest outside the archive. See the development checkpoint for the export result.

## Final clinical driver

The successful combo25 driver was `077CFF68395A09042DFFAECEDD7275174DA7EBC8DCB71A7BCB7699060535A730`. Its test-only endpoint expires. Rebuild a new test driver and certificate for subsequent rehearsals. The signed-in clinical test did not use the unconfigured distribution APK. The four APKs and both archived Windows versions were rehashed against the table on December 20.

## Isolated payment probes

The disposable x86_64 test drivers had SHA-256 `A6EFB5CFFD23DA8B939258FA2E70AA891FDDD8EA2D97E97F3A99BF7A4FBD3C07` (fault28) and `EA063ECCED877B9C4EAF7A0A5A87F5E98655392823669680B3A073BB06BEE895` (fault29). They use short-lived test trust and have a separate test entrypoint. Android changes after bundle25 were confined to the integration driver. The packaged Android app source and version are unchanged.
