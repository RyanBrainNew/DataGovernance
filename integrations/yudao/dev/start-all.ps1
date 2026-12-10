[CmdletBinding()]
param(
    [switch]$SkipApply,
    [switch]$NoBuild,
    [switch]$Restart,
    [switch]$SkipHealthCheck,
    [int]$FrontendPort = 5173,
    [int]$BackendPort = 48080,
    [int]$ServicePort = 8000
)

$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$upstreamRoot = (Resolve-Path (Join-Path $repoRoot '..\_upstream')).Path
$toolsRoot = Resolve-Path (Join-Path $repoRoot '..\_tools') -ErrorAction SilentlyContinue
$logDir = Join-Path $repoRoot 'data\logs'
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

function Test-TcpPort {
    param(
        [string]$TargetHost,
        [int]$Port,
        [int]$TimeoutMs = 1500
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

function Wait-TcpPort {
    param(
        [string]$TargetHost,
        [int]$Port,
        [int]$TimeoutSeconds,
        [string]$Label
    )
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-TcpPort -TargetHost $TargetHost -Port $Port) {
            Write-Host "  $Label 已就绪 ($TargetHost`:$Port)"
            return
        }
        Start-Sleep -Seconds 2
    }
    throw "$Label 在 ${TimeoutSeconds}s 内未监听 $TargetHost`:$Port，请查看 data\logs"
}

function Stop-PortListeners {
    param([int[]]$Ports)
    foreach ($port in $Ports) {
        $connections = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue
        foreach ($connection in $connections) {
            if ($connection.OwningProcess -and $connection.OwningProcess -ne $PID) {
                Write-Host "停止端口 $port 上的进程 $($connection.OwningProcess)"
                Stop-Process -Id $connection.OwningProcess -Force -ErrorAction SilentlyContinue
            }
        }
    }
    Start-Sleep -Seconds 2
}

function Import-DotEnv {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) {
        throw "找不到 $Path，请先复制 .env.example 为 .env.local 并填写 DB_* / REDIS_*"
    }
    Get-Content -LiteralPath $Path | ForEach-Object {
        $line = $_.Trim()
        if ($line -and -not $line.StartsWith('#')) {
            $index = $line.IndexOf('=')
            if ($index -gt 0) {
                $key = $line.Substring(0, $index).Trim()
                $value = $line.Substring($index + 1).Trim()
                [Environment]::SetEnvironmentVariable($key, $value, 'Process')
            }
        }
    }
}

function Resolve-Java {
    $candidates = @()
    if ($env:JAVA_HOME) {
        $candidates += (Join-Path $env:JAVA_HOME 'bin\java.exe')
    }
    if ($toolsRoot) {
        $candidates += (Get-ChildItem -LiteralPath $toolsRoot -Directory -Filter 'jdk-17*' -ErrorAction SilentlyContinue |
            Sort-Object Name -Descending | ForEach-Object { Join-Path $_.FullName 'bin\java.exe' })
    }
    $command = Get-Command java.exe -ErrorAction SilentlyContinue
    if ($command) {
        $candidates += $command.Source
    }
    foreach ($candidate in $candidates) {
        if (-not (Test-Path -LiteralPath $candidate)) {
            continue
        }
        $versionText = (& $candidate -version 2>&1 | Out-String)
        if ($versionText -match 'version "(\d+)' -and [int]$Matches[1] -ge 17) {
            return $candidate
        }
    }
    throw '需要 Java 17+。请设置 JAVA_HOME，或把 JDK 放到 ..\_tools\jdk-17*\bin\java.exe'
}

function Resolve-Maven {
    if ($toolsRoot) {
        $portable = Get-ChildItem -LiteralPath $toolsRoot -Directory -Filter 'apache-maven-*' -ErrorAction SilentlyContinue |
            Sort-Object Name -Descending | Select-Object -First 1
        if ($portable) {
            $candidate = Join-Path $portable.FullName 'bin\mvn.cmd'
            if (Test-Path -LiteralPath $candidate) {
                return $candidate
            }
        }
    }
    $command = Get-Command mvn.cmd -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }
    throw '找不到 Maven。请把 Maven 放到 ..\_tools\apache-maven-*\bin\mvn.cmd，或加入 PATH'
}

$yudaoRoot = (Get-ChildItem -LiteralPath $upstreamRoot -Directory -Filter 'ruoyi-vue-pro-*' |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
$uiRoot = (Get-ChildItem -LiteralPath $upstreamRoot -Directory -Filter 'yudao-ui-admin-vue3-*' |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
if (-not $yudaoRoot -or -not $uiRoot) {
    throw "在 $upstreamRoot 找不到 ruoyi-vue-pro-* 或 yudao-ui-admin-vue3-*"
}

Write-Host "仓库     : $repoRoot"
Write-Host "芋道后端 : $yudaoRoot"
Write-Host "芋道前端 : $uiRoot"

if ($Restart) {
    Stop-PortListeners -Ports @($FrontendPort, $BackendPort, $ServicePort)
}

if (-not $SkipApply) {
    & (Join-Path $repoRoot 'integrations\yudao\apply.ps1') -YudaoRoot $yudaoRoot -UiRoot $uiRoot
}

Import-DotEnv -Path (Join-Path $repoRoot '.env.local')
if (-not $env:CHECKUP_INTERNAL_TOKEN) {
    $env:CHECKUP_INTERNAL_TOKEN = 'dev-checkup-token'
}

if (-not (Test-TcpPort -TargetHost '127.0.0.1' -Port $ServicePort)) {
    $python = Join-Path $repoRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) {
        throw "找不到 $python，请先按 README 创建 .venv 并安装 requirements.txt"
    }
    Write-Host "启动 FastAPI ($ServicePort) ..."
    Start-Process -FilePath $python -ArgumentList '-m', 'app.main' -WorkingDirectory $repoRoot -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logDir 'fastapi.out.log') `
        -RedirectStandardError (Join-Path $logDir 'fastapi.err.log') | Out-Null
}

if (-not (Test-TcpPort -TargetHost '127.0.0.1' -Port $BackendPort)) {
    $jar = Join-Path $yudaoRoot 'yudao-server\target\yudao-server.jar'
    if (-not (Test-Path -LiteralPath $jar)) {
        if ($NoBuild) {
            throw "找不到 $jar，且指定了 -NoBuild"
        }
        $maven = Resolve-Maven
        Write-Host '构建 yudao-server（首次或 jar 缺失时） ...'
        Push-Location $yudaoRoot
        try {
            & $maven -pl yudao-server -am -DskipTests package
            if ($LASTEXITCODE -ne 0) {
                throw "Maven 构建失败，退出码 $LASTEXITCODE"
            }
        } finally {
            Pop-Location
        }
    }
    $java = Resolve-Java
    Write-Host "启动芋道后端 ($BackendPort) ..."
    Start-Process -FilePath $java -ArgumentList '-jar', $jar, '--spring.profiles.active=local' `
        -WorkingDirectory $yudaoRoot -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logDir 'yudao.out.log') `
        -RedirectStandardError (Join-Path $logDir 'yudao.err.log') | Out-Null
}

if (-not (Test-TcpPort -TargetHost '127.0.0.1' -Port $FrontendPort)) {
    $pnpm = (Get-Command pnpm.cmd -ErrorAction SilentlyContinue).Source
    if (-not $pnpm) {
        throw '找不到 pnpm.cmd。请安装 pnpm 并加入 PATH'
    }
    if (-not (Test-Path -LiteralPath (Join-Path $uiRoot 'node_modules'))) {
        Write-Host '安装前端依赖 ...'
        Push-Location $uiRoot
        try {
            & $pnpm install
            if ($LASTEXITCODE -ne 0) {
                throw "pnpm install 失败，退出码 $LASTEXITCODE"
            }
        } finally {
            Pop-Location
        }
    }
    Write-Host "启动前端 ($FrontendPort) ..."
    Start-Process -FilePath $pnpm -ArgumentList 'exec', 'vite', '--mode', 'env.local', '--port', "$FrontendPort", '--strictPort' `
        -WorkingDirectory $uiRoot -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logDir 'vite.out.log') `
        -RedirectStandardError (Join-Path $logDir 'vite.err.log') | Out-Null
}

Wait-TcpPort -TargetHost '127.0.0.1' -Port $ServicePort -TimeoutSeconds 90 -Label 'FastAPI'
Wait-TcpPort -TargetHost '127.0.0.1' -Port $BackendPort -TimeoutSeconds 180 -Label '芋道后端'
Wait-TcpPort -TargetHost '127.0.0.1' -Port $FrontendPort -TimeoutSeconds 120 -Label '前端'

if (-not $SkipHealthCheck) {
    & (Join-Path $PSScriptRoot 'check-health.ps1') -FrontendPort $FrontendPort -BackendPort $BackendPort -ServicePort $ServicePort
    if ($LASTEXITCODE -ne 0) {
        throw '自检未通过，请按上面的 FAIL 项排查'
    }
}

Write-Host ''
Write-Host '服务地址：'
Write-Host "  前端    http://127.0.0.1:$FrontendPort/login?redirect=/index"
Write-Host "  芋道后端 http://127.0.0.1:$BackendPort"
Write-Host "  FastAPI http://127.0.0.1:$ServicePort/api/docs"
Write-Host "日志目录：$logDir"
