import json
import tempfile
from pathlib import Path
import unittest

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from indexer import KnowledgeIndex, load_config, infer_tags


class KnowledgeIndexTests(unittest.TestCase):
    def test_load_config_expands_home_and_env_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "vault"
            target.mkdir()
            config_path = root / "config.json"
            config_path.write_text(json.dumps({
                "roots": [
                    {"name": "Vault", "path": str(target), "kind": "obsidian", "tags": ["obsidian"]}
                ]
            }))

            config = load_config(config_path)

            self.assertEqual(config["roots"][0]["path"], str(target.resolve()))
            self.assertEqual(config["roots"][0]["kind"], "obsidian")

    def test_index_markdown_files_with_frontmatter_hashtags_and_wikilinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = root / "vault"
            vault.mkdir()
            (vault / "AI Agents.md").write_text("""---
tags: [agents, hermes]
---
# AI Agents
This note links [[Hermes]] and mentions #automation.
""")
            (vault / "ignore.txt").write_text("not markdown")

            index = KnowledgeIndex({
                "roots": [{"name": "Main Vault", "path": str(vault), "kind": "obsidian", "tags": ["main-machine"]}]
            })
            docs = index.build()

            self.assertEqual(len(docs), 1)
            doc = docs[0]
            self.assertEqual(doc["title"], "AI Agents")
            self.assertEqual(doc["source"], "Main Vault")
            self.assertEqual(doc["kind"], "obsidian")
            self.assertIn("agents", doc["tags"])
            self.assertIn("hermes", doc["tags"])
            self.assertIn("automation", doc["tags"])
            self.assertIn("main-machine", doc["tags"])
            self.assertIn("Hermes", doc["links"])

    def test_crypto_transcript_tags_are_inferred_from_content(self):
        tags = infer_tags("Bitcoin ETH Coinbase Circle silver breakout legal tax AI agents", "crypto_transcript", ["crypto"])

        self.assertIn("crypto", tags)
        self.assertIn("bitcoin", tags)
        self.assertIn("ethereum", tags)
        self.assertIn("coinbase", tags)
        self.assertIn("silver", tags)
        self.assertIn("ai", tags)

    def test_search_matches_title_content_and_tags(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            transcripts = root / "transcripts"
            transcripts.mkdir()
            (transcripts / "crypto.md").write_text("# Crypto Desk\nBitcoin breakout thesis")

            index = KnowledgeIndex({
                "roots": [{"name": "Crypto Desk", "path": str(transcripts), "kind": "crypto_transcript", "tags": ["crypto-desk"]}]
            })
            index.build()

            self.assertEqual(len(index.search("bitcoin")), 1)
            self.assertEqual(len(index.search("crypto-desk")), 1)
            self.assertEqual(len(index.search("nonexistent")), 0)


if __name__ == "__main__":
    unittest.main()
