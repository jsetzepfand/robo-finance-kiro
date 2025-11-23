#!/bin/bash

# Script to start the trading bot with automatic port handling

echo "🤖 Starting Oanda Trading Bot..."

# Check if port 8080 is in use
if lsof -Pi :8080 -sTCP:LISTEN -t >/dev/null ; then
    echo "⚠️  Port 8080 is in use. Using port 8081 instead."
    export PORT=8081
    echo "🌐 Bot will be available at: http://localhost:8081"
else
    export PORT=8080
    echo "🌐 Bot will be available at: http://localhost:8080"
fi

# Start the bot
python3 web_interface.py