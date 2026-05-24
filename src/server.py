#!/usr/bin/env python3
"""
Hermes Memory Wiki Server
Simple HTTP server to serve memory data from Hermes workspace
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse
import glob

# Add Hermes to path
hermes_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(hermes_root))

from hermes_state import SessionDB


class MemoryWikiHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        self.workspace_path = Path.home() / '.hermes' / 'hermes-agent'
        self.memory_path = self.workspace_path / 'memory'
        self.session_db = SessionDB()
        
        # Serve from public directory
        super().__init__(*args, directory=str(Path(__file__).parent.parent / 'public'), **kwargs)
    
    def do_GET(self):
        parsed = urlparse(self.path)
        
        # API endpoints
        if parsed.path.startswith('/api/'):
            self.handle_api(parsed.path)
        else:
            # Serve static files
            super().do_GET()
    
    def handle_api(self, path):
        try:
            if path == '/api/daily-logs':
                self.serve_daily_logs()
            elif path.startswith('/api/daily-log/'):
                date = path.split('/')[-1]
                self.serve_daily_log(date)
            elif path == '/api/topics':
                self.serve_topics()
            elif path.startswith('/api/topic/'):
                session_id = path.split('/')[-1]
                self.serve_topic(session_id)
            elif path == '/api/memory':
                self.serve_memory()
            elif path == '/api/recent':
                self.serve_recent()
            else:
                self.send_error(404, 'API endpoint not found')
        except Exception as e:
            self.send_error(500, str(e))
    
    def serve_daily_logs(self):
        """Get list of all daily log files"""
        logs = []
        
        if self.memory_path.exists():
            for log_file in sorted(self.memory_path.glob('*.md'), reverse=True):
                if log_file.name.startswith('202'):  # Year pattern
                    try:
                        content = log_file.read_text()
                        preview = content[:150].replace('\n', ' ').strip() if content else 'Empty log'
                        logs.append({
                            'date': log_file.stem,
                            'preview': preview,
                            'path': str(log_file)
                        })
                    except Exception:
                        pass
        
        self.send_json(logs)
    
    def serve_daily_log(self, date):
        """Get content of a specific daily log"""
        log_file = self.memory_path / f'{date}.md'
        
        if not log_file.exists():
            self.send_error(404, f'Log for {date} not found')
            return
        
        content = log_file.read_text()
        self.send_json({'date': date, 'content': content})
    
    def serve_topics(self):
        """Get list of topics from session search"""
        try:
            # Use session_search to find recent sessions
            results = self.session_db.search_sessions(limit=20)
            
            topics = []
            for session in results:
                topics.append({
                    'session_id': session['session_id'],
                    'title': session.get('title', 'Untitled'),
                    'preview': session.get('snippet', '')[:100],
                    'when': session.get('when', 'Unknown'),
                    'source': session.get('source', 'cli')
                })
            
            self.send_json(topics)
        except Exception as e:
            # Fallback if session search fails
            self.send_json([])
    
    def serve_topic(self, session_id):
        """Get messages from a specific session/topic"""
        try:
            # Get session data
            session = self.session_db.get_session(session_id)
            if not session:
                self.send_error(404, 'Session not found')
                return
            
            # Format messages
            messages_text = []
            for msg in session.get('messages', []):
                role = msg.get('role', 'unknown')
                content = msg.get('content', '')
                
                if isinstance(content, list):
                    # Handle multi-part content
                    text_parts = [p.get('text', '') for p in content if p.get('type') == 'text']
                    content = '\n'.join(text_parts)
                
                messages_text.append(f"[{role.upper()}]\n{content}\n")
            
            self.send_json({
                'session_id': session_id,
                'title': session.get('title', 'Untitled'),
                'when': session.get('created_at', 'Unknown'),
                'source': session.get('source', 'cli'),
                'messages': '\n---\n'.join(messages_text)
            })
        except Exception as e:
            self.send_error(500, str(e))
    
    def serve_memory(self):
        """Get long-term memory content"""
        memory_file = self.workspace_path / 'MEMORY.md'
        
        if memory_file.exists():
            content = memory_file.read_text()
            # Count entries (lines that aren't blank or headers)
            entries = len([l for l in content.split('\n') if l.strip() and not l.startswith('#')])
        else:
            content = ''
            entries = 0
        
        self.send_json({
            'content': content,
            'entries': entries
        })
    
    def serve_recent(self):
        """Get recent daily logs combined"""
        recent_logs = []
        
        if self.memory_path.exists():
            log_files = sorted(self.memory_path.glob('202*.md'), reverse=True)[:7]  # Last 7 days
            
            for log_file in log_files:
                try:
                    content = log_file.read_text()
                    if content.strip():
                        recent_logs.append(f"## {log_file.stem}\n\n{content}")
                except Exception:
                    pass
        
        combined = '\n\n---\n\n'.join(recent_logs) if recent_logs else 'No recent activity'
        self.send_json({'content': combined})
    
    def send_json(self, data):
        """Send JSON response"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def log_message(self, format, *args):
        """Suppress default logging"""
        pass


def main():
    port = 8765
    server = HTTPServer(('localhost', port), MemoryWikiHandler)
    
    print(f"""
    ╔════════════════════════════════════════════╗
    ║   🧠 Hermes Memory Wiki Server Running   ║
    ╠════════════════════════════════════════════╣
    ║                                            ║
    ║   Open: http://localhost:{port}            ║
    ║                                            ║
    ║   Press Ctrl+C to stop                     ║
    ║                                            ║
    ╚════════════════════════════════════════════╝
    """)
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n👋 Shutting down server...")
        server.shutdown()


if __name__ == '__main__':
    main()
