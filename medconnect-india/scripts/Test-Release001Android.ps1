# Validate the four unconfigured ANDROID TEST ONLY packages, without modifying an APK.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$OutputRoot)
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
. .\scripts\Use-AarogenDev.ps1
$rel=(Resolve-Path -LiteralPath $OutputRoot -ErrorAction Stop).Path
$env:Path="$env:JAVA_HOME\bin;$env:Path"
$env:PYTHONDONTWRITEBYTECODE='1'

$bt="$env:ANDROID_HOME\build-tools\36.0.0"
$cert=$null
foreach($mode in 'debug','profile','release'){
 $apk="$rel\packages\AAROGEN-0.10.6-18-TEST-ONLY-app-$mode.apk"
 if(!(Test-Path -LiteralPath $apk)){throw "Missing $mode"}
 $bad=& "$bt\aapt.exe" dump badging $apk 2>$null
 if($LASTEXITCODE -or $bad[0] -notlike "package: name='com.aarogen.health' versionCode='18' versionName='0.10.6'*"){throw 'Android identity'}
 $check=& "$bt\apksigner.bat" verify --verbose --print-certs $apk 2>$null
 if($LASTEXITCODE -or !($check -match 'Verified using v2 scheme .*true')){throw 'APK signature verification'}
 $now=($check|Where-Object{$_ -like 'Signer #1 certificate SHA-256 digest:*'}).Split(':')[-1].Trim().ToUpper()
 if(!$now -or ($cert -and $cert -ne $now)){throw 'Inconsistent signers'}
 $cert=$now
 $xml=& "$bt\aapt.exe" dump xmltree $apk AndroidManifest.xml 2>$null
 if($LASTEXITCODE -or !($xml -match 'allowBackup.*0x0$') -or !($xml -match 'networkSecurityConfig')){throw 'Manifest security'}
 "$mode verified $($bad|Where-Object {$_ -like 'native-code:*'})"
 $bad|Where-Object{$_ -like 'uses-permission*' -or $_ -like 'application-debuggable*' -or $_ -like 'sdkVersion*' -or $_ -like 'targetSdkVersion*'}|ForEach-Object{$_ -replace 'uses-permission: name=',''}
 if($mode -eq 'release' -and $bad -match 'application-debuggable'){throw 'debuggable release variant'}
}
$bundle="$rel\packages\AAROGEN-0.10.6-18-TEST-ONLY-app-release.aab"
if(!(Test-Path -LiteralPath $bundle)){throw 'Missing bundle'}
if(Test-Path -LiteralPath $bundle){
 $verification=& jarsigner.exe -verify $bundle 2>$null
 if($LASTEXITCODE -or !($verification -match 'jar verified')){throw 'Invalid AAB signature'}
 $certcheck=& keytool.exe -printcert -jarfile $bundle 2>$null
 if($LASTEXITCODE -or !(($certcheck -replace ':','') -match $cert)){throw 'AAB signer'}
 $cache="$env:GRADLE_USER_HOME\caches\modules-2\files-2.1"
 $proto=Get-ChildItem "$cache\com.android.tools.build\aapt2-proto" -Filter 'aapt2-proto-9.5.0-16666295.jar' -Recurse|Select-Object -First 1
 $lib=Get-ChildItem "$cache\com.google.protobuf\protobuf-java" -Filter 'protobuf-java-3.25.5.jar' -Recurse|Select-Object -First 1
 & java.exe -cp "$($proto.FullName);$($lib.FullName)" scripts/Native001Bundle.java $bundle 0.10.6 18
 if($LASTEXITCODE){throw 'AAB identity or ABI'}
 'AAB verified with matching test signer'
}

@'
from pathlib import Path
import sys
sys.path.insert(0,"scripts")
from android007_apk_review import measure
for p in sorted(Path(sys.argv[1]).glob('*.apk')):
    measure(p)
'@|python - "$rel\packages"
if($LASTEXITCODE){throw 'package checks'}
