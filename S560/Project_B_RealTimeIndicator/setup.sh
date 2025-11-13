#!/usr/bin/env bash
set -e
python -m venv .venv || true
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install
