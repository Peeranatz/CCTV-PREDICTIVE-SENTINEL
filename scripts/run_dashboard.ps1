$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $ProjectRoot "venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Project venv python not found: $PythonExe"
}

Set-Location $ProjectRoot
& $PythonExe "-m" "streamlit" "run" "src/dashboard/app.py"
