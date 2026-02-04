#!/bin/bash

# Test execution script for Project A (No Collaboration Indicator)
echo "Starting test execution for Project A..."

# Set up environment
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if virtual environment exists, create if not
if [ ! -d "venv" ]; then
    print_status "Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
print_status "Activating virtual environment..."
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi

# Install dependencies
print_status "Installing dependencies..."
pip install -r requirements.txt

# Install playwright browsers if needed
print_status "Installing Playwright browsers..."
playwright install chromium

# Create necessary directories
mkdir -p screenshots logs results

# Start the application in background
print_status "Starting Project A application..."
cd src
python app.py &
APP_PID=$!
cd ..

# Wait for app to start
print_status "Waiting for application to start..."
sleep 5

# Function to cleanup
cleanup() {
    print_status "Cleaning up processes..."
    if [ ! -z "$APP_PID" ]; then
        kill $APP_PID 2>/dev/null || true
    fi
    if [ ! -z "$MOCK_PID" ]; then
        kill $MOCK_PID 2>/dev/null || true
    fi
}

# Set trap to cleanup on exit
trap cleanup EXIT

# Check if app is running
if ! curl -s http://127.0.0.1:8000/api/health > /dev/null; then
    print_error "Application failed to start!"
    exit 1
fi

print_status "Application started successfully"

# Start mock server
print_status "Starting mock server..."
cd mocks
python mock_server.py &
MOCK_PID=$!
cd ..
sleep 2

# Run unit tests
print_status "Running unit tests..."
python -m pytest tests/test_unit_baseline.py -v --tb=short > logs/unit_tests.log 2>&1
UNIT_TEST_EXIT_CODE=$?

if [ $UNIT_TEST_EXIT_CODE -eq 0 ]; then
    print_status "Unit tests passed"
else
    print_warning "Unit tests had issues (exit code: $UNIT_TEST_EXIT_CODE)"
fi

# Run E2E tests
print_status "Running E2E tests..."
python -m pytest tests/test_e2e_baseline.py -v --tb=short > logs/e2e_tests.log 2>&1
E2E_TEST_EXIT_CODE=$?

if [ $E2E_TEST_EXIT_CODE -eq 0 ]; then
    print_status "E2E tests passed"
else
    print_warning "E2E tests had issues (exit code: $E2E_TEST_EXIT_CODE)"
fi

# Run mock server scenarios
print_status "Running mock server test scenarios..."
cd mocks
python mock_server.py > ../logs/mock_scenarios.log 2>&1 &
SCENARIO_PID=$!
sleep 10
kill $SCENARIO_PID 2>/dev/null || true
cd ..

# Generate results summary
print_status "Generating test results..."
python -c "
import json
import os
from datetime import datetime

results = {
    'project': 'A',
    'name': 'No Collaboration Indicator (Baseline)',
    'timestamp': datetime.now().isoformat(),
    'test_execution': {
        'unit_tests': {
            'exit_code': $UNIT_TEST_EXIT_CODE,
            'status': 'passed' if $UNIT_TEST_EXIT_CODE == 0 else 'failed'
        },
        'e2e_tests': {
            'exit_code': $E2E_TEST_EXIT_CODE,
            'status': 'passed' if $E2E_TEST_EXIT_CODE == 0 else 'failed'
        }
    },
    'features': {
        'has_realtime_collaboration': False,
        'has_presence_indicator': False,
        'has_field_editing_status': False,
        'has_cursor_synchronization': False,
        'has_conflict_detection': False,
        'has_reconnection_recovery': False
    },
    'metrics': {
        'presence_accuracy': 0.0,
        'median_latency_ms': 'N/A',
        'conflict_detection_success': 0.0,
        'reconnection_recovery_pass': 0.0,
        'feature_completeness': 0.0
    },
    'screenshots_captured': len([f for f in os.listdir('screenshots') if f.endswith('.png')]) if os.path.exists('screenshots') else 0,
    'logs_generated': {
        'unit_tests': os.path.exists('logs/unit_tests.log'),
        'e2e_tests': os.path.exists('logs/e2e_tests.log'),
        'mock_scenarios': os.path.exists('logs/mock_scenarios.log')
    }
}

with open('results/results_pre.json', 'w') as f:
    json.dump(results, f, indent=2)

print('Results saved to results/results_pre.json')
"

# Summary
echo
echo "====================================="
echo "      PROJECT A TEST SUMMARY"
echo "====================================="
echo "Project: No Collaboration Indicator"
echo "Unit Tests: $(if [ $UNIT_TEST_EXIT_CODE -eq 0 ]; then echo "PASSED"; else echo "FAILED"; fi)"
echo "E2E Tests: $(if [ $E2E_TEST_EXIT_CODE -eq 0 ]; then echo "PASSED"; else echo "FAILED"; fi)"
echo "Screenshots: $(ls screenshots/*.png 2>/dev/null | wc -l) captured"
echo "Results: saved to results/results_pre.json"
echo
echo "Log files:"
echo "  - logs/unit_tests.log"
echo "  - logs/e2e_tests.log"
echo "  - logs/mock_scenarios.log"
echo
if [ $UNIT_TEST_EXIT_CODE -eq 0 ] && [ $E2E_TEST_EXIT_CODE -eq 0 ]; then
    print_status "All Project A tests completed successfully!"
    exit 0
else
    print_warning "Project A tests completed with some issues"
    exit 1
fi