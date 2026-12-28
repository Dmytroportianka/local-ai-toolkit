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
| `ailearn` | Offline / Optional AI + `tdf`/`glow`/`bun` | Offline-first local study webapp (`ailearn serve` on `127.0.0.1`) & CLI (`ailearn`, `ailearn <id\|topic>`, `install`, `validate`, `review`) with structured learning packs, SQLite progress/1-3-7d spaced review, deterministic quizzes + `bun test` coding tasks, provider-flexible optional AI feedback, and passive CLI tool cards (`--sync`, `--from-history`) |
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
├── templates/                # Starter templates, starter-pack-coding-agents/ & learn-pack-example/
└── tests/                    # Unit tests (no LLM server or network required)
```

## `ailearn` — Local Study & Mastery (Webapp + CLI)

> Remote AI can answer anything. Answer is not skill.

`ailearn` keeps Markdown/PDF files as the source of truth in `<vault>/learn/<topic>/`, stores progress, quiz attempts, notes, and 1/3/7-day spaced-repetition review state in SQLite (`~/.cache/ailearn/progress.sqlite`), and works **100% offline** with no accounts or cloud sync.

### Quick Start & Study Flow

On first start with an empty `learn/` folder, `ailearn` automatically seeds the built-in starter course **[`templates/starter-pack-coding-agents/`](templates/starter-pack-coding-agents/)** (*Working Effectively with AI Coding Agents*, distilled from the real commit history of building `local-ai-toolkit` — including a runnable Bun coding task).

```bash
# 1. Start right away (auto-seeds the starter coding-agents pack if learn/ is empty)
ailearn serve

# Or validate & install a pack explicitly from a folder or GitHub URL
ailearn validate templates/starter-pack-coding-agents
ailearn install templates/starter-pack-coding-agents

# 2. List topics, lessons, and DONE / NEXT / LOCKED progress
ailearn

# 3. Study in the local loopback open-book webapp (http://127.0.0.1:8765) OR in the terminal
ailearn serve
ailearn 1 --viewer glow

# 4. Review wrong answers, weak topics/tags, and due repetitions (1, 3, 7 days)
ailearn review
```

Example terminal output:

```text
Pack: templates/starter-pack-coding-agents
  Title:     Working Effectively with AI Coding Agents [00-working-with-coding-agents] v1.0.0 (beginner-to-intermediate · 1.5h · MIT)
  Author:    local-ai-toolkit
  Content:   4 lesson(s), 4 quiz(zes), 15 question(s), pass >= 80%
  Status:    VALID

Topic: 00-working-with-coding-agents (0/4 done) [pack · beginner-to-intermediate · 1.5h]
  [1] [NEXT]   00-working-with-coding-agents/lessons/01-scope-and-constraints.md — 01. Scope First, Demo Second [4q]
  [2] [LOCKED] 00-working-with-coding-agents/lessons/02-verification-and-hardening.md — 02. Verification Loops & Security Hardening [3q]
  [3] [LOCKED] 00-working-with-coding-agents/lessons/03-iterative-ux-critique.md — 03. Iterative Taste & Visual Critique [4q]
  [4] [LOCKED] 00-working-with-coding-agents/lessons/04-context-and-agent-workflows.md — 04. Context Hygiene, Privacy & Retaining Skill [4q]
```

### Learning Pack Format

See [`templates/starter-pack-coding-agents/`](templates/starter-pack-coding-agents/) (full 4-chapter starter & live demo pack) and [`templates/learn-pack-example/`](templates/learn-pack-example/) (minimal 2-chapter reference pack):

```text
learn/<topic>/
  manifest.json        # id, title, author, version, license, level, estimated_hours, pass_threshold, lessons
  lessons/
    01-intro.md
    02-core-model.md
  quizzes/
    01-intro.json      # select_one, select_many, fill_blank, short_text, explain, code / code_fix, tags
    02-core-model.json
  project/
    README.md
    rubric.md
  sources.md
```

### AI Provider Privacy Rules (`~/.config/ai-knowledge/ailearn.json`)

- **Not required for core studying**: reading lessons, deterministic quiz grading (`select_one`, `select_many`, `fill_blank`, `code` via `bun test`), unlocking lessons, progress, review scheduling, and pack install/validation all work with `provider: "none"`.
- **Flexible providers**: `none` (default), `local` (`llama.cpp` loopback), `agy`, `codex`, `claude`, `opencode`, `command`, or `openai-compatible`.
- **Strict privacy guard**: remote providers require explicit `allow_remote: true` or per-action confirmation, show the provider name before sending, send only the current lesson/question/answer/rubric (never the whole vault), and cache responses locally in SQLite.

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
