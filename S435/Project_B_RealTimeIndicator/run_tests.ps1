# Test runner for Project B - Enhanced Real-Time Collaboration

$ErrorActionPreference = "Stop"

Write-Host "=== Project B - Enhanced Real-Time Collaboration Tests ===" -ForegroundColor Green
Write-Host "Testing real-time collaboration features"

# Activate virtual environment
if (Test-Path "venv\Scripts\Activate.ps1") {
    & "venv\Scripts\Activate.ps1"
    Write-Host "Virtual environment activated"
} else {
    Write-Host "Setting up environment..."
    .\setup.ps1
    & "venv\Scripts\Activate.ps1"
}

# Create necessary directories
New-Item -ItemType Directory -Path "screenshots" -Force | Out-Null
New-Item -ItemType Directory -Path "logs" -Force | Out-Null
New-Item -ItemType Directory -Path "results" -Force | Out-Null

# Kill any existing processes
Write-Host "Cleaning up existing processes..."
Get-Process -Name "python" -ErrorAction SilentlyContinue | Where-Object {$_.CommandLine -like "*uvicorn*" -or $_.CommandLine -like "*app.py*"} | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# Start the enhanced application
Write-Host "Starting enhanced application..."
Set-Location "src"
$appProcess = Start-Process -FilePath "python" -ArgumentList "app.py" -PassThru -NoNewWindow
Set-Location ".."

# Wait for app to start
Write-Host "Waiting for application to start..."
Start-Sleep -Seconds 5

# Check if app is running and has real-time features
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8001/api/health" -UseBasicParsing -ErrorAction Stop
    $healthData = $response.Content | ConvertFrom-Json
    if ($healthData.features.real_time_collaboration) {
        Write-Host "Enhanced application started successfully with real-time features"
    } else {
        throw "Real-time features not enabled"
    }
} catch {
    Write-Host "ERROR: Enhanced application failed to start or real-time features not available" -ForegroundColor Red
    Stop-Process -Id $appProcess.Id -Force -ErrorAction SilentlyContinue
    exit 1
}

# Enhanced mock server would go here, but we'll use app's built-in WebSocket for now

# Run tests
Write-Host "Running enhanced collaboration tests..."
Set-Location "tests"
try {
    python test_enhanced.py 2>&1 | Tee-Object -FilePath "..\logs\log_post.txt"
    $testExitCode = $LASTEXITCODE
} catch {
    $testExitCode = 1
}
Set-Location ".."

# Stop services
Write-Host "Stopping services..."
Stop-Process -Id $appProcess.Id -Force -ErrorAction SilentlyContinue

# Wait for processes to stop
Start-Sleep -Seconds 2

Write-Host "=== Test Results ===" -ForegroundColor Yellow
if ($testExitCode -eq 0) {
    Write-Host "✓ Enhanced collaboration tests passed" -ForegroundColor Green
    Write-Host "✓ Real-time features verified" -ForegroundColor Green
} else {
    Write-Host "✗ Some enhanced tests failed (exit code: $testExitCode)" -ForegroundColor Red
}

Write-Host "Logs saved to: logs\log_post.txt"
Write-Host "Results saved to: results\results_post.json" 
Write-Host "Screenshots saved to: screenshots\"

exit $testExitCode