# 🧠 Hermes Memory Wiki

A local web interface for browsing Hermes memory, daily logs, conversation history, Obsidian markdown vaults, and crypto transcript folders.

![Memory Wiki](https://img.shields.io/badge/Hermes-Memory_Wiki-00ff88?style=for-the-badge)

## Features

- 📅 Daily logs from `~/.hermes/hermes-agent/memory/*.md`
- 💡 Conversation/session topics from Hermes SessionDB when available
- 🧠 Long-term Hermes memory from `~/.hermes/hermes-agent/MEMORY.md`
- 📚 Knowledge index for configured markdown roots
- 🔗 Obsidian wikilink extraction
- 🏷️ Tags from frontmatter, hashtags, configured source tags, and inferred keywords
- ₿ Crypto transcript indexing for the crypto desk
- 🔍 Full-text search across indexed markdown content
- 🖥️ Main-machine bridge support through a synced/mounted Obsidian mirror path

## Quick Start

```bash
cd ~/.hermes/hermes-agent/memory-wiki
python3 src/server.py
open http://localhost:8765
```

Or use the launcher:

```bash
./start.sh
```

## v1.1 Knowledge Roots

Private/local roots are configured in `config.json`. This file is ignored by git so private paths do not get committed.

Start from the example:

```bash
cp config.example.json config.json
```

Default useful roots:

```json
{
  "roots": [
    {
      "name": "VM Obsidian Vault",
      "path": "~/Documents/Obsidian Vault",
      "kind": "obsidian",
      "tags": ["obsidian", "vm"]
    },
    {
      "name": "Crypto Desk Transcripts",
      "path": "~/Documents/crypto-desk/transcripts",
      "kind": "crypto_transcript",
      "tags": ["crypto", "crypto-desk", "transcript"]
    },
    {
      "name": "Main Machine Obsidian Mirror",
      "path": "~/main-machine/Obsidian Vault",
      "kind": "obsidian",
      "tags": ["obsidian", "main-machine", "mirror"]
    }
  ]
}
```

## Bridging Main-Machine Obsidian into the VM

Best option: sync/mirror the main machine vault into a folder visible to this VM, then point `config.json` at that folder.

Recommended bridge path:

```text
~/main-machine/Obsidian Vault
```

Good ways to populate it:

### Option A: Syncthing

Use Syncthing between the main Mac and this VM. This is the cleanest continuous bridge.

- Main machine shares the Obsidian vault folder.
- VM receives it at `~/main-machine/Obsidian Vault`.
- Memory Wiki indexes the mirror read-only.

### Option B: rsync over Tailscale/SSH

If the main machine is reachable by SSH:

```bash
mkdir -p ~/main-machine
rsync -av --delete \
  "MAIN_HOST:/path/to/Obsidian Vault/" \
  "$HOME/main-machine/Obsidian Vault/"
```

Then rerun/refresh Memory Wiki.

### Option C: Cloud-synced folder

Use iCloud/Dropbox/Google Drive to place a local mirror in the VM and configure that path. This is easiest but can be slower/flakier.

## Crypto Transcript Indexing

The crypto transcript folder currently lives at:

```text
~/Documents/crypto-desk/transcripts
```

Markdown transcripts there are tagged as:

```text
crypto
crypto-desk
transcript
crypto-transcript
```

The indexer also infers tags such as:

```text
bitcoin
ethereum
coinbase
circle
silver
ai
legal
tax
hermes
bmad
shellforge
```

## API Endpoints

Memory/session endpoints:

- `GET /api/daily-logs`
- `GET /api/daily-log/:date`
- `GET /api/topics`
- `GET /api/topic/:id`
- `GET /api/memory`
- `GET /api/recent`

Knowledge endpoints:

- `GET /api/knowledge?q=bitcoin&tag=crypto&kind=crypto_transcript`
- `GET /api/knowledge/:id`
- `GET /api/tags`
- `GET /api/sources`

## Development

Run tests:

```bash
python3 tests/test_indexer.py
python3 -m py_compile src/*.py
```

Smoke-test APIs:

```bash
python3 src/server.py
curl http://localhost:8765/api/sources
curl 'http://localhost:8765/api/knowledge?q=bitcoin'
```

## File Structure

```text
memory-wiki/
├── config.example.json
├── public/index.html
├── src/indexer.py
├── src/server.py
├── tests/test_indexer.py
├── start.sh
└── README.md
```

## Privacy Notes

- `config.json` is gitignored.
- Indexed note/transcript content is served locally only.
- Do not deploy this publicly without adding authentication and reviewing private content exposure.
