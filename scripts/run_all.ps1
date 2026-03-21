param(
    [string]$Source = "data/sample_demo.mp4"
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $ProjectRoot "venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Project venv python not found: $PythonExe"
}

Set-Location $ProjectRoot

Write-Host "[1/3] Running tests..."
& $PythonExe "-m" "pytest" "tests" "-q"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[2/3] Running demo video pipeline..."
& $PythonExe "main.py" "--source" $Source
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[3/3] Starting dashboard..."
& $PythonExe "-m" "streamlit" "run" "src/dashboard/app.py"
