#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -d .venv ]; then python3 -m venv .venv; fi
source .venv/bin/activate
python -m pip install -r requirements.txt
if ! command -v tesseract >/dev/null; then echo "Receipt OCR needs Tesseract (on macOS: brew install tesseract). All other modules remain available."; fi
exec python app.py
