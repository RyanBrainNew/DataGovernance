param(
    [string]$YudaoRoot,
    [switch]$OfflineDemo
)

$ErrorActionPreference = 'Stop'

if (-not $OfflineDemo) {
    Write-Host '默认使用远端 PostgreSQL / Redis，不启动本地容器。'
    Write-Host '请从仓库根目录复制 .env.example 为 .env.local，并填写 DB_* / REDIS_*。'
    Write-Host '离线演示需要本地容器时，显式执行：.\integrations\yudao\dev\up.ps1 -OfflineDemo'
    exit 0
}

$compose = Join-Path $PSScriptRoot 'docker-compose.yml'
if (-not $YudaoRoot) {
    $upstream = Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..\_upstream') -ErrorAction SilentlyContinue
    $YudaoRoot = (Get-ChildItem $upstream -Directory -Filter 'ruoyi-vue-pro-*' |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
}
if (-not $YudaoRoot -or -not (Test-Path $YudaoRoot)) {
    throw '找不到芋道后端目录，请通过 -YudaoRoot 指定'
}

Write-Host '启动 PostgreSQL + Redis ...'
docker compose -f $compose --profile offline-demo up -d

Write-Host '等待 PostgreSQL 就绪 ...'
$status = ''
for ($i = 0; $i -lt 60; $i++) {
    $status = docker inspect --format '{{.State.Health.Status}}' checkup-postgres 2>$null
    if ($status -eq 'healthy') { break }
    Start-Sleep -Seconds 2
}
if ($status -ne 'healthy') { throw 'PostgreSQL 未能就绪' }

$schemaReady = docker exec checkup-postgres psql -U yudao -d ruoyi-vue-pro -tAc "SELECT to_regclass('public.system_menu')" 2>$null
if ($schemaReady -ne 'system_menu') {
    Write-Host '导入芋道 PostgreSQL 初始化脚本（首次） ...'
    $sql = Join-Path $YudaoRoot 'sql\postgresql\ruoyi-vue-pro.sql'
    docker cp $sql checkup-postgres:/tmp/yudao.sql
    docker exec checkup-postgres psql -U yudao -d ruoyi-vue-pro -v ON_ERROR_STOP=1 -f /tmp/yudao.sql
} else {
    Write-Host '芋道表结构已存在，跳过初始化。'
}

Write-Host '导入体检菜单与权限 ...'
$menuSql = Join-Path $PSScriptRoot '..\sql\checkup-menu-pg.sql'
docker cp $menuSql checkup-postgres:/tmp/checkup-menu.sql
docker exec checkup-postgres psql -U yudao -d ruoyi-vue-pro -v ON_ERROR_STOP=1 -f /tmp/checkup-menu.sql

Write-Host '导入 AI 接入菜单与权限 ...'
$agentMenuSql = Join-Path $PSScriptRoot '..\sql\checkup-agent-menu-pg.sql'
docker cp $agentMenuSql checkup-postgres:/tmp/checkup-agent-menu.sql
docker exec checkup-postgres psql -U yudao -d ruoyi-vue-pro -v ON_ERROR_STOP=1 -f /tmp/checkup-agent-menu.sql

Write-Host ''
Write-Host '环境就绪：'
Write-Host '  PostgreSQL 127.0.0.1:5432 / ruoyi-vue-pro / yudao'
Write-Host '  Redis      127.0.0.1:6379'
