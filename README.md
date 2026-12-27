# local-ai-toolkit

[![CI](https://github.com/Dmytroportianka/local-ai-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/Dmytroportianka/local-ai-toolkit/actions/workflows/ci.yml)

**Food for your coding agent (Codex, Claude Code, Antigravity / AGY, OpenCode)** — feed this repo to your agent and it will **interactively set up and tune** your own small terminal AI toolkit backed by local `llama.cpp` models for your exact hardware, OS, and shell.

🌐 **GitHub Page:** https://dmytroportianka.github.io/local-ai-toolkit/

Built for **local-model, loopback-only inference** (`127.0.0.1` / `::1` / `localhost` over plain `http://`, with HTTP proxies and redirects disabled by default; non-loopback hosts are refused unless `LOCAL_AI_ALLOW_REMOTE=1`), **offline locations** (flights, trains, zero Wi-Fi), and everyday terminal speed — with no cloud inference APIs, no subscriptions, and no hardcoded machine flags.

## What's Included

| Command | Model | Purpose |
| :--- | :--- | :--- |
| `ai` | Local text LLM | Quick terminal Q&A, piped diffs/logs, 24h follow-ups (`-r ID`, `--history`), runtime & routed local context (`--context`, `--no-context`), or Q&A from tagged files (`--tag [tag]`, `--auto-tag`, `--group`) |
| `aicmd` | Local text LLM | Natural language → runnable shell command with `[r]un/[c]opy/[e]dit/[?]explain/[a]refine/[N]o` |
| `aitag` | Local decision model (`Laya`) | Single-pass document grouping & multi-tagging into SQLite + `user.xdg.tags` xattrs |
| `aisearch` | Local text LLM + cache | Agentic search across PDFs/docs/notes + instant `--tag` / `--group` filters |
| `ailearn` | Local text LLM + `tdf`/`glow` | Browse & study ordered `learn/` topics (`ailearn`, `ailearn <id\|topic>`) in `tdf`/PDF viewer or `glow` with quiz-gated unlocking, OR passively generate Markdown CLI tool cards (`--sync`, `--from-history`) |
| `ainote` | Local decision model (`Laya`) | Capture thoughts & daily diary into Obsidian/notes with topic splitting, aggressive multi-tagging, `uses`/`grows` resources, `[[wikilinks]]`, timed/manual deletion, startup event hooks, after-8pm diary reminders, and deep review (`--until`, `--diary`, `--diary-config`, `--events`, `--review`) |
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
├── .github/workflows/ci.yml  # Python compile, unit tests, and CLI --help smoke checks
├── README.md                 # Overview & agent-first install instructions
├── AGENTS.md                 # Entry point for coding agents
├── SETUP.md                  # Interactive setup & tuning wizard for coding agents
├── bin/                      # Portable Python 3 CLI tools (stdlib-only)
├── lib/                      # Shared cross-platform config, KB, SQLite, and llama.cpp client helpers
├── templates/                # Clean starter templates for ~/.config/ai-knowledge/
└── tests/                    # Unit tests (no LLM server or network required)
```

## Security, Privacy & Testing

What the code enforces—and what it does not:

- **Loopback-only local model calls**: `lib/local_ai_kb.py` validates `host` in `~/.config/llama.cpp/service.json`, `--host` in `~/.config/ai-knowledge/server.json`, `LLAMA_ARG_HOST`, and every request URL in `urlopen_local()` against loopback addresses (`127.0.0.1`, `::1`, `localhost`) over `http://`, with `HTTP_PROXY`/`ALL_PROXY` ignored and HTTP redirects disabled. Non-loopback endpoints are refused unless `LOCAL_AI_ALLOW_REMOTE=1` is explicitly set.
- **Not "private by magic"**: Inference runs against a local `llama.cpp` server rather than a cloud API, but notes, tool cards, and `~/.cache/aisearch/index.sqlite` are stored in plaintext on your local disk (respecting your OS file permissions). Initial model downloads (`llama download`) and any cloud coding agent you use to run `SETUP.md` still use the network; `opencode-local` only locks OpenCode's provider config to `llama-cpp` and does not sandbox OpenCode itself.
- **Passive tool inspection**: `ailearn` only reads script headers, package metadata, and `man` pages by default. Running `<tool> --help` requires explicit `--exec-help` on named tools only (cannot be combined with `--sync` or `--from-history`, runs in an empty temp dir with a 3s timeout, no `-h` fallback, not a sandbox).
- **Confirmation before execution**: `aicmd` never auto-executes (prints only with `-p`/`--print` or non-TTY stdin/stdout), rejects control/escape characters, requires `[r]un` before executing, and requires typing `RUN` for commands matching heuristic destructive-command patterns (not a security boundary).
- **Local storage**: Personal notes, folder maps, tool cards, and tag taxonomies live in `~/.config/ai-knowledge/`; extraction cache and tags live in `~/.cache/aisearch/index.sqlite` (WAL mode) and optional Linux `user.xdg.tags` extended attributes; 24-hour `ai` Q&A history with short Sqids lives in `~/.cache/ai/history.sqlite`.

### Run Tests

```bash
python3 -m unittest discover -s tests -v
```
