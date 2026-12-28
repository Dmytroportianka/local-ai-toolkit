# 02. Verification Loops & Security Hardening

An AI coding agent that cannot run checks is flying blind. One of the biggest leaps in agent quality comes not from switching models, but from giving the agent **fast, deterministic verification loops** and explicit **threat-model boundaries**.

## The Real Security Hardening of `local-ai-toolkit`

Early prototypes often work on the happy path while leaving quiet footguns. During the hardening commits of `local-ai-toolkit`, four concrete boundaries were locked down and backed by automated tests:

1. **Strict loopback network isolation**:
   - Local inference (`llama.cpp`) and `ailearn serve` must bind and talk only to loopback (`127.0.0.1`, `localhost`, `::1`).
   - Binding `0.0.0.0` exposes a local service to the entire LAN; `urlopen` calls must also disable HTTP proxies and redirects so a local request cannot silently leave the machine.
2. **Passive-by-default tool inspection**:
   - `ailearn --from-history` builds CLI tool cards. Executing `<unknown-binary> --help` automatically on random binaries from shell history is risky.
   - Instead, default extraction reads `man` pages, package metadata, and script header comments passively. Running `--help` requires explicit `--exec-help <tool>` opt-in with a strict timeout and empty temp working directory.
3. **Human confirmation on risky shell commands**:
   - `aicmd` never executes control characters or non-TTY input, warns on destructive patterns (`rm -rf`, `dd`, `mkfs`), and requires typing exact `RUN` confirmation.
4. **Path traversal & privacy guards in learning packs**:
   - `ailearn validate` rejects lesson or quiz paths that escape the pack directory (`../escape.md`) and requires explicit opt-in before sending excerpts to a remote AI provider.

## Bugs Only Deterministic Checks Catch

Several real bugs during `ailearn`'s development looked completely plausible in code review — until automated checks or targeted verification caught them:

| Bug Encountered | Why Visual Skimming Missed It | Deterministic Check That Caught / Prevented It |
|---|---|---|
| **Inline JS syntax errors** inside Python string templates | `python3 -m py_compile` only parses Python, not embedded `<script>` blocks | Extracting `<script>` and validating via `bun build` on every edit |
| **CSS `filter` breaking 3D page flips** | `filter: brightness(...)` looks harmless in `@keyframes` | Spec check: any non-`none` `filter` flattens `preserve-3d` and breaks `backface-visibility` |
| **WCAG contrast drops near book spine & stained corners** | Looked artistic at a glance in dark mode | Python script computing exact blended RGB contrast across Crest, Mid, Outer, and Spine zones in both Light & Dark modes |
| **Nested ordered lists repeating `1.`** | Worked fine on flat lists | Direct `bun -e` test running `renderMarkdown()` on real lesson Markdown with indented sub-bullets |
| **Stale running server** | Edits were saved in repo and synced, yet browser still showed old UI | Checking `pgrep` / `ps lstart` revealed the old `ailearn serve` process still held previous HTML in memory |

## Designing Your Agent Verification Command

Whenever you ask a coding agent to make non-trivial edits, give it a single chained verification command to run before reporting done:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m py_compile lib/*.py \
  && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -q
```

Why chained checks work so well:
- **Fast (< 1 second)**: The agent runs them after *every* meaningful change without burning minutes.
- **Objective**: Tests do not get tired, polite, or fooled by confident explanations.
- **Regression-proof**: Every bug you hit once (like broken relative links, path traversal, or nested list numbering) becomes a permanent test case so neither you nor an agent can reintroduce it later.

## Hands-On Check Ahead

In this chapter's quiz, you will also try `ailearn`'s **Bun Coding Workbench** — writing a small loopback-host guard function checked against both **open** and **hidden** test cases!
