param(
    [string]$BindHost = '127.0.0.1',
    [int]$FrontendPort = 5173,
    [int]$BackendPort = 48080,
    [int]$ServicePort = 8000
)

$ErrorActionPreference = 'Stop'
$failures = [System.Collections.Generic.List[string]]::new()

function Add-Failure {
    param([string]$Message)
    $failures.Add($Message)
    Write-Host "FAIL  $Message" -ForegroundColor Red
}

function Add-Pass {
    param([string]$Message)
    Write-Host "PASS  $Message" -ForegroundColor Green
}

function Test-TcpPort {
    param(
        [string]$TargetHost,
        [int]$Port,
        [int]$TimeoutMs = 2000
    )
    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        $task = $client.ConnectAsync($TargetHost, $Port)
        if (-not $task.Wait($TimeoutMs)) {
            return $false
        }
        return $client.Connected
    } catch {
        return $false
    } finally {
        $client.Dispose()
    }
}

$frontendBase = "http://${BindHost}:$FrontendPort"
$backendBase = "http://${BindHost}:$BackendPort/admin-api"

foreach ($endpoint in @(
    @{ Name = '前端'; Port = $FrontendPort },
    @{ Name = '芋道后端'; Port = $BackendPort },
    @{ Name = 'FastAPI'; Port = $ServicePort }
)) {
    if (Test-TcpPort -TargetHost $BindHost -Port $endpoint.Port) {
        Add-Pass "$($endpoint.Name)端口 $BindHost`:$($endpoint.Port) 可连接"
    } else {
        Add-Failure "$($endpoint.Name)端口 $BindHost`:$($endpoint.Port) 拒绝连接"
    }
}

try {
    $loginPage = Invoke-WebRequest -UseBasicParsing -Uri "$frontendBase/login?redirect=/index" -TimeoutSec 20
    if ($loginPage.StatusCode -eq 200) {
        Add-Pass "GET /login 返回 200"
    } else {
        Add-Failure "GET /login 返回 $($loginPage.StatusCode)"
    }
    if ($loginPage.Content -match '芋道') {
        Add-Failure "GET /login HTML 仍包含“芋道”"
    } else {
        Add-Pass "GET /login HTML 无“芋道”"
    }
    if ($loginPage.Content -match '<title>[^<]*数据治理体检平台[^<]*</title>') {
        Add-Pass "GET /login 标题为数据治理体检平台"
    } else {
        Add-Failure "GET /login 标题未使用数据治理体检平台"
    }
} catch {
    Add-Failure "GET /login 失败: $($_.Exception.Message)"
}

try {
    $indexPage = Invoke-WebRequest -UseBasicParsing -Uri "$frontendBase/index" -TimeoutSec 20
    if ($indexPage.StatusCode -eq 200) {
        Add-Pass "GET /index 返回 200"
    } else {
        Add-Failure "GET /index 返回 $($indexPage.StatusCode)"
    }
    if ($indexPage.Content -match '芋道') {
        Add-Failure "GET /index HTML 仍包含“芋道”"
    } else {
        Add-Pass "GET /index HTML 无“芋道”"
    }
} catch {
    Add-Failure "GET /index 失败: $($_.Exception.Message)"
}

$accounts = @(
    @{ Username = 'admin'; Password = 'admin123'; Label = '管理员' },
    @{ Username = 'checkupagentuser'; Password = 'Test1234'; Label = '普通账号' }
)
$adminToken = $null

foreach ($account in $accounts) {
    try {
        $body = @{
            username = $account.Username
            password = $account.Password
            tenantName = '数据治理体检平台'
        } | ConvertTo-Json -Compress
        $response = Invoke-RestMethod -Method Post -Uri "$backendBase/system/auth/login" `
            -Headers @{ 'tenant-id' = '1' } -ContentType 'application/json' -Body $body -TimeoutSec 20
        if ($response.code -eq 0 -and $response.data.accessToken) {
            Add-Pass "$($account.Label) $($account.Username) 登录成功"
            if ($account.Username -eq 'admin') {
                $adminToken = $response.data.accessToken
            }
        } else {
            Add-Failure "$($account.Label) $($account.Username) 登录失败: code=$($response.code) msg=$($response.msg)"
        }
    } catch {
        Add-Failure "$($account.Label) $($account.Username) 登录请求失败: $($_.Exception.Message)"
    }
}

if ($adminToken) {
    try {
        $meta = Invoke-RestMethod -Method Get -Uri "$backendBase/checkup/project/meta" `
            -Headers @{ 'tenant-id' = '1'; Authorization = "Bearer $adminToken" } -TimeoutSec 20
        if ($meta.code -eq 0) {
            Add-Pass "体检 BFF /checkup/project/meta 返回成功"
        } else {
            Add-Failure "体检 BFF /checkup/project/meta 返回 code=$($meta.code) msg=$($meta.msg)"
        }
    } catch {
        Add-Failure "体检 BFF 检查失败: $($_.Exception.Message)"
    }
}

Write-Host ''
if ($failures.Count -gt 0) {
    Write-Host "自检失败：$($failures.Count) 项" -ForegroundColor Red
    exit 1
}
Write-Host '自检通过：端口、登录页、/index、管理员与普通账号登录、体检 BFF 均正常。' -ForegroundColor Green
