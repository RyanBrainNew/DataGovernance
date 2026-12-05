param(
    [string]$YudaoRoot,
    [string]$UiRoot
)

$ErrorActionPreference = 'Stop'
$repoRoot = Resolve-Path (Join-Path $PSScriptRoot '..\..')
$upstream = Resolve-Path (Join-Path $repoRoot '..\_upstream') -ErrorAction SilentlyContinue

if (-not $YudaoRoot) {
    $YudaoRoot = (Get-ChildItem $upstream -Directory -Filter 'ruoyi-vue-pro-*' |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
}
if (-not $UiRoot) {
    $UiRoot = (Get-ChildItem $upstream -Directory -Filter 'yudao-ui-admin-vue3-*' |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
}
if (-not $YudaoRoot -or -not (Test-Path $YudaoRoot)) {
    throw '找不到芋道后端目录，请通过 -YudaoRoot 指定'
}
if (-not $UiRoot -or -not (Test-Path $UiRoot)) {
    throw '找不到芋道前端目录，请通过 -UiRoot 指定'
}

Write-Host "Yudao backend : $YudaoRoot"
Write-Host "Yudao frontend: $UiRoot"

# 1. 复制 Java 模块
$moduleSource = Join-Path $PSScriptRoot 'backend\yudao-module-checkup'
$moduleTarget = Join-Path $YudaoRoot 'yudao-module-checkup'
if (Test-Path $moduleTarget) {
    Remove-Item -LiteralPath $moduleTarget -Recurse -Force
}
Copy-Item -LiteralPath $moduleSource -Destination $moduleTarget -Recurse -Force

# 2. 根 pom 注册模块
$rootPom = Join-Path $YudaoRoot 'pom.xml'
$rootText = Get-Content -LiteralPath $rootPom -Raw -Encoding UTF8
if ($rootText -notmatch '<module>yudao-module-checkup</module>') {
    $marker = '<module>yudao-module-infra</module>'
    $replacement = "$marker`r`n        <module>yudao-module-checkup</module>"
    $rootText = $rootText.Replace($marker, $replacement)
    Set-Content -LiteralPath $rootPom -Value $rootText -Encoding utf8NoBOM -NoNewline
    Write-Host '已注册 yudao-module-checkup 到根 pom'
}

# 3. yudao-server 增加依赖
$serverPom = Join-Path $YudaoRoot 'yudao-server\pom.xml'
$serverText = Get-Content -LiteralPath $serverPom -Raw -Encoding UTF8
if ($serverText -notmatch '<artifactId>yudao-module-checkup</artifactId>') {
    $dependency = @'
        <dependency>
            <groupId>cn.iocoder.boot</groupId>
            <artifactId>yudao-module-checkup</artifactId>
            <version>${revision}</version>
        </dependency>
    </dependencies>
'@
    $serverText = $serverText.Replace('    </dependencies>', $dependency)
    Set-Content -LiteralPath $serverPom -Value $serverText -Encoding utf8NoBOM -NoNewline
    Write-Host '已添加 yudao-module-checkup 到 yudao-server 依赖'
}

# 4. 复制前端 API 与页面
$apiSource = Join-Path $PSScriptRoot 'frontend\src\api\checkup'
$apiTarget = Join-Path $UiRoot 'src\api\checkup'
if (Test-Path $apiTarget) {
    Remove-Item -LiteralPath $apiTarget -Recurse -Force
}
Copy-Item -LiteralPath $apiSource -Destination $apiTarget -Recurse -Force

$viewSource = Join-Path $PSScriptRoot 'frontend\src\views\checkup'
$viewTarget = Join-Path $UiRoot 'src\views\checkup'
if (Test-Path $viewTarget) {
    Remove-Item -LiteralPath $viewTarget -Recurse -Force
}
Copy-Item -LiteralPath $viewSource -Destination $viewTarget -Recurse -Force

Write-Host ''
Write-Host '完成。下一步：'
Write-Host "1. 在 MySQL 执行: $PSScriptRoot\sql\checkup-menu.sql"
Write-Host '2. 启动 FastAPI: .venv\Scripts\python.exe -m app.main'
Write-Host '3. 启动芋道后端: mvn -pl yudao-server -am spring-boot:run'
Write-Host "4. 启动前端: cd $UiRoot; pnpm dev"
Write-Host ''
Write-Host '可选环境变量：'
Write-Host '  yudao.checkup.base-url=http://127.0.0.1:8000'
Write-Host '  yudao.checkup.internal-token=dev-checkup-token'
Write-Host '  CHECKUP_INTERNAL_TOKEN=dev-checkup-token'
