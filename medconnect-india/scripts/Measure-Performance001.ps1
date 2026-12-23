# Local synthetic measurements only. Does not install dependencies or activate services.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('history','paired','load','endurance','edge','finance','components')][string]$Profile,
    [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9]+$')][string]$RunId
)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
. .\scripts\Use-AarogenDev.ps1
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONIOENCODING='utf-8'
$env:TEMP=Join-Path $aarogenProfileRoot 'test-databases'
$env:TMP=$env:TEMP
$env:TMPDIR=$env:TEMP
$env:NEXT_TELEMETRY_DISABLED='1'
$env:npm_config_offline='true'
$env:PERF_TAG=$RunId
$dir=Join-Path $aarogenLocal 'performance-001'
$env:PERF_RESULTS=Join-Path $dir 'results'
$logs=Join-Path $dir 'logs'
foreach ($folder in $dir,$logs,$env:PERF_RESULTS) {
    if (!(Test-Path -LiteralPath $folder)){New-Item -ItemType Directory -Path $folder | Out-Null}
    if ((Get-Item -LiteralPath $folder).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Unexpected redirection'}
}
if (Get-ChildItem -LiteralPath $env:PERF_RESULTS -Filter "$RunId-*.json"){throw 'Use a fresh run ID'}
$file=Join-Path $logs "$RunId.log"
if ((Test-Path -LiteralPath $file) -or (Test-Path -LiteralPath "$logs\$RunId.exit")){throw 'Preserve earlier measurements'}
if ($Profile -eq 'edge' -and (!$env:BIFIX_NGINX -or !(Test-Path -LiteralPath "$dir\vite-before\index.html") -or !(Test-Path -LiteralPath "$dir\vite-after\index.html"))){throw 'Check local edge prerequisites'}
foreach($variable in 'BIFIX_DEVICE_RUN','RELEASE001_WEB_ROOT','NATIVE_ACCEPTANCE_001') {
    if (Test-Path "Env:\$variable"){throw 'Use a separate performance shell'}
}
$start=Get-Date
$ErrorActionPreference='Continue'
if ($Profile -eq 'components'){
    python scripts/performance001_components.py *> $file
} else {
    $env:AAROGEN_PERFORMANCE_001=$Profile
    python -u backend-nest/test/run_parity.py --backend-integration *> $file
}
$rc=$LASTEXITCODE
$marker="END $RunId exit=$rc elapsed=$([int]((Get-Date)-$start).TotalSeconds)s"
Set-Content -LiteralPath "$logs\$RunId.exit" -Value $marker -Encoding Ascii
Write-Output $marker
if ($rc -eq 0 -and $Profile -in 'load','endurance'){
    $result=(Get-Content -Raw -LiteralPath "$env:PERF_RESULTS\$RunId-run.json" | ConvertFrom-Json).result
    foreach($stage in $result.stages) {
        Write-Output "Users $($stage.users) p95 $($stage.requestMs.p95) ms"
        if ($stage.stop){Write-Warning ($stage.stop -join ', '); $rc=2}
    }
    if ($result.limit){Write-Warning $result.limit; $rc=2}
}
exit $rc
