# Start Neo4j DBMS VoiceIntelligence-1 (holds database voiceintelligence-1).
# On Windows Desktop installs, `neo4j start` expects a Windows service; we use
# `neo4j console` in a background process instead.

$ErrorActionPreference = "Stop"
$jdk = Join-Path $env:USERPROFILE ".Neo4jDesktop2\Cache\runtime\zulu21.44.17-ca-jdk21.0.8-win_x64"
$dbms = Join-Path $env:USERPROFILE ".Neo4jDesktop2\Data\dbmss\dbms-bb3797be-a34e-4bf6-97bf-51b787f11e18"
$bat = Join-Path $dbms "bin\neo4j.bat"
$logDir = Split-Path $PSScriptRoot -Parent
# Prefer logs next to this script (graph_app/)
$outLog = Join-Path $PSScriptRoot "neo4j_console.out.log"
$errLog = Join-Path $PSScriptRoot "neo4j_console.err.log"

if (-not (Test-Path $jdk)) {
    Write-Error "JDK 21 not found at $jdk. Open Neo4j Desktop 2 once so it downloads the runtime."
}
if (-not (Test-Path $bat)) {
    Write-Error "neo4j.bat not found at $bat"
}

# Already up?
if ((Test-NetConnection 127.0.0.1 -Port 7687 -WarningAction SilentlyContinue).TcpTestSucceeded) {
    Write-Host "OK: Bolt already listening on 127.0.0.1:7687"
    exit 0
}

$env:JAVA_HOME = $jdk
$env:PATH = "$jdk\bin;" + $env:PATH

Write-Host "Starting Neo4j console (JAVA_HOME=$env:JAVA_HOME) ..."
# Use cmd so JAVA_HOME is visible to neo4j.bat child processes
$cmd = "set `"JAVA_HOME=$jdk`" && set `"PATH=$jdk\bin;%PATH%`" && `"$bat`" console"
$proc = Start-Process -FilePath "cmd.exe" -ArgumentList "/c", $cmd `
    -WorkingDirectory (Split-Path $bat) `
    -RedirectStandardOutput $outLog `
    -RedirectStandardError $errLog `
    -WindowStyle Hidden `
    -PassThru

Write-Host "Neo4j console PID=$($proc.Id)  logs: $outLog"
$deadline = (Get-Date).AddSeconds(60)
do {
    Start-Sleep -Seconds 3
    if ((Test-NetConnection 127.0.0.1 -Port 7687 -WarningAction SilentlyContinue).TcpTestSucceeded) {
        Write-Host "OK: Bolt listening on 127.0.0.1:7687"
        exit 0
    }
    if ($proc.HasExited) {
        Write-Host "Neo4j process exited early. Last err log:"
        if (Test-Path $errLog) { Get-Content $errLog -Tail 40 }
        if (Test-Path $outLog) { Get-Content $outLog -Tail 40 }
        exit 1
    }
} while ((Get-Date) -lt $deadline)

Write-Host "WARN: Port 7687 still closed after 60s. Check logs or start DBMS from Neo4j Desktop 2 UI (VoiceIntelligence-1)."
if (Test-Path $errLog) { Get-Content $errLog -Tail 30 }
exit 1
