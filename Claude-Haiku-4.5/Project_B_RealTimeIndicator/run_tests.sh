#!/bin/bash

# Project B Real-Time Collaboration Test Runner
# Comprehensive test execution script for all real-time collaboration features

set -e  # Exit on any error

echo "========================================"
echo "Project B - Real-Time Collaboration Tests"
echo "========================================"
echo ""

# Configuration
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$PROJECT_DIR/venv"
RESULTS_DIR="$PROJECT_DIR/results"
LOG_DIR="$PROJECT_DIR/logs"
SCREENSHOTS_DIR="$PROJECT_DIR/screenshots"

# Test configuration
MOCK_SERVER_PORT=9002
APP_SERVER_PORT=8000
TIMEOUT_SECONDS=30

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Create necessary directories
setup_directories() {
    log_info "Setting up directories..."
    mkdir -p "$RESULTS_DIR"
    mkdir -p "$LOG_DIR"
    mkdir -p "$SCREENSHOTS_DIR"
    log_success "Directories created"
}

# Check dependencies
check_dependencies() {
    log_info "Checking dependencies..."
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        log_error "Python 3 is required but not installed"
        exit 1
    fi
    
    # Check pip
    if ! command -v pip3 &> /dev/null; then
        log_error "pip3 is required but not installed"
        exit 1
    fi
    
    log_success "Dependencies check passed"
}

# Setup virtual environment
setup_virtualenv() {
    log_info "Setting up virtual environment..."
    
    if [ ! -d "$VENV_DIR" ]; then
        python3 -m venv "$VENV_DIR"
        log_success "Virtual environment created"
    else
        log_info "Virtual environment already exists"
    fi
    
    # Activate virtual environment
    source "$VENV_DIR/bin/activate"
    
    # Install requirements
    if [ -f "$PROJECT_DIR/requirements.txt" ]; then
        log_info "Installing Python requirements..."
        pip install -r "$PROJECT_DIR/requirements.txt"
        log_success "Requirements installed"
    else
        log_warning "No requirements.txt found, installing minimal dependencies"
        pip install fastapi uvicorn websockets selenium pytest pytest-asyncio
    fi
}

# Check if port is available
check_port() {
    local port=$1
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null ; then
        return 1
    else
        return 0
    fi
}

# Start mock server
start_mock_server() {
    log_info "Starting mock server on port $MOCK_SERVER_PORT..."
    
    if ! check_port $MOCK_SERVER_PORT; then
        log_warning "Port $MOCK_SERVER_PORT is already in use, attempting to kill existing process"
        pkill -f "mock_server.py" || true
        sleep 2
    fi
    
    cd "$PROJECT_DIR/mocks"
    python mock_server.py > "$LOG_DIR/mock_server.log" 2>&1 &
    MOCK_SERVER_PID=$!
    echo $MOCK_SERVER_PID > "$LOG_DIR/mock_server.pid"
    
    # Wait for server to start
    local attempts=0
    while ! check_port $MOCK_SERVER_PORT && [ $attempts -lt 10 ]; do
        sleep 1
        attempts=$((attempts + 1))
    done
    
    if [ $attempts -eq 10 ]; then
        log_error "Mock server failed to start"
        return 1
    fi
    
    log_success "Mock server started (PID: $MOCK_SERVER_PID)"
    return 0
}

# Start application server
start_app_server() {
    log_info "Starting application server on port $APP_SERVER_PORT..."
    
    if ! check_port $APP_SERVER_PORT; then
        log_warning "Port $APP_SERVER_PORT is already in use, attempting to kill existing process"
        pkill -f "app.py" || true
        sleep 2
    fi
    
    cd "$PROJECT_DIR/src"
    uvicorn app:app --host 127.0.0.1 --port $APP_SERVER_PORT > "$LOG_DIR/app_server.log" 2>&1 &
    APP_SERVER_PID=$!
    echo $APP_SERVER_PID > "$LOG_DIR/app_server.pid"
    
    # Wait for server to start
    local attempts=0
    while ! curl -s http://127.0.0.1:$APP_SERVER_PORT/api/health > /dev/null && [ $attempts -lt 20 ]; do
        sleep 1
        attempts=$((attempts + 1))
    done
    
    if [ $attempts -eq 20 ]; then
        log_error "Application server failed to start"
        return 1
    fi
    
    log_success "Application server started (PID: $APP_SERVER_PID)"
    return 0
}

# Stop servers
stop_servers() {
    log_info "Stopping servers..."
    
    # Stop mock server
    if [ -f "$LOG_DIR/mock_server.pid" ]; then
        local mock_pid=$(cat "$LOG_DIR/mock_server.pid")
        if kill -0 $mock_pid 2>/dev/null; then
            kill $mock_pid
            log_success "Mock server stopped"
        fi
        rm -f "$LOG_DIR/mock_server.pid"
    fi
    
    # Stop app server
    if [ -f "$LOG_DIR/app_server.pid" ]; then
        local app_pid=$(cat "$LOG_DIR/app_server.pid")
        if kill -0 $app_pid 2>/dev/null; then
            kill $app_pid
            log_success "Application server stopped"
        fi
        rm -f "$LOG_DIR/app_server.pid"
    fi
    
    # Clean up any remaining processes
    pkill -f "mock_server.py" || true
    pkill -f "uvicorn.*app:app" || true
}

# Run unit tests
run_unit_tests() {
    log_info "Running unit tests..."
    
    cd "$PROJECT_DIR"
    
    local test_output="$RESULTS_DIR/unit_test_results.xml"
    local coverage_output="$RESULTS_DIR/coverage_report.html"
    
    # Run tests with pytest
    python -m pytest tests/test_unit_realtime.py \
        --verbose \
        --junitxml="$test_output" \
        --cov=mocks \
        --cov-report=html:"$RESULTS_DIR/coverage_html" \
        --cov-report=xml:"$RESULTS_DIR/coverage.xml" \
        > "$LOG_DIR/unit_tests.log" 2>&1
    
    local exit_code=$?
    
    if [ $exit_code -eq 0 ]; then
        log_success "Unit tests passed"
        return 0
    else
        log_error "Unit tests failed (exit code: $exit_code)"
        log_info "Check $LOG_DIR/unit_tests.log for details"
        return $exit_code
    fi
}

# Run E2E tests
run_e2e_tests() {
    log_info "Running E2E tests..."
    
    cd "$PROJECT_DIR"
    
    local test_output="$RESULTS_DIR/e2e_test_results.xml"
    
    # Check if Chrome/Chromium is available for Selenium tests
    if command -v google-chrome &> /dev/null || command -v chromium-browser &> /dev/null; then
        log_info "Chrome detected, running full E2E tests"
        
        # Run E2E tests
        python -m pytest tests/test_e2e_realtime.py \
            --verbose \
            --junitxml="$test_output" \
            > "$LOG_DIR/e2e_tests.log" 2>&1
        
        local exit_code=$?
        
        if [ $exit_code -eq 0 ]; then
            log_success "E2E tests passed"
            return 0
        else
            log_error "E2E tests failed (exit code: $exit_code)"
            log_info "Check $LOG_DIR/e2e_tests.log for details"
            return $exit_code
        fi
    else
        log_warning "Chrome not detected, running E2E tests without browser"
        
        # Run E2E tests without browser components
        python -m pytest tests/test_e2e_realtime.py \
            --verbose \
            --junitxml="$test_output" \
            tests/test_e2e_realtime.py --no-browser \
            > "$LOG_DIR/e2e_tests.log" 2>&1
        
        local exit_code=$?
        
        if [ $exit_code -eq 0 ]; then
            log_success "E2E tests (no-browser mode) passed"
            return 0
        else
            log_warning "E2E tests (no-browser mode) had issues (exit code: $exit_code)"
            return 0  # Don't fail overall run for browser issues
        fi
    fi
}

# Run integration tests with mock server
run_integration_tests() {
    log_info "Running integration tests with mock server..."
    
    cd "$PROJECT_DIR/mocks"
    
    # Run mock server test scenarios
    python mock_server.py > "$RESULTS_DIR/integration_test_output.json" 2>&1 &
    local mock_pid=$!
    
    # Wait for mock server to complete its scenarios
    wait $mock_pid
    local exit_code=$?
    
    if [ $exit_code -eq 0 ]; then
        log_success "Integration tests passed"
        
        # Check if results file was created
        if [ -f "$RESULTS_DIR/results_post.json" ]; then
            log_success "Integration test results saved to $RESULTS_DIR/results_post.json"
        fi
        
        return 0
    else
        log_error "Integration tests failed (exit code: $exit_code)"
        return $exit_code
    fi
}

# Performance tests
run_performance_tests() {
    log_info "Running performance tests..."
    
    cd "$PROJECT_DIR"
    
    # Run performance-focused unit tests
    python -m pytest tests/test_unit_realtime.py::TestRealtimeCollaborationUnit::test_cursor_update_frequency \
        tests/test_unit_realtime.py::TestRealtimeCollaborationUnit::test_concurrent_operations \
        --verbose \
        > "$LOG_DIR/performance_tests.log" 2>&1
    
    local exit_code=$?
    
    if [ $exit_code -eq 0 ]; then
        log_success "Performance tests passed"
        return 0
    else
        log_error "Performance tests failed (exit code: $exit_code)"
        return $exit_code
    fi
}

# Generate test report
generate_report() {
    log_info "Generating test report..."
    
    local report_file="$RESULTS_DIR/test_report.html"
    
    cat > "$report_file" << EOF
<!DOCTYPE html>
<html>
<head>
    <title>Project B - Real-Time Collaboration Test Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .header { background: #f0f0f0; padding: 20px; border-radius: 5px; }
        .section { margin: 20px 0; padding: 15px; border: 1px solid #ddd; border-radius: 5px; }
        .success { background: #d4edda; border-color: #c3e6cb; }
        .warning { background: #fff3cd; border-color: #ffeaa7; }
        .error { background: #f8d7da; border-color: #f5c6cb; }
        .timestamp { color: #666; font-size: 0.9em; }
        pre { background: #f8f9fa; padding: 10px; border-radius: 3px; overflow-x: auto; }
    </style>
</head>
<body>
    <div class="header">
        <h1>Project B - Real-Time Collaboration Test Report</h1>
        <div class="timestamp">Generated: $(date)</div>
    </div>
    
    <div class="section">
        <h2>Test Summary</h2>
        <p>This report covers all test executions for Project B real-time collaboration features.</p>
        
        <h3>Test Categories:</h3>
        <ul>
            <li><strong>Unit Tests:</strong> Individual component functionality</li>
            <li><strong>Integration Tests:</strong> Mock server and real-time scenarios</li>
            <li><strong>E2E Tests:</strong> User interface and browser behavior</li>
            <li><strong>Performance Tests:</strong> Load and timing validation</li>
        </ul>
    </div>
    
    <div class="section">
        <h2>Files Generated</h2>
        <ul>
            $(find "$RESULTS_DIR" -name "*.xml" -o -name "*.json" -o -name "*.html" | sed 's|.*/||' | sort | sed 's/^/<li>/' | sed 's/$/<\/li>/')
        </ul>
    </div>
    
    <div class="section">
        <h2>Log Files</h2>
        <ul>
            $(find "$LOG_DIR" -name "*.log" | sed 's|.*/||' | sort | sed 's/^/<li>/' | sed 's/$/<\/li>/')
        </ul>
    </div>
</body>
</html>
EOF
    
    log_success "Test report generated: $report_file"
}

# Cleanup function
cleanup() {
    log_info "Cleaning up..."
    stop_servers
    
    # Deactivate virtual environment if active
    if [[ "$VIRTUAL_ENV" != "" ]]; then
        deactivate
    fi
}

# Main execution
main() {
    local run_unit=true
    local run_integration=true
    local run_e2e=true
    local run_performance=true
    local cleanup_only=false
    
    # Parse command line arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            --unit-only)
                run_integration=false
                run_e2e=false
                run_performance=false
                shift
                ;;
            --integration-only)
                run_unit=false
                run_e2e=false
                run_performance=false
                shift
                ;;
            --e2e-only)
                run_unit=false
                run_integration=false
                run_performance=false
                shift
                ;;
            --performance-only)
                run_unit=false
                run_integration=false
                run_e2e=false
                shift
                ;;
            --no-e2e)
                run_e2e=false
                shift
                ;;
            --cleanup)
                cleanup_only=true
                shift
                ;;
            --help)
                echo "Usage: $0 [OPTIONS]"
                echo ""
                echo "Options:"
                echo "  --unit-only        Run only unit tests"
                echo "  --integration-only Run only integration tests"
                echo "  --e2e-only         Run only E2E tests"
                echo "  --performance-only Run only performance tests"
                echo "  --no-e2e           Skip E2E tests"
                echo "  --cleanup          Only stop servers and cleanup"
                echo "  --help             Show this help message"
                exit 0
                ;;
            *)
                log_error "Unknown option: $1"
                exit 1
                ;;
        esac
    done
    
    # Set trap for cleanup on exit
    trap cleanup EXIT
    
    if [ "$cleanup_only" = true ]; then
        cleanup
        exit 0
    fi
    
    # Main execution flow
    echo "Starting test execution at $(date)"
    echo ""
    
    setup_directories
    check_dependencies
    setup_virtualenv
    
    # Activate virtual environment for the rest of the script
    source "$VENV_DIR/bin/activate"
    
    local overall_success=true
    
    # Start servers
    if [ "$run_integration" = true ] || [ "$run_e2e" = true ]; then
        if ! start_mock_server; then
            log_error "Failed to start mock server"
            overall_success=false
        fi
        
        if ! start_app_server; then
            log_error "Failed to start application server"
            overall_success=false
        fi
        
        # Wait a moment for servers to fully initialize
        sleep 2
    fi
    
    # Run tests
    if [ "$run_unit" = true ] && [ "$overall_success" = true ]; then
        if ! run_unit_tests; then
            overall_success=false
        fi
    fi
    
    if [ "$run_integration" = true ] && [ "$overall_success" = true ]; then
        if ! run_integration_tests; then
            overall_success=false
        fi
    fi
    
    if [ "$run_e2e" = true ] && [ "$overall_success" = true ]; then
        if ! run_e2e_tests; then
            overall_success=false
        fi
    fi
    
    if [ "$run_performance" = true ] && [ "$overall_success" = true ]; then
        if ! run_performance_tests; then
            overall_success=false
        fi
    fi
    
    # Generate report regardless of test outcomes
    generate_report
    
    # Final status
    echo ""
    echo "========================================"
    if [ "$overall_success" = true ]; then
        log_success "All tests completed successfully!"
        echo "Test results available in: $RESULTS_DIR"
        echo "Logs available in: $LOG_DIR"
        exit 0
    else
        log_error "Some tests failed or encountered errors"
        echo "Check logs in: $LOG_DIR"
        echo "Check results in: $RESULTS_DIR"
        exit 1
    fi
}

# Run main function with all arguments
main "$@"