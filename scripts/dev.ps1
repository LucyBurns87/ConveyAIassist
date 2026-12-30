# Start the app locally with auto-reload. Usage: .\scripts\dev.ps1
$root = Split-Path $PSScriptRoot -Parent
Set-Location "$root\services\api"
$python = "$root\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
	if (-not (Test-Path .venv)) { python -m venv .venv }
	$python = ".\.venv\Scripts\python.exe"
}
& $python -m pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $python -m uvicorn app.main:app --reload
