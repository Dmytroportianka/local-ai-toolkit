# 04. Context Hygiene, Privacy & Retaining Skill

Working effectively with AI agents is not only about *how* you prompt — it is also about **what context you send**, **which model handles which job**, and **how you keep ownership of your own knowledge**.

## 1. Minimal Scoped Context Beats Context Dumping

A common mistake with AI tools is shoving an entire repository or notes vault into every request. More tokens does **not** automatically mean better answers:
- Irrelevant notes dilute attention and cause hallucinations.
- Larger prompts multiply latency, VRAM pressure, and cost.
- Sending whole vaults to remote endpoints creates unnecessary privacy exposure.

Look at how `local-ai-toolkit` structures context across its tools:

| Tool | Context Strategy | Why It Works |
|---|---|---|
| `ai` | Minimal runtime context by default + routed local context (`--context auto`) + 24h Sqids reply chains | Fast answers with just the relevant workspace, system, or note context |
| `ainote` | Structured frontmatter, predefined tag & resource taxonomy, timed `until:` expiry | Prevents notes from becoming an unsearchable junk drawer |
| `ailearn` | Sends **only** the current excerpt, question, answer, or rubric — **never** the whole vault | Keeps explanations sharp, cacheable, and private |

## 2. Route Work to the Right Layer (Zero-AI → Local → Frontier)

Not every step needs a giant frontier model. Good agentic workflows follow a **three-tier ladder**:

1. **Deterministic code first (Zero AI)**:
   - Pack validation, SQLite progress tracking, 1/3/7-day spaced-repetition scheduling, multiple-choice/fill-blank grading, and Bun code test execution all run **100% deterministically and offline** with provider `none`.
   - Never ask an LLM to do what 20 lines of deterministic Python or a unit test does with 100% accuracy.
2. **Small fast local models (`llama.cpp` on `127.0.0.1`)**:
   - Great for quick terminal questions (`ai`), shell one-liners (`aicmd`), note tagging (`ainote`), and private offline study explanations.
3. **Frontier coding agents (`agy`, `claude`, `codex`, `opencode`)**:
   - Best saved for multi-file architecture, deep cross-cutting debugging, visual/UX iteration, and periodic high-level synthesis (like pruning messy notes or reviewing weak spots).

## 3. Privacy Boundaries That Actually Hold

In `ailearn`, provider flexibility is paired with strict defaults:
- **Default provider is `none` or `local`** — nothing leaves your machine unless you opt in.
- **Explicit confirmation** (`allow_remote` or per-action confirm) before any excerpt or answer is sent to a remote CLI or OpenAI-compatible endpoint.
- **Visible provider attribution & local SQLite caching** so you always see *which* provider/model answered and avoid re-sending identical questions.
- **Clipboard escape hatch (`⎘ Copy`)**: Clicking any paragraph or question lets you copy clean, bounded context (`Topic + Lesson + Excerpt + Question`) to paste into any external AI client of your choice — keeping *you* in control of what leaves your machine.

## 4. Closing the Loop: Build With Agents, Learn Without Crutches

The fastest engineers in the AI era do two things simultaneously:
1. They delegate boilerplate, research, and rapid iteration to coding agents with tight scopes and automated tests.
2. They **deliberately study the underlying concepts** (architecture, failure modes, algorithms, browser/runtime mechanics) so they can spot subtle bugs, judge trade-offs, and direct agents accurately.

Now pass this final checkpoint to complete Volume I — and check [`project/README.md`](../project/README.md) if you want a hands-on capstone exercise for your next agent-assisted project!
