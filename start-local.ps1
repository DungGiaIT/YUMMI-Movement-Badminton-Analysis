param([switch]$SaveLogs)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$logDir = Join-Path $PSScriptRoot 'results\logs'
$py = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
foreach ($item in @($py, 'frontend\node_modules\next\dist\bin\next', 'models\yolo11n-pose.pt', 'models\tracknetv3.pt', 'models\events.joblib', 'models\events.json')) {
    if (!(Test-Path -LiteralPath $item)) { throw "Missing $item. See README.md for setup." }
}
function Start-CoachService([int]$Port, [string]$Program, [string[]]$Arguments, [string]$HealthPath) {
    if (!(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)) {
        $redirect = @{}
        if ($SaveLogs) {
            New-Item -ItemType Directory -Path $logDir -Force | Out-Null
            $redirect.RedirectStandardError = Join-Path $logDir "local-$Port.error.log"
            $redirect.RedirectStandardOutput = Join-Path $logDir "local-$Port.log"
        }
        $process = Start-Process -FilePath $Program -ArgumentList $Arguments -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru @redirect
        Write-Output "Started PID $($process.Id) on port $Port"
    }
    for ($attempt = 0; $attempt -lt 40; $attempt++) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$Port$HealthPath" -TimeoutSec 3
            if ($response.StatusCode -eq 200 -and (($Port -eq 8000 -and $response.Content -match 'database') -or ($Port -eq 3000 -and $response.Content -match 'Badminton AI Coach'))) { return }
            throw "Unexpected response on port $Port"
        } catch {
            if ($process -and $process.HasExited) { break }
            Start-Sleep -Milliseconds 500
        }
    }
    if ($SaveLogs) { throw "Check port $Port and results/logs/local-$Port.error.log" }
    throw "Check port $Port. Restart with -SaveLogs for diagnostics."
}
if (!(Test-Path frontend\.next\BUILD_ID)) {
    npm.cmd --prefix frontend run build
    if ($LASTEXITCODE -ne 0) { throw 'Next.js build failed' }
}
Start-CoachService 8000 $py @('-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8000') '/health'
Start-CoachService 3000 (Get-Command node.exe).Source @('frontend/node_modules/next/dist/bin/next','start','frontend','-H','127.0.0.1','-p','3000') '/'
Write-Output 'Open http://localhost:3000'
