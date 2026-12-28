# `local-ai-toolkit` — Coding Agent Setup Wizard

This guide is a step-by-step playbook for a coding agent setting up `local-ai-toolkit` on a user's machine. Follow Phases 1–6 in order, adapting to the user's hardware, OS, shell, and preferences.

---

## Phase 1 — Interactive Discovery

Ask the user a few quick questions before installing:
1. **Which commands do you want?** (Default: all 8 — `ai`, `aicmd`, `aitag`, `aisearch`, `ailearn`, `ainote`, `aihelp`, `opencode-local`).
2. **Which document folders should `aihelp` and `folders.md` track?** (Default: `~/Documents`, `~/Downloads`, and any notes folder like `~/Notes` or `~/obsidian`).
3. **Do you want OCR for scanned PDFs/images?** (Requires `tesseract`; ask before installing system packages).
4. **Do you use OpenCode?** (Only needed if installing `opencode-local`).

---

## Phase 2 — Hardware & Environment Probe + Benchmark

Run read-only checks to understand the target machine:
1. **OS & Shell**:
   - `uname -s`, `/etc/os-release` (Linux) or `sw_vers` (macOS), `$SHELL`.
2. **CPU, RAM, GPU**:
   - Linux: `lscpu | head -n 20`, `free -h`, `nvidia-smi` (if present), `llama serve --list-devices`.
   - macOS: `sysctl -n hw.ncpu hw.memsize`, `system_profiler SPDisplaysDataType`.
3. **Dependencies**:
   - Required: `python3` (>= 3.10), `llama` (`llama.cpp` CLI supporting `llama service` and router mode).
   - Recommended for `aisearch` / `aitag`: `pdftotext`, `pdftoppm`, `pdfinfo` (`poppler`), `pandoc`, `tesseract` (optional OCR), `getfattr`/`setfattr` (Linux xattrs).
   - Optional for `opencode-local`: `opencode`.
4. **Benchmark (`llama bench`)** *(stop `llama service` first if already running so benchmarks are idle)*:
   - Run a short CPU vs. GPU comparison on their primary text model:
     - CPU: `llama bench -m <gguf> -dev none -t <cores_or_perf_cores> -p 256 -n 32 -r 1 --no-warmup`
     - GPU/Metal/Vulkan: `llama bench -m <gguf> -p 256 -n 32 -r 1 --no-warmup`
   - **Integrated GPU stability check (Linux Intel/AMD Vulkan)**:
     - Also run a longer prompt-depth check (`-d 4096 -p 512 -n 16`).
     - If Vulkan hits `vk::Device::waitForFences: ErrorDeviceLost` (common on Linux Intel `i915` GPU hangchecks) or is slower than CPU, **choose `--device none` (CPU)** with the fastest thread count!

---

## Phase 3 — Model Sizing Guide

Recommend and download (`llama download <hf-repo>`) models appropriate for the user's hardware:

| Hardware Tier | Recommended Text Model | Notes |
| :--- | :--- | :--- |
| CPU-only / 8–16 GB RAM | `ggml-org/Qwen3-4B-GGUF:Q4_K_M` | Fast on CPU (~6–10 tok/s), great for Q&A, `aicmd`, `aisearch` |
| Apple Silicon 16–32 GB / 8–16 GB VRAM | 7B–14B `Q4_K_M` (e.g. Qwen3-8B / Qwen2.5-Coder-7B) | Strong tool & coding quality |
| 24 GB+ VRAM / 64 GB+ Unified RAM | 14B–32B `Q4_K_M` | Strongest local quality & reasoning |

For **`aitag`** and **`ainote`** (fast single-pass classification, multi-tagging, and expiry detection via `/v1/systemone`):
- Download `ggml-org/Laya-GGUF:Q8_0` (~430 MB, `output_modalities: ["decisions"]`).

---

## Phase 4 — Configure & Install

1. **Create directories**:
   ```bash
   mkdir -p ~/.local/bin ~/.local/lib ~/.config/ai-knowledge/tools
   ```
2. **Write `~/.config/ai-knowledge/server.json`** (see `templates/server.example.json`):
   - Set `llama_service_args` based on Phase 2 benchmarks.
   - **CRITICAL**: Always include `"--batch-size", "2048", "--ubatch-size", "2048"` (default `512` breaks `Laya-GGUF:Q8_0` encoder calls when classifying against 10+ tags!).
   - Example CPU laptop config:
     ```json
     {
       "llama_service_args": [
         "--device", "none",
         "--threads", "6",
         "--parallel", "2",
         "--ctx-size", "32768",
         "--batch-size", "2048",
         "--ubatch-size", "2048",
         "--flash-attn", "on",
         "--cache-type-k", "q8_0",
         "--cache-type-v", "q8_0"
       ],
       "default_folders": [
         "~/Documents",
         "~/Downloads",
         "~/.config/ai-knowledge"
       ]
     }
     ```
3. **Install library, starter learning pack, and scripts**:
   - Copy `lib/*.py` → `~/.local/lib/` (`local_ai_kb.py`, `ailearn_core.py`, `ailearn_web.py`).
   - Copy `templates/starter-pack-coding-agents/` → `~/.local/share/local-ai-toolkit/starter-pack-coding-agents/` (auto-seeded on first `ailearn` / `ailearn serve` run when `learn/` is empty).
   - Copy selected scripts from `bin/` → `~/.local/bin/` and `chmod +x` them.
   - Verify `~/.local/bin` is in `PATH` for the user's shell (`fish`, `zsh`, or `bash`); add it to their shell rc if missing.
   - *(Optional)* Ask if the user wants terminal-startup event/diary/review/learn reminders and automatic pruning of expired `delete_after` notes; if yes, run `ainote --install-hook <fish|bash|zsh>` (diary reminders ask once a day after `20:00` by default — customize with `ainote --diary-config HH:MM|off` and optionally enable desktop notifications with `ainote --install-diary-timer`).
4. **Seed `~/.config/ai-knowledge/`** (only copy templates that do not already exist):
   - `templates/README.md` → `~/.config/ai-knowledge/README.md`
   - `templates/tools.md` → `~/.config/ai-knowledge/tools.md`
   - `templates/folders.md` → `~/.config/ai-knowledge/folders.md`
   - `templates/ways-of-work.md` → `~/.config/ai-knowledge/ways-of-work.md`
   - `templates/profile.md` → `~/.config/ai-knowledge/profile.md` *(optional brief personal context)*
   - `templates/tags.md` → `~/.config/ai-knowledge/tags.md`
5. **Start `llama service`**:
   - Run `llama service start <llama_service_args from server.json>` and verify `curl -s http://127.0.0.1:9931/v1/models` returns HTTP 200.

---

## Phase 5 — Personalize Knowledge Base

1. **Customize `ways-of-work.md`, `folders.md`, and `tags.md`** for the user's OS, package manager, shell, and personal folders.
2. **Generate tool cards from the user's own environment**:
   - Run `ailearn --from-history 12` (passive by default: reads `man`, package metadata, and script headers; add `--exec-help` only for trusted tools that lack `man` pages).
   - Run `ailearn --sync` to learn custom scripts in `~/.local/bin` / `~/.bun/bin`.

---

## Phase 6 — Mandatory Verification Suite

Run all of these checks before reporting completion (and clean up temp test files afterward):
1. `which ai aicmd aitag aisearch ailearn ainote aihelp opencode-local` (for installed commands).
2. `ai what is the tallest mountain` → concise direct answer, no `<think>` tags, exit 0.
3. `aicmd --print list pdf files modified in the last 7 days` → clean single command, no markdown fences, exit 0.
4. **End-to-end `aitag` + `aisearch` + `ai --tag` test**:
   - Create a temp folder `/tmp/toolkit_verify` with an ALL-CAPS sample document (e.g. `scan_0482.txt` or PDF with `"STATE DEPARTMENT OF MOTOR VEHICLES\nCLASS D OPERATOR PERMIT\nNAME: JANE DOE\nEXPIRES: 2029-05-11"`).
   - Run `aitag /tmp/toolkit_verify` → verify `[identity]` + `drivers-license`.
   - Run `aisearch -d /tmp/toolkit_verify --tag drivers-license` → instant match.
   - Run `ai -d /tmp/toolkit_verify --tag drivers-license when does the permit expire` → answers `2029-05-11`.
   - Run `ainote --yes --vault /tmp/toolkit_verify "my keyboard type is dasbob"` and `ai --tag -d /tmp/toolkit_verify what keyboard do I use?` → creates `hardware/Dasbob Keyboard.md` and auto-detects tag `hardware`.
   - Clean up `/tmp/toolkit_verify` and delete its rows from `~/.cache/aisearch/index.sqlite`.
5. `aihelp` → completes in `< 0.5s`, shows running server, tool cards, and folder table.
6. `opencode-local models` (if installed) → shows only `llama-cpp/...` and does NOT modify `~/.config/opencode/opencode.json`.

---

## Hard-Won Pitfalls Reference (Preserved in `bin/` & `lib/`)

1. **Laya ModernBERT batch limit**: `Laya-GGUF:Q8_0` evaluates `state + all questions` in one physical microbatch. Default `--ubatch-size 512` fails on real documents (`input (630 tokens) is too large`). Always use `--batch-size 2048 --ubatch-size 2048` + `classify_with_retry()`.
2. **Laya casing & generic filenames**: `Laya` is cased ModernBERT; raw ALL-CAPS PDF headers (`STATE DEPARTMENT...`) and generic filenames (`scan_0482.pdf`) degrade scores. `normalize_for_decision()` title-cases ALL-CAPS lines (preserving small prepositions) and strips generic `scan_*`/`IMG_*` filenames.
3. **SQLite concurrency**: `aitag` / `aisearch` / `ai` share `~/.cache/aisearch/index.sqlite`. Always use `PRAGMA journal_mode=WAL`, `PRAGMA busy_timeout=30000`, and commit `INSERT INTO files` **before** making HTTP calls to `llama.cpp`.
4. **OpenCode background service**: `opencode` ignores `OPENCODE_CONFIG_CONTENT` unless `--standalone` is passed.
5. **Leading-flag CLI parsing**: Never use `argparse` across the whole prompt in `ai`/`aicmd`/`aisearch`; stop flag parsing at the first non-`-` argument so `ai what does rm -rf do` works unquoted.
6. **Passive-by-default doc extraction**: `ailearn` reads script headers, package metadata, and `man` pages by default; `--exec-help` is explicit opt-in for named tools only (cannot combine with `--sync` or `--from-history`), runs in an empty temp dir with `DISPLAY=""`, `WAYLAND_DISPLAY=""`, `stdin=DEVNULL`, and a 3s timeout, with no `-h` fallback (not a sandbox).
7. **Loopback enforcement**: `lib/local_ai_kb.py` prepends `--host 127.0.0.1` when starting `llama service` without an explicit `--host`, checks `LLAMA_ARG_HOST`, and routes HTTP calls through `urlopen_local()` (refuses non-loopback hosts and non-`http` schemes, ignores proxies, and disables redirects unless `LOCAL_AI_ALLOW_REMOTE=1` is set).
8. **Laya thresholds**: `aitag` defaults (`--threshold 0.50`, `--min-group-conf 0.35`) are heuristic starting points — tune them on your own documents if needed.
