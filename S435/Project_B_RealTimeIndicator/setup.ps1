# Setup script for Project B (Enhanced - Real-Time Collaboration)

Write-Host "Setting up Project B - Enhanced Real-Time Collaboration" -ForegroundColor Green

# Create virtual environment
python -m venv venv
& "venv\Scripts\Activate.ps1"

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt

# Install playwright browsers
python -m playwright install

Write-Host "Setup complete. To activate environment:" -ForegroundColor Green
Write-Host "& venv\Scripts\Activate.ps1"