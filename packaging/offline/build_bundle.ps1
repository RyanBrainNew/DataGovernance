param(
    [string]$Version = "0.1.0"
)

$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$dist = Join-Path $root "dist"
$name = "checkup-offline-v$Version"
$target = Join-Path $dist $name
New-Item -ItemType Directory -Force -Path $dist | Out-Null
if (Test-Path $target) { Remove-Item -LiteralPath $target -Recurse -Force }
New-Item -ItemType Directory -Force -Path $target | Out-Null

foreach ($item in @("app", "web", "prototype", "sample-data", "docs")) {
    Copy-Item -LiteralPath (Join-Path $root $item) -Destination $target -Recurse
}
Copy-Item -LiteralPath (Join-Path $root "requirements.txt") -Destination $target
Copy-Item -LiteralPath (Join-Path $root "requirements-acceptance.txt") -Destination $target
Copy-Item -LiteralPath (Join-Path $root "README.md") -Destination $target
Copy-Item -LiteralPath (Join-Path $PSScriptRoot "start.ps1") -Destination $target
Copy-Item -LiteralPath (Join-Path $PSScriptRoot "start.sh") -Destination $target
Copy-Item -LiteralPath (Join-Path $PSScriptRoot "README.md") -Destination (Join-Path $target "OFFLINE-README.md")
Copy-Item -LiteralPath (Join-Path $PSScriptRoot "acceptance.py") -Destination $target
Copy-Item -LiteralPath (Join-Path $PSScriptRoot "acceptance.ps1") -Destination $target

$wheelhouse = Join-Path $PSScriptRoot "wheelhouse"
if (-not (Test-Path $wheelhouse)) { throw "请先运行 build_wheelhouse.ps1" }
Copy-Item -LiteralPath $wheelhouse -Destination $target -Recurse
New-Item -ItemType Directory -Force -Path (Join-Path $target "data") | Out-Null
Set-Content -LiteralPath (Join-Path $target "VERSION") -Value $Version -Encoding utf8

Get-ChildItem -Path $target -Recurse -Directory -Filter "__pycache__" |
    Remove-Item -Recurse -Force

$zip = Join-Path $dist "$name.zip"
if (Test-Path $zip) { Remove-Item -LiteralPath $zip -Force }
Compress-Archive -Path (Join-Path $target "*") -DestinationPath $zip
Write-Host "bundle: $zip"
