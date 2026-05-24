"""Knowledge indexing helpers for Hermes Memory Wiki v1.1.

Indexes configured markdown roots such as Obsidian vault mirrors and crypto
transcript folders. The index is intentionally local/read-only: no note content
is copied into git, and private roots live in config.json which is ignored.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[1] / "config.json"

DEFAULT_CONFIG = {
    "roots": [
        {
            "name": "Obsidian Vault",
            "path": "~/Documents/Obsidian Vault",
            "kind": "obsidian",
            "tags": ["obsidian"],
        },
        {
            "name": "Crypto Desk Transcripts",
            "path": "~/Documents/crypto-desk/transcripts",
            "kind": "crypto_transcript",
            "tags": ["crypto", "crypto-desk", "transcript"],
        },
    ],
    "exclude_dirs": [".git", ".obsidian", "node_modules", "__pycache__"],
    "max_file_bytes": 750_000,
}

TAG_RULES = {
    "bitcoin": [r"\bbitcoin\b", r"\bbtc\b"],
    "ethereum": [r"\bethereum\b", r"\beth\b"],
    "crypto": [r"\bcrypto\b", r"\bblockchain\b", r"\bon[- ]?chain\b"],
    "coinbase": [r"\bcoinbase\b"],
    "circle": [r"\bcircle\b", r"\busdc\b"],
    "silver": [r"\bsilver\b"],
    "ai": [r"\bai\b", r"\bagentic\b", r"\bagents?\b"],
    "legal": [r"\blegal\b", r"\blaw\b", r"\bcompliance\b"],
    "tax": [r"\btax\b", r"\baccounting\b"],
    "shellforge": [r"\bshellforge\b"],
    "hermes": [r"\bhermes\b"],
    "bmad": [r"\bbmad\b"],
}

FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
HASHTAG_RE = re.compile(r"(?<!\w)#([A-Za-z0-9_/-]+)")
WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)(?:[#|][^\]]*)?\]\]")
TITLE_RE = re.compile(r"^#\s+(.+)$", re.M)


def expand_path(value: str) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(value))).resolve()


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    config = json.loads(json.dumps(DEFAULT_CONFIG))
    if config_path.exists():
        user_config = json.loads(config_path.read_text())
        config.update(user_config)
    for root in config.get("roots", []):
        root["path"] = str(expand_path(root["path"]))
        root.setdefault("tags", [])
        root.setdefault("kind", "markdown")
    return config


def parse_frontmatter_tags(text: str) -> list[str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return []
    fm = match.group(1)
    tags: list[str] = []
    for line in fm.splitlines():
        if not line.strip().lower().startswith("tags:"):
            continue
        raw = line.split(":", 1)[1].strip()
        if raw.startswith("[") and raw.endswith("]"):
            raw = raw[1:-1]
            tags.extend(part.strip().strip('"\'') for part in raw.split(",") if part.strip())
        elif raw:
            tags.extend(part.strip().lstrip("-").strip() for part in re.split(r"[,\s]+", raw) if part.strip())
    return normalize_tags(tags)


def normalize_tags(tags: list[str] | set[str]) -> list[str]:
    cleaned = []
    for tag in tags:
        value = str(tag).strip().lower().replace(" ", "-").lstrip("#")
        value = re.sub(r"[^a-z0-9_/-]+", "", value)
        if value:
            cleaned.append(value)
    return sorted(set(cleaned))


def infer_tags(text: str, kind: str, base_tags: list[str] | None = None) -> list[str]:
    haystack = text.lower()
    tags = set(base_tags or [])
    if kind:
        tags.add(kind.replace("_", "-"))
    for tag, patterns in TAG_RULES.items():
        if any(re.search(pattern, haystack, re.I) for pattern in patterns):
            tags.add(tag)
    tags.update(HASHTAG_RE.findall(text))
    tags.update(parse_frontmatter_tags(text))
    return normalize_tags(tags)


def extract_links(text: str) -> list[str]:
    return sorted(set(link.strip() for link in WIKILINK_RE.findall(text) if link.strip()))


def title_for(path: Path, text: str) -> str:
    match = TITLE_RE.search(text)
    if match:
        return match.group(1).strip()
    return path.stem.replace("-", " ").replace("_", " ").strip().title()


def preview_for(text: str, limit: int = 220) -> str:
    text = FRONTMATTER_RE.sub("", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit].rstrip() + ("…" if len(text) > limit else "")


class KnowledgeIndex:
    def __init__(self, config: dict[str, Any] | None = None):
        self.config = config or load_config()
        self.docs: list[dict[str, Any]] = []
        self.by_id: dict[str, dict[str, Any]] = {}

    def build(self) -> list[dict[str, Any]]:
        docs: list[dict[str, Any]] = []
        for root in self.config.get("roots", []):
            docs.extend(self._scan_root(root))
        docs.sort(key=lambda item: (item.get("modified", 0), item.get("title", "")), reverse=True)
        self.docs = docs
        self.by_id = {doc["id"]: doc for doc in docs}
        return docs

    def _scan_root(self, root: dict[str, Any]) -> list[dict[str, Any]]:
        root_path = Path(root["path"])
        if not root_path.exists():
            return []
        exclude_dirs = set(self.config.get("exclude_dirs", []))
        max_file_bytes = int(self.config.get("max_file_bytes", 750_000))
        docs = []
        for path in root_path.rglob("*.md"):
            if any(part in exclude_dirs for part in path.parts):
                continue
            try:
                stat = path.stat()
                if stat.st_size > max_file_bytes:
                    continue
                text = path.read_text(errors="replace")
            except OSError:
                continue
            rel = path.relative_to(root_path)
            doc_id = hashlib.sha1(f"{root.get('name')}:{path}".encode()).hexdigest()[:16]
            tags = infer_tags(text, root.get("kind", "markdown"), list(root.get("tags", [])))
            docs.append({
                "id": doc_id,
                "title": title_for(path, text),
                "path": str(path),
                "relative_path": str(rel),
                "source": root.get("name", root_path.name),
                "kind": root.get("kind", "markdown"),
                "tags": tags,
                "links": extract_links(text),
                "preview": preview_for(text),
                "content": text,
                "modified": stat.st_mtime,
                "size": stat.st_size,
            })
        return docs

    def search(self, query: str = "", tag: str = "", kind: str = "") -> list[dict[str, Any]]:
        if not self.docs:
            self.build()
        q = query.strip().lower()
        tag = tag.strip().lower().lstrip("#")
        kind = kind.strip().lower()
        results = []
        for doc in self.docs:
            blob = "\n".join([
                doc.get("title", ""),
                doc.get("preview", ""),
                doc.get("content", ""),
                " ".join(doc.get("tags", [])),
                doc.get("relative_path", ""),
            ]).lower()
            if q and q not in blob:
                continue
            if tag and tag not in doc.get("tags", []):
                continue
            if kind and kind != doc.get("kind"):
                continue
            results.append(doc)
        return results

    def public_doc(self, doc: dict[str, Any], include_content: bool = False) -> dict[str, Any]:
        item = {key: value for key, value in doc.items() if include_content or key != "content"}
        return item

    def tags(self) -> list[dict[str, Any]]:
        if not self.docs:
            self.build()
        counts: dict[str, int] = {}
        for doc in self.docs:
            for tag in doc.get("tags", []):
                counts[tag] = counts.get(tag, 0) + 1
        return [{"tag": tag, "count": count} for tag, count in sorted(counts.items())]
