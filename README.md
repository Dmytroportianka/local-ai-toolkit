# local-ai-toolkit

**100% local, private terminal AI tools powered by `llama.cpp`** — designed to be installed and tuned for your specific hardware, OS, shell, and workflow by your coding agent.

No cloud APIs, no subscriptions, and no hardcoded machine flags.

## What's Included

| Command | Model | Purpose |
| :--- | :--- | :--- |
| `ai` | Local text LLM | Quick terminal Q&A, piped diffs/logs, or Q&A from tagged PDFs (`--tag`, `--group`) |
| `aicmd` | Local text LLM | Natural language → runnable shell command with `[r]un/[c]opy/[e]dit/[?]explain/[a]refine/[N]o` |
| `aitag` | Local decision model (`Laya`) | Single-pass document grouping & multi-tagging into SQLite + `user.xdg.tags` xattrs |
| `aisearch` | Local text LLM + cache | Agentic search across PDFs/docs/notes + instant `--tag` / `--group` filters |
| `ailearn` | Local text LLM | Safely inspect binaries/scripts (`--help`, `man`, shell history) into Markdown tool cards |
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

## Privacy

- All inference runs locally via `llama.cpp` (`127.0.0.1`).
- Personal notes, folder maps, tool cards, and tag taxonomies live in `~/.config/ai-knowledge/` (never inside this repo).
- Text extraction cache and tags live in `~/.cache/aisearch/index.sqlite` (WAL mode) and optional Linux `user.xdg.tags` extended attributes.
