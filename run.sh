#!/bin/bash

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PYTHON="$SCRIPT_DIR/venv/bin/python"
MAIN_SCRIPT="main.py"
LOG_FILE="$SCRIPT_DIR/logs/monitor.json"

# Check if Virtual Environment exists
if [ ! -f "$VENV_PYTHON" ]; then
    echo "❌ Virtual environment not found at $VENV_PYTHON"
    echo "Please run: python3 -m venv venv && ./venv/bin/pip install -r requirements.txt"
    exit 1
fi

# Ensure Logs directory exists
mkdir -p "$SCRIPT_DIR/logs"

echo "🚀 Starting Apple Store Monitor Bot..."
echo "Logs will be written to: $LOG_FILE"
echo "Press Ctrl+C to stop."

# Run the script
"$VENV_PYTHON" "$MAIN_SCRIPT"
