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

function Set-EnvValue {
    param(
        [string]$Path,
        [string]$Key,
        [string]$Value
    )
    if (-not (Test-Path -LiteralPath $Path)) {
        throw "找不到环境变量文件: $Path"
    }
    $lines = @(Get-Content -LiteralPath $Path -Encoding UTF8)
    $pattern = '^\s*' + [regex]::Escape($Key) + '\s*='
    $matched = $false
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match $pattern) {
            $lines[$i] = "$Key=$Value"
            $matched = $true
        }
    }
    if (-not $matched) {
        $lines += "$Key=$Value"
    }
    $text = ($lines -join "`n") + "`n"
    Set-Content -LiteralPath $Path -Value $text -Encoding utf8NoBOM -NoNewline
}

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
    '$1url: jdbc:postgresql://$${DB_HOST}:$${DB_PORT}/$${DB_NAME}'
)
$appLocalText = $appLocalText -replace '(?m)^(\s+)username: root\s*$', '$1username: $${DB_USER}'
$appLocalText = $appLocalText -replace '(?m)^(\s+)password: 123456\s*$', '$1password: $${DB_PASSWORD}'
if ($appLocalText -notmatch 'HikariDataSource') {
    $appLocalText = $appLocalText -replace (
        '(?m)^(\s+)url: (jdbc:postgresql://.*)$',
        '$1type: com.zaxxer.hikari.HikariDataSource`n$1url: $2'
    )
    $appLocalText = $appLocalText.Replace('`n', "`n")
}
$appLocalText = $appLocalText -replace (
    '(?m)^(\s+)url: jdbc:postgresql://[^\s#]+.*$',
    '$1url: jdbc:postgresql://$${DB_HOST}:$${DB_PORT}/$${DB_NAME}'
)
$redisReplacement = @'
$1host: $${REDIS_HOST} # 地址
      port: $${REDIS_PORT} # 端口
      database: $${REDIS_DB:0} # 数据库索引
      username: $${REDIS_USERNAME:}
      password: $${REDIS_PASSWORD}
'@
$appLocalText = $appLocalText -replace (
    '(?ms)^(\s+)host: 127\.0\.0\.1 # 地址\s*\r?\n\s+port: 6379 # 端口\s*\r?\n\s+database: 0 # 数据库索引\s*$',
    $redisReplacement
)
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

# 4.05 裁剪登录页，只保留账号密码登录
$loginSource = Join-Path $PSScriptRoot 'frontend\src\views\Login'
$loginTarget = Join-Path $UiRoot 'src\views\Login'
$loginComponentsTarget = Join-Path $loginTarget 'components'
New-Item -ItemType Directory -Force -Path $loginComponentsTarget | Out-Null
Copy-Item -LiteralPath (Join-Path $loginSource 'Login.vue') -Destination (Join-Path $loginTarget 'Login.vue') -Force
Copy-Item -LiteralPath (Join-Path $loginSource 'SocialLogin.vue') -Destination (Join-Path $loginTarget 'SocialLogin.vue') -Force
Copy-Item -LiteralPath (Join-Path $loginSource 'components\LoginForm.vue') -Destination (Join-Path $loginComponentsTarget 'LoginForm.vue') -Force
Copy-Item -LiteralPath (Join-Path $loginSource 'components\MobileForm.vue') -Destination (Join-Path $loginComponentsTarget 'MobileForm.vue') -Force
Write-Host '已裁剪登录页，只保留账号密码登录'
$toolHeaderSource = Join-Path $PSScriptRoot 'frontend\src\layout\components\ToolHeader.vue'
$toolHeaderTarget = Join-Path $UiRoot 'src\layout\components\ToolHeader.vue'
Copy-Item -LiteralPath $toolHeaderSource -Destination $toolHeaderTarget -Force
Write-Host '已隐藏单租户部署下的顶部租户切换入口'

# 4.06 统一产品品牌：标题、meta、加载页与前端环境变量
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'frontend\index.html') -Destination (Join-Path $UiRoot 'index.html') -Force
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'frontend\src\assets\imgs\logo.png') -Destination (Join-Path $UiRoot 'src\assets\imgs\logo.png') -Force
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'frontend\public\logo.gif') -Destination (Join-Path $UiRoot 'public\logo.gif') -Force
$envPath = Join-Path $UiRoot '.env'
Set-EnvValue $envPath 'VITE_APP_TITLE' '数据治理体检平台'
Set-EnvValue $envPath 'VITE_APP_DEFAULT_LOGIN_TENANT' '数据治理体检平台'
Set-EnvValue $envPath 'VITE_PORT' '5173'
Set-EnvValue $envPath 'VITE_OPEN' 'false'
$envLocalPath = Join-Path $UiRoot '.env.local'
Set-EnvValue $envLocalPath 'VITE_PORT' '5173'
Set-EnvValue $envLocalPath 'VITE_OPEN' 'false'
Write-Host '已统一前端品牌为“数据治理体检平台”'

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
Write-Host '  一键启动: pwsh -File integrations\yudao\dev\start-all.ps1'
Write-Host '  健康自检: pwsh -File integrations\yudao\dev\check-health.ps1'
Write-Host '  需要重启三个服务时: pwsh -File integrations\yudao\dev\start-all.ps1 -Restart'
Write-Host '离线演示需要本地容器时: .\integrations\yudao\dev\up.ps1 -OfflineDemo'
