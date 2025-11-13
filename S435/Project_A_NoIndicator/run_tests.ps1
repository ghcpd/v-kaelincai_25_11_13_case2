# Test runner for Project A - Baseline Implementation

$ErrorActionPreference = "Stop"

Write-Host "=== Project A - Baseline Implementation Tests ===" -ForegroundColor Green
Write-Host "Testing absence of real-time collaboration features"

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
Get-Process -Name "python" -ErrorAction SilentlyContinue | Where-Object {$_.CommandLine -like "*uvicorn*" -or $_.CommandLine -like "*mock_server.py*"} | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# Start the baseline application
Write-Host "Starting baseline application..."
Set-Location "src"
$appProcess = Start-Process -FilePath "python" -ArgumentList "app.py" -PassThru -NoNewWindow
Set-Location ".."

# Wait for app to start
Write-Host "Waiting for application to start..."
Start-Sleep -Seconds 5

# Check if app is running
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/api/health" -UseBasicParsing -ErrorAction Stop
    Write-Host "Application started successfully"
} catch {
    Write-Host "ERROR: Application failed to start" -ForegroundColor Red
    Stop-Process -Id $appProcess.Id -Force -ErrorAction SilentlyContinue
    exit 1
}

# Start mock server (baseline)
Write-Host "Starting baseline mock server..."
$mockProcess = Start-Process -FilePath "python" -ArgumentList "mocks\mock_server.py" -PassThru -NoNewWindow

# Wait for mock server
Start-Sleep -Seconds 2

# Run tests
Write-Host "Running baseline tests..."
Set-Location "tests"
try {
    python test_baseline.py 2>&1 | Tee-Object -FilePath "..\logs\log_pre.txt"
    $testExitCode = $LASTEXITCODE
} catch {
    $testExitCode = 1
}
Set-Location ".."

# Stop services
Write-Host "Stopping services..."
Stop-Process -Id $appProcess.Id -Force -ErrorAction SilentlyContinue
Stop-Process -Id $mockProcess.Id -Force -ErrorAction SilentlyContinue

# Wait for processes to stop
Start-Sleep -Seconds 2

Write-Host "=== Test Results ===" -ForegroundColor Yellow
if ($testExitCode -eq 0) {
    Write-Host "✓ All baseline tests passed" -ForegroundColor Green
    Write-Host "✓ Verified absence of collaboration features" -ForegroundColor Green
} else {
    Write-Host "✗ Some tests failed (exit code: $testExitCode)" -ForegroundColor Red
}

Write-Host "Logs saved to: logs\log_pre.txt"
Write-Host "Results saved to: results\results_pre.json" 
Write-Host "Screenshots saved to: screenshots\"

exit $testExitCode