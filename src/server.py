#!/usr/bin/env python3
"""Hermes Memory Wiki Server.

Serves Hermes memory plus a local knowledge index for Obsidian mirrors,
crypto transcripts, and other markdown roots configured in config.json.
"""

from __future__ import annotations

import json
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from indexer import KnowledgeIndex, load_config

# Add Hermes to path for SessionDB if this is run inside the Hermes home tree.
hermes_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(hermes_root))

try:
    from hermes_state import SessionDB  # type: ignore
except Exception:  # pragma: no cover - local dev fallback
    SessionDB = None  # type: ignore


class MemoryWikiHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        self.workspace_path = Path.home() / ".hermes" / "hermes-agent"
        self.memory_path = self.workspace_path / "memory"
        self.session_db = SessionDB() if SessionDB else None
        self.knowledge_index = KnowledgeIndex(load_config())
        super().__init__(*args, directory=str(Path(__file__).parent.parent / "public"), **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self.handle_api(parsed)
        else:
            super().do_GET()

    def handle_api(self, parsed):
        path = parsed.path
        query = parse_qs(parsed.query)
        try:
            if path == "/api/daily-logs":
                self.serve_daily_logs()
            elif path.startswith("/api/daily-log/"):
                self.serve_daily_log(unquote(path.split("/")[-1]))
            elif path == "/api/topics":
                self.serve_topics()
            elif path.startswith("/api/topic/"):
                self.serve_topic(unquote(path.split("/")[-1]))
            elif path == "/api/memory":
                self.serve_memory()
            elif path == "/api/recent":
                self.serve_recent()
            elif path == "/api/knowledge":
                self.serve_knowledge(query)
            elif path.startswith("/api/knowledge/"):
                self.serve_knowledge_doc(unquote(path.split("/")[-1]))
            elif path == "/api/tags":
                self.serve_tags()
            elif path == "/api/sources":
                self.serve_sources()
            else:
                self.send_error(404, "API endpoint not found")
        except Exception as exc:
            self.send_error(500, str(exc))

    def serve_daily_logs(self):
        logs = []
        if self.memory_path.exists():
            for log_file in sorted(self.memory_path.glob("*.md"), reverse=True):
                if log_file.name.startswith("202"):
                    try:
                        content = log_file.read_text(errors="replace")
                        preview = content[:150].replace("\n", " ").strip() if content else "Empty log"
                        logs.append({"date": log_file.stem, "preview": preview, "path": str(log_file)})
                    except OSError:
                        pass
        self.send_json(logs)

    def serve_daily_log(self, date: str):
        log_file = self.memory_path / f"{date}.md"
        if not log_file.exists():
            self.send_error(404, f"Log for {date} not found")
            return
        self.send_json({"date": date, "content": log_file.read_text(errors="replace")})

    def serve_topics(self):
        if not self.session_db:
            self.send_json([])
            return
        try:
            results = self.session_db.search_sessions(limit=20)
            topics = []
            for session in results:
                topics.append({
                    "session_id": session["session_id"],
                    "title": session.get("title", "Untitled"),
                    "preview": session.get("snippet", "")[:100],
                    "when": session.get("when", "Unknown"),
                    "source": session.get("source", "cli"),
                })
            self.send_json(topics)
        except Exception:
            self.send_json([])

    def serve_topic(self, session_id: str):
        if not self.session_db:
            self.send_error(404, "SessionDB unavailable")
            return
        session = self.session_db.get_session(session_id)
        if not session:
            self.send_error(404, "Session not found")
            return
        messages_text = []
        for msg in session.get("messages", []):
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            if isinstance(content, list):
                content = "\n".join(p.get("text", "") for p in content if p.get("type") == "text")
            messages_text.append(f"[{role.upper()}]\n{content}\n")
        self.send_json({
            "session_id": session_id,
            "title": session.get("title", "Untitled"),
            "when": session.get("created_at", "Unknown"),
            "source": session.get("source", "cli"),
            "messages": "\n---\n".join(messages_text),
        })

    def serve_memory(self):
        memory_file = self.workspace_path / "MEMORY.md"
        if memory_file.exists():
            content = memory_file.read_text(errors="replace")
            entries = len([line for line in content.split("\n") if line.strip() and not line.startswith("#")])
        else:
            content = ""
            entries = 0
        self.send_json({"content": content, "entries": entries})

    def serve_recent(self):
        recent_logs = []
        if self.memory_path.exists():
            for log_file in sorted(self.memory_path.glob("202*.md"), reverse=True)[:7]:
                try:
                    content = log_file.read_text(errors="replace")
                    if content.strip():
                        recent_logs.append(f"## {log_file.stem}\n\n{content}")
                except OSError:
                    pass
        combined = "\n\n---\n\n".join(recent_logs) if recent_logs else "No recent activity"
        self.send_json({"content": combined})

    def serve_knowledge(self, query: dict[str, list[str]]):
        docs = self.knowledge_index.search(
            query=query.get("q", [""])[0],
            tag=query.get("tag", [""])[0],
            kind=query.get("kind", [""])[0],
        )
        limit = int(query.get("limit", ["200"])[0])
        self.send_json([self.knowledge_index.public_doc(doc) for doc in docs[:limit]])

    def serve_knowledge_doc(self, doc_id: str):
        self.knowledge_index.build()
        doc = self.knowledge_index.by_id.get(doc_id)
        if not doc:
            self.send_error(404, "Knowledge document not found")
            return
        self.send_json(self.knowledge_index.public_doc(doc, include_content=True))

    def serve_tags(self):
        self.send_json(self.knowledge_index.tags())

    def serve_sources(self):
        docs = self.knowledge_index.build()
        sources = {}
        for doc in docs:
            key = doc.get("source", "Unknown")
            sources.setdefault(key, {"source": key, "count": 0, "kinds": set()})
            sources[key]["count"] += 1
            sources[key]["kinds"].add(doc.get("kind", "markdown"))
        payload = []
        for source in sources.values():
            source["kinds"] = sorted(source["kinds"])
            payload.append(source)
        self.send_json(sorted(payload, key=lambda item: item["source"]))

    def send_json(self, data):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode())

    def log_message(self, format, *args):
        pass


def main():
    port = 8765
    server = HTTPServer(("localhost", port), MemoryWikiHandler)
    print(f"Hermes Memory Wiki v1.1 running at http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.shutdown()


if __name__ == "__main__":
    main()
