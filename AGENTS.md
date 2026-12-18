# Agent Instructions

When the user asks you to install, set up, or tune `local-ai-toolkit`:

1. **Read and follow [`SETUP.md`](SETUP.md) in order.**
2. **Never hardcode machine-specific `llama` flags** (threads, device, GPU layers, context size) inside `bin/*` scripts. Write them to `~/.config/ai-knowledge/server.json`, which `lib/local_ai_kb.py` reads at runtime.
3. **Never commit personal data** (usernames, hostnames, API keys, personal docs, or machine-specific `tools/*.md` cards) into this repository. Personal knowledge belongs in `~/.config/ai-knowledge/`.
4. **Always run the Phase 6 verification suite** in `SETUP.md` (and clean up temporary test files/SQLite rows afterward) before reporting completion.
