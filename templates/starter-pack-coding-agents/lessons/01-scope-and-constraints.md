# 01. Scope First, Demo Second

Welcome to `ailearn`! This starter volume is built directly from the real engineering history of creating `local-ai-toolkit` and `ailearn` itself. As you read it, you are also testing every core mechanic of the tool: paginated reading, click-to-select notes & AI explanations, deterministic quizzes, runnable Bun coding tasks, and spaced-repetition review.

## Why Most AI Coding Sessions Drift

An AI coding agent is extraordinarily fast at generating plausible code — which means **unclear scope turns into massive, fragile code at 10x speed**.

When someone prompts *"build me a learning platform"*, an agent naturally invents:
- User accounts, login screens, and cloud sync backends you never asked for
- Heavy external frameworks, build toolchains, and CDN dependencies
- Half-finished features that hide whether the core loop actually works

By contrast, when `ailearn` evolved from a tiny CLI viewer into a local study webapp, we stopped *before* writing code and wrote a **one-page scope contract**.

## Anatomy of an Effective Agent Scope

A good scope fits on a single screen and answers four concrete questions:

| Section | What It Locks Down | Example from `ailearn` |
|---|---|---|
| **Purpose** | The real user outcome, not a feature list | Study materials in order, recall weak spots, build skill without relying on remote answers |
| **Target Shape** | Exact entry points, storage, and data ownership | Files in `learn/<topic>/`, SQLite progress, loopback `127.0.0.1` webapp, stdlib Python |
| **Out of Scope** | Features the agent is **forbidden** to invent | No accounts, cloud sync, payments, certificates, or marketplace |
| **MVP Finish Line** | Observable behaviors that prove the job is done | Pick topic, read, pass quiz, unlock next chapter, survive restart, pass unit tests |

> **Rule of thumb:** The **Out of Scope** section often saves more engineering hours than the feature list. It prevents the agent from solving imaginary problems.

## Persistent Invariants Belong in `AGENTS.md`

Some rules apply to *every* prompt, not just one feature. Repeating them in every chat message wastes attention and invites mistakes.

In `local-ai-toolkit`, we put repository-wide guardrails in `AGENTS.md`:

1. **Never hardcode machine-specific runtime flags** inside committed scripts:
   - Threads, GPU layers, and context size belong in `~/.config/ai-knowledge/server.json`, read at runtime.
   - This keeps the repository portable across laptops, desktops, and CI runners.
2. **Never commit personal data** into the repository:
   - Usernames, hostnames, API keys, personal notes, and machine-specific tool cards stay in local config or vault directories.
3. **Always run the verification suite** before reporting completion:
   - And clean up any temporary test files or SQLite rows created during verification.

## Small Vertical Slices Beat Giant Prompts

Look at the real git history of `local-ai-toolkit`:
- **Commit 1**: Minimal wizard and core CLI snippets.
- **Commit 2–4**: Loopback enforcement, safety checks, CI tests, and GitHub Pages docs.
- **Commit 5–8**: `ainote` tagging, Sqids answer IDs, routed context, and timed note pruning.
- **Commit 9–12**: `ailearn` pack format & SQLite review → open-book reader → focused examination desk → tactile page corners.

Each slice left the repository **working, tested, and shippable**. When an agent works in small vertical slices, regressions are obvious immediately instead of buried under 4,000 lines of mixed changes.

## Answer Is Not Skill

Remote and local AI agents can generate working code in seconds. That changes *where* engineering value lives:

- **Typing syntax** is cheap.
- **Defining boundaries, spotting subtle bugs, verifying invariants, and holding architectural taste** is still your job.

That is why `ailearn` exists — and why this chapter ends with a checkpoint before Chapter 2 unlocks.
