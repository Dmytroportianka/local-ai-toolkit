# local-ai-toolkit

**Food for your coding agent (Codex, Claude Code, Antigravity / AGY, OpenCode)** — feed this repo to your agent and it will **interactively set up and tune** your own small, 100% local terminal AI toolkit for your exact hardware, OS, and shell.

🌐 **GitHub Page:** https://dmytroportianka.github.io/local-ai-toolkit/

Built for **local-first privacy** (loopback-enforced `127.0.0.1` / `::1` / `localhost` by default; non-loopback hosts are refused unless `LOCAL_AI_ALLOW_REMOTE=1`), **remote/offline locations** (flights, trains, zero Wi-Fi), and everyday terminal speed — with no cloud APIs, no subscriptions, and no hardcoded machine flags.

## What's Included

| Command | Model | Purpose |
| :--- | :--- | :--- |
| `ai` | Local text LLM | Quick terminal Q&A, piped diffs/logs, or Q&A from tagged files (`--tag [tag]`, `--auto-tag`, `--group`) |
| `aicmd` | Local text LLM | Natural language → runnable shell command with `[r]un/[c]opy/[e]dit/[?]explain/[a]refine/[N]o` |
| `aitag` | Local decision model (`Laya`) | Single-pass document grouping & multi-tagging into SQLite + `user.xdg.tags` xattrs |
| `aisearch` | Local text LLM + cache | Agentic search across PDFs/docs/notes + instant `--tag` / `--group` filters |
| `ailearn` | Local text LLM | Reads `man`, package info, and script headers (passive by default; `--exec-help` opt-in) into Markdown tool cards |
| `ainote` | Local decision model (`Laya`) | Capture thoughts into Obsidian/notes with topic splitting, tags, `[[wikilinks]]`, and expiry detection |
| `aihelp` | *(instant, no LLM)* | Cheat sheet, reindex maintenance table, and live `llama.cpp` + folder status |
| `opencode-local` | Local text LLM | Launch OpenCode strictly against your local `llama.cpp` server (`--standalone`) |

## Install with Your Coding Agent (Recommended)

1. Clone this repository:
   ```bash
   git clone https://github.com/Dmytroportianka/local-ai-toolkit.git local-ai-toolkit
   cd local-ai-toolkit
   ```
2. Open your coding agent (OpenCode, Claude Code, Codex, Antigravity, etc.) in this directory and ask:
   > **"Follow `SETUP.md` to install and tune `local-ai-toolkit` for my machine."**

Your agent will:
- Probe your OS, shell (`fish`/`zsh`/`bash`), CPU, RAM, and GPU.
- Benchmark CPU vs. GPU (`llama bench`) to choose fast, **stable** `llama service` flags.
- Pick models sized for your hardware and write `~/.config/ai-knowledge/server.json`.
- Install `lib/` + `bin/` into `~/.local/` and seed `~/.config/ai-knowledge/` from your own shell history and tools.
- Run an end-to-end verification suite before finishing.

## Repository Layout

```text
local-ai-toolkit/
├── README.md        # Overview & agent-first install instructions
├── AGENTS.md        # Entry point for coding agents
├── SETUP.md         # Interactive setup & tuning wizard for coding agents
├── bin/             # Portable Python 3 CLI tools (stdlib-only)
├── lib/             # Shared cross-platform config, KB, SQLite, and llama.cpp client helpers
└── templates/       # Clean starter templates for ~/.config/ai-knowledge/
```

## Security, Privacy & Testing

- **Loopback enforced by default**: `lib/local_ai_kb.py` validates `host` in `~/.config/llama.cpp/service.json` and `--host` in `~/.config/ai-knowledge/server.json` against loopback addresses (`127.0.0.1`, `::1`, `localhost`), refusing non-loopback endpoints unless `LOCAL_AI_ALLOW_REMOTE=1` is explicitly set.
- **Passive tool inspection**: `ailearn` only reads script headers, package metadata, and `man` pages by default. Running `<binary> --help` requires explicit `--exec-help` (3s timeout, not a sandbox).
- **Confirmation before execution**: `aicmd` never executes generated or edited commands without explicit confirmation, and applies heuristic destructive-command warnings (not a security boundary).
- **Local storage**: Personal notes, folder maps, tool cards, and tag taxonomies live in `~/.config/ai-knowledge/`; extraction cache and tags live in `~/.cache/aisearch/index.sqlite` (WAL mode) and optional Linux `user.xdg.tags` extended attributes.

### Run Tests

```bash
python3 -m unittest discover -s tests -v
```
