# Internal Tools & Shortcuts

## Local AI Toolkit (~/.local/bin)
- `ai <question>`: quick local Q&A (`-t` thinking, `-k` knowledge, `--tag [tag]` / `--auto-tag` / `--group <grp>` answer from tagged files)
- `aicmd <task>`: natural language to shell command (`-p` to print only)
- `aisearch [-d dir] <query>`: agentic local folder/PDF search (`-k` searches `~/.config/ai-knowledge`, `--tag` / `--group`)
- `aitag [path]`: classify & tag files/PDFs locally with Laya decision model (`--list`, `--find <tag>`, `--dry-run`, `--clear`)
- `ailearn <tool>` / `--sync` / `--from-history`: learn CLI binaries into `~/.config/ai-knowledge/tools/<name>.md`
- `ainote <thought>`: capture thoughts into `~/obsidian/thoughts` using Laya decision-model tagging, atomic topic splitting, `[[wikilinks]]`, expiry detection, and `aitag` (`--yes`, `--llm`, `--link`, `--check-expiry`, `--list`)
- `aihelp [-s] [dir...]`: show AI commands cheat sheet, best workflows, and live reindex status
- `opencode-local`: run OpenCode using local llama.cpp model

## Preferences
- Add your custom scripts, shell aliases, and preferred CLI tools here.
