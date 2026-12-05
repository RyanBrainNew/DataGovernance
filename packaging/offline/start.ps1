param(
    [int]$Port = 8000,
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
if (-not (Test-Path (Join-Path $root "app"))) {
    $root = Resolve-Path (Join-Path $PSScriptRoot "..")
}
Set-Location $root

function Find-Python {
    $py = Get-Command "py" -ErrorAction SilentlyContinue
    if ($py) {
        & $py.Source -3.12 --version *> $null
        if ($LASTEXITCODE -eq 0) { return @("py", "-3.12") }
    }
    foreach ($name in @("python", "python3")) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if (-not $cmd) { continue }
        $version = & $cmd.Source --version 2>&1
        if ($version -match "Python (\d+)\.(\d+)") {
            $major = [int]$matches[1]
            $minor = [int]$matches[2]
            if ($major -gt 3 -or ($major -eq 3 -and $minor -ge 12)) {
                return @($cmd.Source)
            }
        }
    }
    throw "未找到 Python 3.12+，请先安装 Python 并勾选 Add to PATH"
}

$venvPython = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    $python = @(Find-Python)
    $exe = $python[0]
    $prefix = @($python | Select-Object -Skip 1)
    & $exe @prefix -m venv (Join-Path $root ".venv")
}

if (-not $SkipInstall) {
    $wheelhouse = Join-Path $root "wheelhouse"
    if (-not (Test-Path $wheelhouse)) {
        throw "缺少 wheelhouse 目录。请联网机器运行 build_wheelhouse.ps1 后重新打包。"
    }
    $requirements = Join-Path $root "requirements-acceptance.txt"
    if (-not (Test-Path $requirements)) { $requirements = Join-Path $root "requirements.txt" }
    & $venvPython -m pip install --no-index --find-links $wheelhouse -r $requirements
    if ($LASTEXITCODE -ne 0) { throw "离线依赖安装失败" }
}

$dataDir = Join-Path $root "data"
New-Item -ItemType Directory -Force -Path $dataDir | Out-Null
$secretFile = Join-Path $dataDir ".secret_key"
if (-not (Test-Path $secretFile)) {
    $bytes = New-Object byte[] 32
    [System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
    [Convert]::ToBase64String($bytes) | Set-Content -LiteralPath $secretFile -Encoding ascii
}
$env:CHECKUP_SECRET_KEY = (Get-Content -LiteralPath $secretFile -Raw).Trim()
$env:CHECKUP_DB_PATH = Join-Path $dataDir "checkup.db"
$env:CHECKUP_DATA_DIR = $dataDir
$env:CHECKUP_PUBLIC_BASE_URL = "http://127.0.0.1:$Port"

if (-not $env:CHECKUP_CHROME_PATH) {
    $chromeCandidates = @(
        "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "C:\Program Files\Google\Chrome\Application\chrome.exe",
        "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
    )
    $chrome = $chromeCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($chrome) { $env:CHECKUP_CHROME_PATH = $chrome }
}

Write-Host "澄源体检服务: http://127.0.0.1:$Port"
Write-Host "API 文档:     http://127.0.0.1:$Port/api/docs"
Write-Host "数据目录:     $dataDir"
& $venvPython -m uvicorn app.main:app --host 127.0.0.1 --port $Port
