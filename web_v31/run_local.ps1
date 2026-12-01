$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '..\.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'Missing project .venv' }
& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'pip install failed' }
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
$env:PYTHONUTF8='1'
& $python -m uvicorn app:app --host 127.0.0.1 --port 8000
