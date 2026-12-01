<#
.SYNOPSIS
Offline dbt parse of T09 or T10. Does not use the historical SQL-writing runner.
.EXAMPLE
.\pipeline\parse_dbt.ps1 -Stage t09
#>
[CmdletBinding()]
param(
    [ValidateSet('t09','t10')][string]$Stage='t09',
    [string]$Dbt,
    [string]$OutputDirectory
)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
if (-not $Dbt) { $Dbt=Join-Path $root '.venv-dbt/Scripts/dbt.exe' }
if (-not $OutputDirectory) { $OutputDirectory=Join-Path $root ('evidence/runs/parse_'+$Stage+'_'+[guid]::NewGuid().ToString('N')) }
if (-not (Test-Path -LiteralPath $Dbt -PathType Leaf)) { throw 'Missing dbt executable' }
if (Test-Path -LiteralPath $OutputDirectory) { throw 'Refuse to reuse output directory' }
New-Item -ItemType Directory -Path (Join-Path $OutputDirectory 'profiles') | Out-Null
Copy-Item -LiteralPath (Join-Path $root 'config/v3_1/profiles.example.yml') -Destination (Join-Path $OutputDirectory 'profiles/profiles.yml')
$keys=@('EXPRESS_DW_MODE','EXPRESS_DW_STAGE','DBT_TARGET_PATH','DBT_LOG_PATH','DBT_SEND_ANONYMOUS_USAGE_STATS','DBT_PARTIAL_PARSE','PYTHONUTF8')
$saved=@{}
foreach($k in $keys) { $saved[$k]=[Environment]::GetEnvironmentVariable($k,'Process') }
try {
    $env:EXPRESS_DW_MODE='v3_1';$env:EXPRESS_DW_STAGE=$Stage
    $env:DBT_SEND_ANONYMOUS_USAGE_STATS='false';$env:DBT_PARTIAL_PARSE='false';$env:PYTHONUTF8='1'
    $env:DBT_TARGET_PATH=Join-Path $OutputDirectory 'target'
    $env:DBT_LOG_PATH=Join-Path $OutputDirectory 'logs'
    $binding=Get-Content -LiteralPath (Join-Path $root 'docs/v3_1/T09_EVIDENCE_SUMMARY.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    $vars=@{}
    foreach($key in @('run_id','snapshot_id','dataset_version','processing_version')) { $vars[($Stage+'_'+$key)]=$binding.binding.$key }
    $varsPath=Join-Path $OutputDirectory 'parse-vars.yml'
    $vars.Keys | Sort-Object | ForEach-Object { $_ + ': ' + $vars[$_] } | Set-Content -LiteralPath $varsPath -Encoding UTF8
    # YAML flow mapping avoids Windows native-command JSON quote handling.
    $flowVars='{'+(($vars.Keys | Sort-Object | ForEach-Object { $_+': '+$vars[$_] }) -join ', ')+'}'
    & $Dbt --no-use-colors --no-send-anonymous-usage-stats parse --no-partial-parse --project-dir (Join-Path $root 'dbt') --profiles-dir (Join-Path $OutputDirectory 'profiles') --target v3_1 --vars $flowVars 2>&1 | Tee-Object -FilePath (Join-Path $OutputDirectory 'parse.log')
    if ($LASTEXITCODE -ne 0) { throw "dbt parse failed: $Stage" }
    Write-Output "Offline parse evidence: $OutputDirectory"
} finally {
    foreach($k in $keys) { [Environment]::SetEnvironmentVariable($k,$saved[$k],'Process') }
}
