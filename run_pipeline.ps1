<#
.SYNOPSIS
Plan the audited v3.1 lifecycle, or execute safe offline/read-only stages.
.DESCRIPTION
Default is Plan. Database writers are deliberately blocked: the accepted runners
bind one production destination, require historical evidence, and are not a safe
rebuild orchestrator. See PIPELINE_RUNBOOK.md. All never syncs cloud.
.PARAMETER SourceOnly
For Raw, execute the accepted raw_loader --check without connecting to SQL.
.PARAMETER DatabaseChecks
For Validate or Index, run an additional SELECT-only catalog inspector on the
explicit Server and Database. This is not historical T12 re-acceptance.
.PARAMETER RebuildConfig
Central JSON profile, supported only by Environment assessment. Never enables writers.
.PARAMETER ProbeRebuildTarget
With RebuildConfig, open a SELECT-only connection to the explicitly allowed TEST DB.
.EXAMPLE
.\run_pipeline.ps1 -Stage All
.EXAMPLE
.\run_pipeline.ps1 -Stage Validate -Execute
.EXAMPLE
.\run_pipeline.ps1 -Stage Raw -SourceOnly -Execute
.EXAMPLE
.\run_pipeline.ps1 -Stage Environment -Execute -RebuildConfig .\config\rebuild.local.json
.EXAMPLE
.\run_pipeline.ps1 -Stage Index -Execute -DatabaseChecks -Server '.\SQLEXPRESS' -Database 'ExpressCourierDW_SubmissionTest'
#>
[CmdletBinding()]
param(
    [ValidateSet('Environment','GenerateData','Raw','Transform','Dimensions','Facts','Marts','Validate','Index','All')]
    [string]$Stage = 'All',
    [Alias('DryRun')][switch]$Plan,
    [switch]$Execute,
    [switch]$SourceOnly,
    [switch]$DatabaseChecks,
    [string]$Server,
    [string]$Database,
    [string]$ConfirmDatabaseChange,
    [string]$RebuildConfig,
    [switch]$ProbeRebuildTarget,
    [string]$Python,
    [string]$Archive,
    [string]$EvidenceRoot
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($Execute -and $Plan) { throw 'Choose -Execute or -Plan, not both' }
if ($SourceOnly -and $Stage -ne 'Raw') { throw '-SourceOnly is only valid for Raw' }
if ($DatabaseChecks -and $Stage -notin @('Validate','Index')) { throw '-DatabaseChecks requires Validate or Index' }
if ($DatabaseChecks -and (-not $Server -or -not $Database)) { throw 'Specify both -Server and -Database for SELECT-only checks' }
if ($ProbeRebuildTarget -and -not $RebuildConfig) { throw '-ProbeRebuildTarget requires -RebuildConfig' }
if ($RebuildConfig -and $Stage -ne 'Environment') { throw 'Central rebuild config currently supports Environment preflight only; writers remain blocked' }
if ($RebuildConfig -and ($Server -or $Database -or $DatabaseChecks)) { throw 'Use the central rebuild profile without conflicting destination overrides' }
$root = $PSScriptRoot
if (-not $Python) { $Python = Join-Path $root '.venv/Scripts/python.exe' }
if (-not $Archive) { $Archive = Join-Path $root 'data/ExpressCourierDW_v3_1_data.zip' }
if (-not $EvidenceRoot) { $EvidenceRoot = Join-Path $root 'evidence/runs' }
$started = Get-Date
$out = Join-Path $EvidenceRoot ($Stage + '_' + $started.ToString('yyyyMMdd_HHmmss_fff') + '_' + [guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $out -ErrorAction Stop | Out-Null
$results = New-Object System.Collections.Generic.List[object]
$exitCode = 1
$failure = $null
function Run-Step([string]$Name, [string[]]$Arguments) {
    $stepStart = Get-Date
    Write-Output "START $Name"
    $stepCode = 1
    $nativePreference = $ErrorActionPreference
    try {
        # Windows PowerShell 5.1 wraps native stderr as ErrorRecord. Capture all
        # diagnostic lines, then use the native exit code to decide failure.
        $ErrorActionPreference = 'Continue'
        $global:LASTEXITCODE = 1
        & $Python @Arguments 2>&1 | ForEach-Object { $_.ToString() } | Tee-Object -FilePath (Join-Path $out ($Name + '.log'))
        $stepCode = $global:LASTEXITCODE
        $ErrorActionPreference = $nativePreference
        if ($stepCode -ne 0) { throw "Step failed: $Name (exit $stepCode)" }
    } finally {
        $ErrorActionPreference = $nativePreference
        $end = Get-Date
        $results.Add([ordered]@{name=$Name;started_at=$stepStart.ToString('o');finished_at=$end.ToString('o');duration_seconds=($end-$stepStart).TotalSeconds;exit_code=$stepCode;log=($Name+'.log')})
    }
}
try {
    $stages = @($Stage)
    if ($Stage -eq 'All') { $stages = @('Environment','GenerateData','Raw','Transform','Dimensions','Facts','Marts','Validate','Index') }
    $commands = @{
        Environment = 'python pipeline/check_submission.py --environment'
        GenerateData = 'python pipeline/generate_data.py --output <new-evidence-directory>/generated'
        Raw = 'python scripts/v31/raw_loader.py --archive <archive> [--check for source-only]'
        Transform = '.venv-dbt/Scripts/python.exe scripts/v31/run_staging.py (run + test; --parse-only ALSO writes audit SQL)'
        Dimensions = 'python scripts/v31/run_dimensions.py (initial lifecycle only; refuses Facts/Marts)'
        Facts = 'python scripts/v31/run_hub_visit.py THEN python scripts/v31/run_remaining_facts.py'
        Marts = 'python scripts/v31/run_marts.py (CREATE OR ALTER 9 views)'
        Validate = 'python pipeline/check_submission.py --archive <archive>; optional SELECT-only catalog check'
        Index = 'python pipeline/check_submission.py --indexes; optional SELECT-only catalog check; NO benchmark'
    }
    $number = 0
    if ($RebuildConfig) { $commands['Environment']='python pipeline/rebuild_profile.py --config <profile> [--probe: SELECT-only isolation assessment]' }
    foreach ($s in $stages) { $number++; Write-Output ("{0}. {1}: {2}" -f $number,$s,$commands[$s]) }
    if (-not $Execute) {
        Write-Output 'PLAN ONLY. Database writers need explicit confirmation and a reviewed isolated lifecycle; this handoff blocks them.'
        $exitCode = 0
    } else {
        # Preflight the entire requested graph before the first child process.
        $writers = @('Transform','Dimensions','Facts','Marts','All')
        if ($Stage -in $writers -or ($Stage -eq 'Raw' -and -not $SourceOnly)) {
            if (-not $Database -or $ConfirmDatabaseChange -cne $Database) {
                throw 'DATABASE_CHANGE_CONFIRMATION_REQUIRED: -Database <name> -ConfirmDatabaseChange <same exact name>. No SQL has run.'
            }
            throw 'DATABASE_WRITER_BLOCKED: accepted Python/dbt/SQL guards bind the original production DB; no validated isolated rebuild exists. See PIPELINE_RUNBOOK.md. No SQL has run.'
        }
        if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw "Missing Python: $Python. Run setup.ps1 -Install first." }
        $checker = Join-Path $root 'pipeline/check_submission.py'
        switch ($Stage) {
            Environment {
                if ($RebuildConfig) {
                    $profileArgs=@('-B',(Join-Path $root 'pipeline/rebuild_profile.py'),'--config',$RebuildConfig,'--output',(Join-Path $out 'rebuild-preflight.json'))
                    if ($ProbeRebuildTarget) { $profileArgs+= '--probe' }
                    Run-Step 'rebuild-preflight' $profileArgs
                } else { Run-Step 'environment' @('-B',$checker,'--environment') }
            }
            GenerateData {
                Run-Step 'environment' @('-B',$checker,'--environment')
                Run-Step 'generate' @('-B',(Join-Path $root 'pipeline/generate_data.py'),'--output',(Join-Path $out 'generated'),'--archive',$Archive)
            }
            Raw {
                if (-not (Test-Path -LiteralPath $Archive -PathType Leaf)) { throw 'Official archive is missing' }
                Run-Step 'raw-source-check' @('-B',(Join-Path $root 'scripts/v31/raw_loader.py'),'--archive',$Archive,'--check')
            }
            Validate { Run-Step 'offline-validation' @('-B',$checker,'--archive',$Archive) }
            Index { Run-Step 'accepted-index-evidence' @('-B',$checker,'--indexes') }
        }
        if ($DatabaseChecks) {
            Run-Step 'readonly-catalog' @('-B',(Join-Path $root 'pipeline/inspect_database.py'),'--server',$Server,'--database',$Database,'--output',(Join-Path $out 'database.json'))
        }
        $exitCode = 0
    }
} catch {
    $failure = $_.Exception.Message
    Write-Warning $failure
} finally {
    $end = Get-Date
    [ordered]@{stage=$Stage;mode=$(if($Execute){'execute'}else{'plan'});started_at=$started.ToString('o');finished_at=$end.ToString('o');duration_seconds=($end-$started).TotalSeconds;exit_code=$exitCode;error=$failure;steps=@($results.ToArray());evidence=$out} |
        ConvertTo-Json -Depth 20 | Set-Content -LiteralPath (Join-Path $out 'pipeline.json') -Encoding UTF8
    Write-Output "Evidence: $out"
}
exit $exitCode
