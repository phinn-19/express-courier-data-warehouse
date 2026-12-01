<#
.SYNOPSIS
Prepare two isolated Python 3.12 environments. Default is a plan.
.EXAMPLE
.\setup.ps1
.EXAMPLE
.\setup.ps1 -Install -IncludeTests
#>
[CmdletBinding()]
param([switch]$Install, [switch]$IncludeTests, [string]$Python = 'py')
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$root = $PSScriptRoot
$steps = @(
    @('Create loader/web venv', '.venv'),
    @('Create dbt venv', '.venv-dbt')
)
Write-Output 'Requires Python 3.12, Windows PowerShell 5.1+, SQL Server 2022 for database use, ODBC Driver 18.'
Write-Output 'Install loader + web + PyYAML into .venv; dbt requirements into .venv-dbt. No database commands.'
if ($IncludeTests) { Write-Output 'Include pytest/httpx/playwright requirements (browser binaries are separate).' }
if (-not $Install) { Write-Output 'PLAN ONLY. Use -Install to create environments and download dependencies.'; exit 0 }
$started = Get-Date
$out = Join-Path $root ('evidence/runs/setup_' + $started.ToString('yyyyMMdd_HHmmss_fff'))
New-Item -ItemType Directory -Path $out -ErrorAction Stop | Out-Null
$code = 1
try {
    $versionArgs = @('-c', 'import sys; assert sys.version_info[:2] == (3,12), sys.version')
    if ($Python -eq 'py') { $versionArgs = @('-3.12') + $versionArgs }
    & $Python @versionArgs
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 is required' }
    foreach ($step in $steps) {
        $path = Join-Path $root $step[1]
        if (Test-Path -LiteralPath $path) { throw "Refuse existing environment: $path" }
    }
    foreach ($step in $steps) {
        $path = Join-Path $root $step[1]
        $createArgs = @('-m','venv',$path)
        if ($Python -eq 'py') { $createArgs = @('-3.12') + $createArgs }
        & $Python @createArgs
        if ($LASTEXITCODE -ne 0) { throw "venv failed: $path" }
    }
    $loader = Join-Path $root '.venv/Scripts/python.exe'
    $dbt = Join-Path $root '.venv-dbt/Scripts/python.exe'
    & $loader -m pip install -r (Join-Path $root 'requirements-v31-loader.txt') -r (Join-Path $root 'web_v31/requirements.txt') 'PyYAML==6.0.3' 2>&1 | Tee-Object (Join-Path $out 'loader-install.log')
    if ($LASTEXITCODE -ne 0) { throw 'loader/web dependency installation failed' }
    & $dbt -m pip install -r (Join-Path $root 'requirements-v31-dbt.txt') 2>&1 | Tee-Object (Join-Path $out 'dbt-install.log')
    if ($LASTEXITCODE -ne 0) { throw 'dbt dependency installation failed' }
    if ($IncludeTests) {
        & $loader -m pip install -r (Join-Path $root 'web_v31/requirements-test.txt') 2>&1 | Tee-Object (Join-Path $out 'test-install.log')
        if ($LASTEXITCODE -ne 0) { throw 'test dependency installation failed' }
    }
    foreach ($exe in @($loader,$dbt)) {
        & $exe -m pip check
        if ($LASTEXITCODE -ne 0) { throw 'pip check failed' }
    }
    $profile = Join-Path $root 'config/v3_1/profiles.yml'
    if (-not (Test-Path -LiteralPath $profile)) {
        Copy-Item -LiteralPath (Join-Path $root 'config/v3_1/profiles.example.yml') -Destination $profile
    }
    $code = 0
} finally {
    $finished = Get-Date
    [ordered]@{started_at=$started.ToString('o');finished_at=$finished.ToString('o');duration_seconds=($finished-$started).TotalSeconds;exit_code=$code;evidence=$out} |
        ConvertTo-Json | Set-Content -LiteralPath (Join-Path $out 'setup.json') -Encoding UTF8
    Write-Output "Evidence: $out"
}
exit $code
