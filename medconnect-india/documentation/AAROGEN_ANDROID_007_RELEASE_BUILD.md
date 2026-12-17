# ANDROID-007 | Non-production release verification

The packaging exercise is deliberately offline at runtime. apps/android/android/app/build.gradle.kts permits the existing Android debug test signer for the release variant only with AAROGEN_PACKAGING_TEST=1 and no AAROGEN_ Dart definitions. This is an explicitly unconfigured artifact. AppConfig and lib/main.dart leave it on a configuration error. Do not distribute it. No production keystore was provisioned.

The project retains isMinifyEnabled and isShrinkResources, the optimized default file and proguard-rules.pro keep rules for Flutter, the Kotlin bridges, secure storage, scanner and ML Kit. The build commands request Dart obfuscation and write symbols to the excluded build/private-symbols directories. Save authorized release symbols in restricted storage with a version and hash. Review R8 mappings and test libraries with a signed build before adjusting keep rules. Obfuscation is not an access control. See [Android shrink and optimize](https://developer.android.com/build/shrink-code).

## Reproduction

Fresh Windows shell for each invocation from medconnect-india, using the SDK settings in APK_BUILD. The only non-production signing key used for packaging is the local Android test key.

```powershell
$env:AAROGEN_PACKAGING_TEST='1'
$env:GRADLE_OPTS+=' -Dorg.gradle.internal.http.connectionTimeout=15000 -Dorg.gradle.internal.http.socketTimeout=20000'
Set-Location apps/android
flutter build apk --release --split-per-abi --obfuscate --split-debug-info=build/private-symbols/apk
```

```powershell
$env:AAROGEN_PACKAGING_TEST='1'
$env:GRADLE_OPTS+=' -Dorg.gradle.internal.http.connectionTimeout=15000 -Dorg.gradle.internal.http.socketTimeout=20000'
Set-Location apps/android
flutter build appbundle --release --obfuscate --split-debug-info=build/private-symbols/bundle
```

## Evidence

Initial split APK command with --no-pub exited 1 during compileReleaseJavaWithJavac. The generated debug plugin registrant still referenced integration_test. In this Flutter SDK the release-aware tooling regeneration is skipped when pub is skipped. Running the normal build regenerated the registrant without the integration-test dependency. The pre-build and post-resolution pubspec.lock SHA-256 remained 5B8004964F13B62AB83538E563BA0EFD85E5B7A605A52D09E14267CF57274AE7. Eight newer packages were reported outside constraints. No dependency was upgraded. Before using --no-pub for debug or testing again, restore the development registrant with flutter pub get --offline --enforce-lockfile.

The next build reached R8 and exited 1. The project-wide io.flutter.** keep rule forced an optional Play Core loader and split application into this single-module app. There are no declared deferred components, dynamic features, deferred Dart imports or split application. Narrowed just that keep rule to allow R8 to discard FlutterPlayStoreSplitApplication and PlayStoreDeferredComponentManager plus nested types. App, bridge, plugin, ML Kit, scanner and secure storage keep rules remain in place. No new warning suppressions, old Play Core dependency or R8 disablement. Revisit these exclusions if the distribution model changes.

The split release build completed with exit 0 in 124.9 s. All APKs are com.aarogen.health 0.9.0 minSdk 24. Flutter offsets the base version code 10 for ABI releases. Results are in apps/android/build/verified/ANDROID-007-test-only/. All sizes are archive bytes.

| File | Code | Bytes | SHA-256 |
|---|---:|---:|---|
| app-arm64-v8a-release.apk | 2010 | 27057811 | 4B9D168A60F57637F46D84CBBDDD7A65B4C6A0BA3ED5D8D8E15C54F92FB4CE26 |
| app-armeabi-v7a-release.apk | 1010 | 23107847 | 820B02FA5B61ADDE102F7BC18667C7364C0C62AB2E5E007A30811F46E9150626 |
| app-x86_64-release.apk | 4010 | 29351573 | 6556F01FD65BB0F85C21DE03EC24624F26EB6F8DAD7AA32AE47E1430BEAF23D5 |
| app-release.aab | 10 | 64033798 | B91C724B7C7D19945548F01023EC0B1CB985818A8B5DC5D67F3C6125792FFE82 |

Build Tools 36.0.0 aapt and apksigner verify --verbose --print-certs passed for all three APKs. The v2 signer was CN=Android Debug. The first archive review looked for the literal source path of the XML. Resource shrinking renamed it. scripts/android007_apk_review.py now follows the compiled manifest resource ID via aapt2 dump resources and checks the packaged network configuration with aapt dump xmltree. All three release scans passed with debugging absent, cleartext disabled, no debug domain configuration, backup off and no flagged private signatures. Both debug artifacts passed a recheck of their restricted local exceptions.

Gradle produced usage, seeds, configuration, resource and mapping outputs in build/app/outputs/mapping/release. Obfuscation produced separate ARM, ARM64 and x64 symbols. Flutter warned about intermediate ELF DWARF sections. Android NDK 28.2.13676358 llvm-readelf -S -W on libapp.so and libflutter.so extracted temporarily from all three final APKs showed no .debug_info, .zdebug_info or .symtab. No standalone symbol files were found in these APKs. These are scoped checks. Keep build outputs, private mappings and symbols restricted and out of the clean source.

The bundle build exited 0 in 149.9 s. Local JDK jarsigner -verify and keytool -printcert -jarfile confirmed the signed test archive and Android Debug identity. The AAB passed ZIP CRC and ABI checks. Decoding the packaged base/manifest/AndroidManifest.xml protobuf confirmed com.aarogen.health, 0.9.0, code 10, backup false and debuggable absent. The bundle contains R8 mapping metadata. Keep the whole bundle in the private test directory. No public upload or direct AAB installation. No official delivery/download estimate or bundletool device install was made.

**BLOCKED for functional release acceptance.** The staging team needs to approve HTTPS origins, certificates, the full current and backup AAROGEN_SPKI_PINS set, AAROGEN_SIGNING_CERT_SHA256 from the installed signing key and server-side risk policy. Never embed a private key in a Dart definition. AppConfig refuses local modes outside debug and prohibits the separate sandbox booking and PHR origins in staging and production. The test signing gate also rejects configured builds. A separate approved signing setup is required. No debug HTTP exception was added to release.

A configured test release still needs end-to-end login, MFA, encrypted document rendering, biometric, camera, clinical and notification tests including post-R8 behavior. Device-specific bundle installation must use supported bundle tooling and an approved signer. No AAB was installed directly or uploaded.
