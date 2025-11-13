#!/bin/bash

# Setup script for Project A (Baseline - No Indicators)

echo "Setting up Project A - Baseline Implementation"

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt

# Install playwright browsers
python -m playwright install

echo "Setup complete. To activate environment:"
echo "source venv/bin/activate"