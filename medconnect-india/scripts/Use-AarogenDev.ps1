# Dot-source only from an AAROGEN PowerShell session. No user/machine changes.
$aarogenDrive = 'D:\AarogenDev'
$aarogenLocal = Join-Path $aarogenDrive 'hp-local'
$aarogenProfileRoot = Join-Path $aarogenLocal 'storage-001'
if (!(Test-Path -LiteralPath $aarogenLocal -PathType Container)) {
    throw 'Provision the private local development folder on D first.'
}
foreach ($aarogenLocation in @($aarogenDrive, $aarogenLocal, $aarogenProfileRoot)) {
    if ((Test-Path -LiteralPath $aarogenLocation) -and
        ((Get-Item -LiteralPath $aarogenLocation -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Unexpected storage root redirection'
    }
}
foreach ($aarogenName in 'temp','test-databases','pip-cache','gradle','pub-cache','downloads','npm-cache','desktop-target','cargo-cache') {
    $aarogenFolder = Join-Path $aarogenProfileRoot $aarogenName
    if (!(Test-Path -LiteralPath $aarogenFolder)) {
        [void](New-Item -Path $aarogenFolder -ItemType Directory -Force -ErrorAction Stop)
    }
    if (((Get-Item -LiteralPath $aarogenFolder).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Unexpected cache redirection'
    }
}
$env:TEMP = Join-Path $aarogenProfileRoot 'temp'
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
$env:PIP_CACHE_DIR = Join-Path $aarogenProfileRoot 'pip-cache'
$env:GRADLE_USER_HOME = Join-Path $aarogenProfileRoot 'gradle'
$env:PUB_CACHE = Join-Path $aarogenProfileRoot 'pub-cache'
$env:CARGO_HOME = Join-Path $aarogenProfileRoot 'cargo-cache'
$env:RUSTUP_HOME = Join-Path $aarogenLocal 'dev\rustup'
$env:CARGO_TARGET_DIR = Join-Path $aarogenProfileRoot 'desktop-target'
$env:npm_config_cache = Join-Path $aarogenProfileRoot 'npm-cache'
$env:CARGO_BUILD_JOBS = '2'
$env:FLUTTER_SUPPRESS_ANALYTICS = 'true'
$env:DART_SUPPRESS_ANALYTICS = 'true'
$env:GRADLE_OPTS = '-Dorg.gradle.jvmargs=-Xmx1536m -Dorg.gradle.workers.max=2 -Dorg.gradle.parallel=false -Dorg.gradle.daemon=false'
$env:JAVA_HOME = 'D:\Program Files\Android\Android Studio\jbr'
$env:ANDROID_HOME = Join-Path $env:LOCALAPPDATA 'Android\Sdk'
$env:ANDROID_AVD_HOME = Join-Path $env:USERPROFILE '.android\avd'
$env:PG_BINDIR = 'D:\Program Files\PostgreSQL\18\bin'
$aarogenNginx = Join-Path $aarogenDrive 'bifix\nginx-1.30.9\nginx.exe'
if (Test-Path -LiteralPath $aarogenNginx) {
    $env:BIFIX_NGINX = $aarogenNginx
}
$env:Path = "$env:USERPROFILE\.cargo\bin;$env:PG_BINDIR;$env:ANDROID_HOME\platform-tools;$env:Path"
# Keep both AVD descriptors visible. The existing test device's .avd data is on D.
# To run only a disposable parity job, use a child process with TEMP/TMP/TMPDIR
# pointing to $aarogenProfileRoot\test-databases. Never change PGDATA here.
