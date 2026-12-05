param(
    [string]$Python = "python",
    [string]$Dest
)

$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
if (-not $Dest) { $Dest = Join-Path $PSScriptRoot "wheelhouse" }
New-Item -ItemType Directory -Force -Path $Dest | Out-Null

foreach ($version in @("3.12", "3.13", "3.14")) {
    $abi = "cp" + ($version -replace "\.", "")
    & $Python -m pip download `
        -r (Join-Path $root "requirements-acceptance.txt") `
        -d $Dest `
        --only-binary=:all: `
        --python-version $version `
        --implementation cp `
        --abi $abi `
        --platform win_amd64
    if ($LASTEXITCODE -ne 0) { throw "wheelhouse 构建失败：Python $version" }
}
Write-Host "wheelhouse: $Dest"
