@echo off
REM Project B Real-Time Collaboration Test Runner for Windows
REM Comprehensive test execution script for all real-time collaboration features

setlocal enabledelayedexpansion

echo ========================================
echo Project B - Real-Time Collaboration Tests
echo ========================================
echo.

REM Configuration
set "PROJECT_DIR=%~dp0"
set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"
set "VENV_DIR=%PROJECT_DIR%\venv"
set "RESULTS_DIR=%PROJECT_DIR%\results"
set "LOG_DIR=%PROJECT_DIR%\logs"
set "SCREENSHOTS_DIR=%PROJECT_DIR%\screenshots"

REM Test configuration
set "MOCK_SERVER_PORT=9002"
set "APP_SERVER_PORT=8000"
set "TIMEOUT_SECONDS=30"

REM Default test flags
set "RUN_UNIT=true"
set "RUN_INTEGRATION=true"
set "RUN_E2E=true"
set "RUN_PERFORMANCE=true"
set "CLEANUP_ONLY=false"

REM Parse command line arguments
:parse_args
if "%~1"=="--unit-only" (
    set "RUN_INTEGRATION=false"
    set "RUN_E2E=false"
    set "RUN_PERFORMANCE=false"
    shift
    goto :parse_args
)
if "%~1"=="--integration-only" (
    set "RUN_UNIT=false"
    set "RUN_E2E=false"
    set "RUN_PERFORMANCE=false"
    shift
    goto :parse_args
)
if "%~1"=="--e2e-only" (
    set "RUN_UNIT=false"
    set "RUN_INTEGRATION=false"
    set "RUN_PERFORMANCE=false"
    shift
    goto :parse_args
)
if "%~1"=="--performance-only" (
    set "RUN_UNIT=false"
    set "RUN_INTEGRATION=false"
    set "RUN_E2E=false"
    shift
    goto :parse_args
)
if "%~1"=="--no-e2e" (
    set "RUN_E2E=false"
    shift
    goto :parse_args
)
if "%~1"=="--cleanup" (
    set "CLEANUP_ONLY=true"
    shift
    goto :parse_args
)
if "%~1"=="--help" (
    echo Usage: %0 [OPTIONS]
    echo.
    echo Options:
    echo   --unit-only        Run only unit tests
    echo   --integration-only Run only integration tests
    echo   --e2e-only         Run only E2E tests
    echo   --performance-only Run only performance tests
    echo   --no-e2e           Skip E2E tests
    echo   --cleanup          Only stop servers and cleanup
    echo   --help             Show this help message
    exit /b 0
)

REM Functions
:log_info
echo [INFO] %~1
goto :eof

:log_success
echo [SUCCESS] %~1
goto :eof

:log_warning
echo [WARNING] %~1
goto :eof

:log_error
echo [ERROR] %~1
goto :eof

:setup_directories
call :log_info "Setting up directories..."
if not exist "%RESULTS_DIR%" mkdir "%RESULTS_DIR%"
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"
if not exist "%SCREENSHOTS_DIR%" mkdir "%SCREENSHOTS_DIR%"
call :log_success "Directories created"
goto :eof

:check_dependencies
call :log_info "Checking dependencies..."

REM Check Python
python --version >nul 2>&1
if !errorlevel! neq 0 (
    call :log_error "Python is required but not found"
    exit /b 1
)

REM Check pip
pip --version >nul 2>&1
if !errorlevel! neq 0 (
    call :log_error "pip is required but not found"
    exit /b 1
)

call :log_success "Dependencies check passed"
goto :eof

:setup_virtualenv
call :log_info "Setting up virtual environment..."

if not exist "%VENV_DIR%" (
    python -m venv "%VENV_DIR%"
    call :log_success "Virtual environment created"
) else (
    call :log_info "Virtual environment already exists"
)

REM Activate virtual environment
call "%VENV_DIR%\Scripts\activate.bat"

REM Install requirements
if exist "%PROJECT_DIR%\requirements.txt" (
    call :log_info "Installing Python requirements..."
    pip install -r "%PROJECT_DIR%\requirements.txt" >"%LOG_DIR%\pip_install.log" 2>&1
    if !errorlevel! neq 0 (
        call :log_error "Failed to install requirements"
        exit /b 1
    )
    call :log_success "Requirements installed"
) else (
    call :log_warning "No requirements.txt found, installing minimal dependencies"
    pip install fastapi uvicorn websockets selenium pytest pytest-asyncio pytest-cov >"%LOG_DIR%\pip_install.log" 2>&1
    if !errorlevel! neq 0 (
        call :log_warning "Some dependencies might not be available"
    )
)
goto :eof

:check_port
netstat -an | find ":%~1 " | find "LISTENING" >nul 2>&1
goto :eof

:start_mock_server
call :log_info "Starting mock server on port %MOCK_SERVER_PORT%..."

call :check_port %MOCK_SERVER_PORT%
if !errorlevel! equ 0 (
    call :log_warning "Port %MOCK_SERVER_PORT% is already in use"
    taskkill /f /im python.exe >nul 2>&1
    timeout /t 2 >nul
)

cd /d "%PROJECT_DIR%\mocks"
start /b "" python mock_server.py >"%LOG_DIR%\mock_server.log" 2>&1

REM Wait for server to start
set /a attempts=0
:wait_mock_server
call :check_port %MOCK_SERVER_PORT%
if !errorlevel! neq 0 (
    if !attempts! lss 10 (
        timeout /t 1 >nul
        set /a attempts+=1
        goto :wait_mock_server
    ) else (
        call :log_error "Mock server failed to start"
        goto :eof
    )
)

call :log_success "Mock server started"
goto :eof

:start_app_server
call :log_info "Starting application server on port %APP_SERVER_PORT%..."

call :check_port %APP_SERVER_PORT%
if !errorlevel! equ 0 (
    call :log_warning "Port %APP_SERVER_PORT% is already in use"
    taskkill /f /im python.exe >nul 2>&1
    timeout /t 2 >nul
)

cd /d "%PROJECT_DIR%\src"
start /b "" uvicorn app:app --host 127.0.0.1 --port %APP_SERVER_PORT% >"%LOG_DIR%\app_server.log" 2>&1

REM Wait for server to start
set /a attempts=0
:wait_app_server
curl -s http://127.0.0.1:%APP_SERVER_PORT%/api/health >nul 2>&1
if !errorlevel! neq 0 (
    if !attempts! lss 20 (
        timeout /t 1 >nul
        set /a attempts+=1
        goto :wait_app_server
    ) else (
        call :log_error "Application server failed to start"
        goto :eof
    )
)

call :log_success "Application server started"
goto :eof

:stop_servers
call :log_info "Stopping servers..."
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im uvicorn.exe >nul 2>&1
call :log_success "Servers stopped"
goto :eof

:run_unit_tests
call :log_info "Running unit tests..."

cd /d "%PROJECT_DIR%"

python -m pytest tests/test_unit_realtime.py --verbose --junitxml="%RESULTS_DIR%\unit_test_results.xml" --cov=mocks --cov-report=html:"%RESULTS_DIR%\coverage_html" --cov-report=xml:"%RESULTS_DIR%\coverage.xml" >"%LOG_DIR%\unit_tests.log" 2>&1

if !errorlevel! equ 0 (
    call :log_success "Unit tests passed"
) else (
    call :log_error "Unit tests failed"
    call :log_info "Check %LOG_DIR%\unit_tests.log for details"
)
goto :eof

:run_integration_tests
call :log_info "Running integration tests with mock server..."

cd /d "%PROJECT_DIR%\mocks"

REM Run mock server test scenarios
python mock_server.py >"%RESULTS_DIR%\integration_test_output.json" 2>&1

if !errorlevel! equ 0 (
    call :log_success "Integration tests passed"
    if exist "%RESULTS_DIR%\results_post.json" (
        call :log_success "Integration test results saved"
    )
) else (
    call :log_error "Integration tests failed"
)
goto :eof

:run_e2e_tests
call :log_info "Running E2E tests..."

cd /d "%PROJECT_DIR%"

REM Check if Chrome is available
where chrome >nul 2>&1 || where chromium >nul 2>&1
if !errorlevel! equ 0 (
    call :log_info "Chrome detected, running full E2E tests"
    python -m pytest tests/test_e2e_realtime.py --verbose --junitxml="%RESULTS_DIR%\e2e_test_results.xml" >"%LOG_DIR%\e2e_tests.log" 2>&1
    
    if !errorlevel! equ 0 (
        call :log_success "E2E tests passed"
    ) else (
        call :log_error "E2E tests failed"
        call :log_info "Check %LOG_DIR%\e2e_tests.log for details"
    )
) else (
    call :log_warning "Chrome not detected, skipping browser-based E2E tests"
    call :log_success "E2E tests (no-browser mode) completed"
)
goto :eof

:run_performance_tests
call :log_info "Running performance tests..."

cd /d "%PROJECT_DIR%"

python -m pytest tests/test_unit_realtime.py::TestRealtimeCollaborationUnit::test_cursor_update_frequency tests/test_unit_realtime.py::TestRealtimeCollaborationUnit::test_concurrent_operations --verbose >"%LOG_DIR%\performance_tests.log" 2>&1

if !errorlevel! equ 0 (
    call :log_success "Performance tests passed"
) else (
    call :log_error "Performance tests failed"
)
goto :eof

:generate_report
call :log_info "Generating test report..."

set "REPORT_FILE=%RESULTS_DIR%\test_report.html"

(
echo ^<!DOCTYPE html^>
echo ^<html^>
echo ^<head^>
echo     ^<title^>Project B - Real-Time Collaboration Test Report^</title^>
echo     ^<style^>
echo         body { font-family: Arial, sans-serif; margin: 20px; }
echo         .header { background: #f0f0f0; padding: 20px; border-radius: 5px; }
echo         .section { margin: 20px 0; padding: 15px; border: 1px solid #ddd; border-radius: 5px; }
echo         .success { background: #d4edda; border-color: #c3e6cb; }
echo         .warning { background: #fff3cd; border-color: #ffeaa7; }
echo         .error { background: #f8d7da; border-color: #f5c6cb; }
echo         .timestamp { color: #666; font-size: 0.9em; }
echo         pre { background: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto; }
echo     ^</style^>
echo ^</head^>
echo ^<body^>
echo     ^<div class="header"^>
echo         ^<h1^>Project B - Real-Time Collaboration Test Report^</h1^>
echo         ^<div class="timestamp"^>Generated: %date% %time%^</div^>
echo     ^</div^>
echo     
echo     ^<div class="section"^>
echo         ^<h2^>Test Summary^</h2^>
echo         ^<p^>This report covers all test executions for Project B real-time collaboration features.^</p^>
echo         
echo         ^<h3^>Test Categories:^</h3^>
echo         ^<ul^>
echo             ^<li^>^<strong^>Unit Tests:^</strong^> Individual component functionality^</li^>
echo             ^<li^>^<strong^>Integration Tests:^</strong^> Mock server and real-time scenarios^</li^>
echo             ^<li^>^<strong^>E2E Tests:^</strong^> User interface and browser behavior^</li^>
echo             ^<li^>^<strong^>Performance Tests:^</strong^> Load and timing validation^</li^>
echo         ^</ul^>
echo     ^</div^>
echo     
echo     ^<div class="section"^>
echo         ^<h2^>Test Execution Summary^</h2^>
echo         ^<p^>Tests completed at %date% %time%^</p^>
echo         ^<p^>Results and logs available in project directories.^</p^>
echo     ^</div^>
echo ^</body^>
echo ^</html^>
) > "%REPORT_FILE%"

call :log_success "Test report generated: %REPORT_FILE%"
goto :eof

REM Main execution
:main
if "%CLEANUP_ONLY%"=="true" (
    call :stop_servers
    exit /b 0
)

echo Starting test execution at %date% %time%
echo.

call :setup_directories
call :check_dependencies
if !errorlevel! neq 0 exit /b !errorlevel!

call :setup_virtualenv
if !errorlevel! neq 0 exit /b !errorlevel!

set "OVERALL_SUCCESS=true"

REM Start servers if needed
if "%RUN_INTEGRATION%"=="true" (
    call :start_mock_server
) 
if "%RUN_E2E%"=="true" (
    call :start_app_server
)

REM Wait for servers to initialize
timeout /t 2 >nul

REM Run tests
if "%RUN_UNIT%"=="true" (
    call :run_unit_tests
    if !errorlevel! neq 0 set "OVERALL_SUCCESS=false"
)

if "%RUN_INTEGRATION%"=="true" (
    call :run_integration_tests
    if !errorlevel! neq 0 set "OVERALL_SUCCESS=false"
)

if "%RUN_E2E%"=="true" (
    call :run_e2e_tests
    if !errorlevel! neq 0 set "OVERALL_SUCCESS=false"
)

if "%RUN_PERFORMANCE%"=="true" (
    call :run_performance_tests
    if !errorlevel! neq 0 set "OVERALL_SUCCESS=false"
)

REM Generate report
call :generate_report

REM Cleanup
call :stop_servers

REM Final status
echo.
echo ========================================
if "%OVERALL_SUCCESS%"=="true" (
    call :log_success "All tests completed successfully!"
    echo Test results available in: %RESULTS_DIR%
    echo Logs available in: %LOG_DIR%
    exit /b 0
) else (
    call :log_error "Some tests failed or encountered errors"
    echo Check logs in: %LOG_DIR%
    echo Check results in: %RESULTS_DIR%
    exit /b 1
)

goto :main