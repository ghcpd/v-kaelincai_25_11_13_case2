# Setup script for Project A (Baseline - No Indicators)

Write-Host "Setting up Project A - Baseline Implementation" -ForegroundColor Green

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