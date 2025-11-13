#!/bin/bash

# Test runner for Project A - Baseline Implementation

set -e

echo "=== Project A - Baseline Implementation Tests ==="
echo "Testing absence of real-time collaboration features"

# Activate virtual environment
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
    echo "Virtual environment activated"
else
    echo "Setting up environment..."
    ./setup.sh
    source venv/bin/activate
fi

# Create necessary directories
mkdir -p screenshots
mkdir -p logs
mkdir -p results

# Kill any existing processes
echo "Cleaning up existing processes..."
pkill -f "uvicorn.*app:app" || true
pkill -f "mock_server.py" || true
sleep 2

# Start the baseline application
echo "Starting baseline application..."
cd src
python app.py &
APP_PID=$!
cd ..

# Wait for app to start
echo "Waiting for application to start..."
sleep 5

# Check if app is running
if ! curl -s http://localhost:8000/api/health > /dev/null; then
    echo "ERROR: Application failed to start"
    kill $APP_PID 2>/dev/null || true
    exit 1
fi

echo "Application started successfully"

# Start mock server (baseline)
echo "Starting baseline mock server..."
python mocks/mock_server.py &
MOCK_PID=$!

# Wait for mock server
sleep 2

# Run tests
echo "Running baseline tests..."
cd tests
python test_baseline.py 2>&1 | tee ../logs/log_pre.txt

TEST_EXIT_CODE=${PIPESTATUS[0]}

cd ..

# Stop services
echo "Stopping services..."
kill $APP_PID 2>/dev/null || true
kill $MOCK_PID 2>/dev/null || true

# Wait for processes to stop
sleep 2

echo "=== Test Results ==="
if [ $TEST_EXIT_CODE -eq 0 ]; then
    echo "✓ All baseline tests passed"
    echo "✓ Verified absence of collaboration features"
else
    echo "✗ Some tests failed (exit code: $TEST_EXIT_CODE)"
fi

echo "Logs saved to: logs/log_pre.txt"
echo "Results saved to: results/results_pre.json"
echo "Screenshots saved to: screenshots/"

exit $TEST_EXIT_CODE