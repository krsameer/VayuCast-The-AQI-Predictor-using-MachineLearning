#!/bin/bash

# AQI Predictor Launch Script

echo " Starting AQI Predictor..."
echo ""

# Activate virtual environment and run the application
cd /home/user/aq_predictor
/home/user/aq_predictor/.venv/bin/python app.py
