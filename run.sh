#!/bin/bash

# Fire Detection System - Linux/Raspberry Pi Startup Script

clear

echo "========================================="
echo "Fire Detection System - Linux Startup"
echo "========================================="
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python3 not found. Please install Python 3.8+"
    echo "Run: sudo apt install python3 python3-pip"
    exit 1
fi

echo "[1/4] Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "ERROR: Failed to create virtual environment"
        exit 1
    fi
fi

echo "[2/4] Activating virtual environment..."
source venv/bin/activate
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to activate virtual environment"
    exit 1
fi

echo "[3/4] Installing dependencies..."
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to install dependencies"
    exit 1
fi

echo "[4/4] Starting Flask server..."
echo ""
echo "========================================="
echo "Server starting at http://0.0.0.0:5000"
echo "Access from this machine:"
echo "  http://localhost:5000"
echo "Access from network:"
echo "  http://$(hostname -I | awk '{print $1}'):5000"
echo "Press Ctrl+C to stop the server"
echo "========================================="
echo ""

python3 backend/app.py
