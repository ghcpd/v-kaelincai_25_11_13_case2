#!/bin/bash

# Setup script for Project B (Real-Time Collaboration Indicator)
echo "Setting up Project B - Real-Time Collaboration Indicator"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate || source venv/Scripts/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Install playwright browsers
echo "Installing Playwright browsers..."
playwright install

echo "Setup complete for Project B!"
echo "This project includes real-time collaboration features:"
echo "  - Live presence indicators"
echo "  - Field editing status"
echo "  - Collaborative cursor synchronization"
echo "  - Conflict detection and resolution"
echo "  - Reconnection state recovery"
echo ""
echo "Run 'source venv/bin/activate' (Linux/Mac) or 'venv\\Scripts\\activate' (Windows) to activate environment"
echo "Then run './run_tests.sh' to execute tests"