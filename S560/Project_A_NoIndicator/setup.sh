#!/usr/bin/env bash
# Setup script for Project A
python -m venv .venv; .venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
# Install Playwright browsers
.venv/bin/python -m playwright install
