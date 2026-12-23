# TEST ONLY. Every invocation requires local tools and a fresh synthetic database.
[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidateSet('audit','paced','history','paired','tier2','tier3','mixed','pool','gateway','web','endurance')]
    [string]$Profile,
    [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9]+$')][string]$RunId,
    [ValidateSet(1,5,10,15,20,25,50,100,250,500,1000)][int]$Limit=25,
    [switch]$IsolatedStaging,
    [ValidateSet(30,60,240,480)][int]$Minutes=30,
    [switch]$ReuseTwenty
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
$dir=Join-Path $aarogenLocal 'performance-002'
$env:PERF_RESULTS=Join-Path $dir 'results'
$logs=Join-Path $dir 'logs'
foreach($folder in $dir,$logs,$env:PERF_RESULTS) {
    if(!(Test-Path -LiteralPath $folder)){New-Item -ItemType Directory -Path $folder | Out-Null}
    if ((Get-Item -LiteralPath $folder).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Unexpected redirection'}
}
if(Get-ChildItem -LiteralPath $env:PERF_RESULTS -Filter "$RunId-*.json"){throw 'Use a fresh run ID'}
$file=Join-Path $logs "$RunId.log"
if ((Test-Path -LiteralPath $file) -or (Test-Path -LiteralPath "$logs\$RunId.exit")){throw 'Preserve earlier measurements'}
foreach($variable in 'BIFIX_DEVICE_RUN','RELEASE001_WEB_ROOT','NATIVE_ACCEPTANCE_001','AAROGEN_PERFORMANCE_001'){
    if(Test-Path "Env:\$variable"){throw 'Use a separate performance shell'}
}
if ($Profile -eq 'web' -and (!$env:BIFIX_NGINX -or !(Test-Path -LiteralPath "$aarogenLocal\performance-001\vite-phr\index.html"))){throw 'Loopback edge prerequisites missing'}
if ($Profile -ne 'audit'){
    python -c "import os,psutil,sys;sys.exit(int(psutil.cpu_percent(4)>=75 or psutil.virtual_memory().available<720*2**20 or psutil.disk_usage(os.environ['TEMP']).free<5*2**30))"
    if ($LASTEXITCODE -ne 0){throw 'Insufficient resources. Defer until the host is quiet.'}
}
$env:P2_LIMIT=[string]$Limit
$env:P2_STAGING=''
if ($Limit -gt 100 -or $Profile -eq 'tier3'){
    if (!$IsolatedStaging -or ($Limit -gt 100 -and $Profile -ne 'paced')){
        throw 'Large profiles require a separately authorized, isolated staging host'
    }
    $env:P2_STAGING='ISOLATED_TEST_ONLY'
}
$env:P2_MINUTES=[string]$Minutes
$env:DB_POOL_SIZE='10'
$env:DB_MAX_OVERFLOW='20'
if($ReuseTwenty){
    $env:DB_POOL_SIZE='20'
    $env:DB_MAX_OVERFLOW='10'
}
$start=Get-Date
$ErrorActionPreference='Continue'
if ($Profile -in 'audit','gateway'){
    python scripts/performance002_host.py $Profile *> $file
} else {
    python -u backend-nest/test/run_parity.py --performance002 $Profile *> $file
}
$rc=$LASTEXITCODE
$marker="END $RunId exit=$rc elapsed=$([int]((Get-Date)-$start).TotalSeconds)s"
Set-Content -LiteralPath "$logs\$RunId.exit" -Value $marker -Encoding Ascii
Write-Output $marker
if (Test-Path -LiteralPath "$env:PERF_RESULTS\$RunId-run.json"){
    $result=(Get-Content -Raw -LiteralPath "$env:PERF_RESULTS\$RunId-run.json" | ConvertFrom-Json).result
    foreach($stage in $result.stages){
        Write-Output "Users $($stage.users) p95 $($stage.requestMs.p95) ms"
        if ($stage.stop){Write-Warning ($stage.stop -join ', '); $rc=2}
    }
    if ($result.limit){Write-Warning $result.limit; $rc=2}
}
exit $rc
