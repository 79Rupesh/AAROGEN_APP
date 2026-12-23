# TEST ONLY. Run from medconnect-india with an unused D-drive output folder.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$OutputRoot)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
. .\scripts\Use-AarogenDev.ps1
$rel = [IO.Path]::GetFullPath($OutputRoot)
if ((Split-Path $rel) -ne $aarogenLocal -or (Split-Path $rel -Leaf) -notmatch '^release-001[-a-z0-9]*$') {
    throw 'Expected a fresh release-001 folder under D:\AarogenDev\hp-local'
}
$env:AAROGEN_COMPACT_DEBUG='1'
$env:Path="$env:JAVA_HOME\bin;$env:Path"
$mobile="$rel\src\apps\android"

if(Test-Path $rel){throw 'release path exists'}
New-Item -Type Directory -Path $rel,"$rel\packages","$rel\src","$rel\reports"|Out-Null
@'
from pathlib import Path
import sys,shutil
dest=Path(sys.argv[1])
p=Path("apps/android")
count=0
for part in ("lib","assets","test","integration_test","android/app/src","android/gradle","pubspec.yaml","pubspec.lock","analysis_options.yaml",".metadata","android/gradlew","android/gradlew.bat","android/build.gradle.kts","android/settings.gradle.kts","android/gradle.properties","android/app/build.gradle.kts","android/app/proguard-rules.pro"):
    entry=p/part
    assert entry.exists(),part
    for f in (entry.rglob("*") if entry.is_dir() else [entry]):
        if not f.is_file() or f.name=="GeneratedPluginRegistrant.java":continue
        assert not f.is_symlink() and f.suffix not in {".pem",".jks",".keystore",".env"}
        out=dest/f.relative_to(p)
        out.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(f,out)
        assert f.read_bytes()==out.read_bytes()
        count+=1
print("Mirror matched",count)
'@|python - $mobile
if($LASTEXITCODE){throw 'mirror'}

New-Item -Type Directory -Path "$rel\src\scripts"|Out-Null
Copy-Item -LiteralPath .\scripts\android007_tls_fixture.py -Destination "$rel\src\scripts\"
Push-Location $mobile
try {
    flutter.bat pub get --offline --enforce-lockfile
    if($LASTEXITCODE){throw 'Locked dependencies required'}
    flutter.bat analyze --no-pub
    if($LASTEXITCODE){throw 'Flutter analyzer'}
    flutter.bat test --no-pub --reporter expanded --concurrency=1
    if($LASTEXITCODE){throw 'Flutter tests'}
    $env:AAROGEN_PACKAGING_TEST='1'
    # Flutter must regenerate the plugin registrant for each build mode.
    foreach($mode in 'release','bundle','profile','debug'){
        if($mode -eq 'bundle'){
            flutter.bat build appbundle --release
            $path='build\app\outputs\bundle\release\app-release.aab'
        }else{
            flutter.bat build apk "--$mode"
            $path="build\app\outputs\flutter-apk\app-$mode.apk"
        }
        if($LASTEXITCODE){throw "Flutter build failed for $mode"}
        if((Get-FileHash pubspec.lock).Hash -ne (Get-FileHash "$PSScriptRoot\..\apps\android\pubspec.lock").Hash){
            throw 'Dependency changes require review'
        }
        $name=Split-Path $path -Leaf
        [IO.File]::Copy((Resolve-Path $path).Path,"$rel\packages\AAROGEN-0.10.6-18-TEST-ONLY-$name",$false)
    }
} finally {
    Pop-Location
    Remove-Item -LiteralPath Env:\AAROGEN_PACKAGING_TEST -ErrorAction SilentlyContinue
}
