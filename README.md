# 🧠 Hermes Memory Wiki

A beautiful web interface for browsing your Hermes Agent's memory, daily logs, and conversation history.

![Memory Wiki](https://img.shields.io/badge/Hermes-Memory_Wiki-00ff88?style=for-the-badge)

## Features

- 📅 **Daily Logs** - Browse all your daily memory files chronologically
- 💡 **Topics** - View conversation topics extracted from session history
- 🧠 **Long-term Memory** - Read your curated MEMORY.md content
- 🔍 **Search** - Full-text search across logs and topics
- 📊 **Stats** - Quick overview of your memory bank
- 🎨 **Dark Theme** - Cyberpunk-inspired design

## Quick Start

```bash
# Navigate to memory-wiki directory
cd ~/.hermes/hermes-agent/memory-wiki

# Run the server
python3 src/server.py

# Open in browser
open http://localhost:8765
```

Or use the launcher:

```bash
./start.sh
```

## How It Works

The Memory Wiki consists of:

1. **Frontend** (`public/index.html`) - Single-page app with clean UI
2. **Backend** (`src/server.py`) - Python HTTP server that reads:
   - Daily logs from `~/.hermes/hermes-agent/memory/*.md`
   - Long-term memory from `~/.hermes/hermes-agent/MEMORY.md`
   - Session data via Hermes SessionDB

## API Endpoints

- `GET /api/daily-logs` - List all daily logs
- `GET /api/daily-log/:date` - Get specific log content
- `GET /api/topics` - List conversation topics (from SessionDB)
- `GET /api/topic/:id` - Get session messages
- `GET /api/memory` - Get long-term memory (MEMORY.md)
- `GET /api/recent` - Get last 7 days combined

## File Structure

```
memory-wiki/
├── public/
│   └── index.html      # Frontend UI
├── src/
│   └── server.py       # Backend API server
├── start.sh            # Quick launcher
└── README.md           # This file
```

## Requirements

- Python 3.9+
- Hermes Agent installed
- Active Hermes workspace with memory files

## Development

The server runs on port 8765 by default. To change:

```python
# In src/server.py
port = 8765  # Change this
```

## Credits

Built with ❤️ for the Hermes Agent ecosystem.

Inspired by the video: [6 Hermes Use Cases That Changed My Workflow](https://youtu.be/AQHlyGA2cZM)
