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

if ($serverText -notmatch '<artifactId>postgresql</artifactId>') {
    $pgDependency = @'
        <dependency>
            <groupId>org.postgresql</groupId>
            <artifactId>postgresql</artifactId>
            <scope>runtime</scope>
        </dependency>
    </dependencies>
'@
    $serverText = $serverText.Replace('    </dependencies>', $pgDependency)
    Set-Content -LiteralPath $serverPom -Value $serverText -Encoding utf8NoBOM -NoNewline
    Write-Host '已添加 PostgreSQL runtime 驱动到 yudao-server'
}

# 3.1 本地数据源切到 PostgreSQL
$appLocal = Join-Path $YudaoRoot 'yudao-server\src\main\resources\application-local.yaml'
$appLocalText = Get-Content -LiteralPath $appLocal -Raw -Encoding UTF8
$appLocalText = $appLocalText -replace (
    '(?m)^(\s+)url: jdbc:mysql://127\.0\.0\.1:3306/ruoyi-vue-pro[^\r\n]*$',
    '$1url: jdbc:postgresql://127.0.0.1:5432/ruoyi-vue-pro # PostgreSQL 连接（本地开发）'
)
$appLocalText = $appLocalText -replace '(?m)^(\s+)username: root\s*$', '$1username: yudao'
$appLocalText = $appLocalText -replace '(?m)^(\s+)password: 123456\s*$', '$1password: yudao123'
if ($appLocalText -notmatch 'HikariDataSource') {
    $appLocalText = $appLocalText -replace (
        '(?m)^(\s+)url: (jdbc:postgresql://127\.0\.0\.1:5432/ruoyi-vue-pro.*)$',
        '$1type: com.zaxxer.hikari.HikariDataSource`n$1url: $2'
    )
    $appLocalText = $appLocalText.Replace('`n', "`n")
}
$appLocalText = $appLocalText.Replace(
    'pool-prepared-statements: true # 是否开启 PreparedStatement 缓存',
    'pool-prepared-statements: false # PostgreSQL 下关闭 PSCache'
)
Set-Content -LiteralPath $appLocal -Value $appLocalText -Encoding utf8NoBOM -NoNewline
Write-Host '已将 application-local.yaml 切到 PostgreSQL'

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

# 4.0 替换芋道演示首页为体检工作区入口
$homeSource = Join-Path $PSScriptRoot 'frontend\src\views\Home\Index.vue'
$homeTarget = Join-Path $UiRoot 'src\views\Home'
New-Item -ItemType Directory -Force -Path $homeTarget | Out-Null
Copy-Item -LiteralPath $homeSource -Destination (Join-Path $homeTarget 'Index.vue') -Force
Write-Host '已替换芋道演示首页为体检工作区入口'

# 4.1 隐藏芋道自带的“首页”侧栏入口，导航只保留系统管理与数据治理体检
$remainingRoute = Join-Path $UiRoot 'src\router\modules\remaining.ts'
$remainingText = Get-Content -LiteralPath $remainingRoute -Raw -Encoding UTF8
if ($remainingText -notmatch "(?s)name: 'Home',\s*meta: \{ hidden: true \}") {
    $remainingText = $remainingText -replace (
        "(?s)(name: 'Home',\s*meta: )\{\}",
        '$1{ hidden: true }'
    )
    Set-Content -LiteralPath $remainingRoute -Value $remainingText -Encoding utf8NoBOM -NoNewline
    Write-Host '已隐藏芋道默认“首页”侧栏入口'
}

Write-Host ''
Write-Host '完成。下一步：'
Write-Host "1. 启动 PostgreSQL + Redis 并初始化: $PSScriptRoot\dev\up.ps1"
Write-Host '2. 启动 FastAPI: .venv\Scripts\python.exe -m app.main'
Write-Host '3. 启动芋道后端: mvn -pl yudao-server -am -DskipTests package; java -jar yudao-server\target\yudao-server.jar --spring.profiles.active=local'
Write-Host "4. 启动前端: cd $UiRoot; pnpm dev"
Write-Host ''
Write-Host '可选环境变量：'
Write-Host '  yudao.checkup.base-url=http://127.0.0.1:8000'
Write-Host '  yudao.checkup.internal-token=dev-checkup-token'
Write-Host '  CHECKUP_INTERNAL_TOKEN=dev-checkup-token'
