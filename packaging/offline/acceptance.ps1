$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
if (-not (Test-Path (Join-Path $root "app"))) {
    $root = Resolve-Path (Join-Path $PSScriptRoot "..")
}
Set-Location $root

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    throw "请先运行 start.ps1 完成离线依赖安装"
}

$env:CHECKUP_SECRET_KEY = if ($env:CHECKUP_SECRET_KEY) { $env:CHECKUP_SECRET_KEY } else { "acceptance-only-secret" }
& ".venv\Scripts\python.exe" (Join-Path $PSScriptRoot "acceptance.py")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
