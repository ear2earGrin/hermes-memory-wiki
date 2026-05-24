#!/bin/bash

echo "🧠 Starting Hermes Memory Wiki..."
echo ""

cd "$(dirname "$0")"

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.9+"
    exit 1
fi

# Start the server
python3 src/server.py &
SERVER_PID=$!

# Wait a moment for server to start
sleep 2

# Open in browser
if command -v open &> /dev/null; then
    open http://localhost:8765
elif command -v xdg-open &> /dev/null; then
    xdg-open http://localhost:8765
else
    echo "🌐 Open http://localhost:8765 in your browser"
fi

# Wait for Ctrl+C
echo ""
echo "Press Ctrl+C to stop the server"
wait $SERVER_PID
