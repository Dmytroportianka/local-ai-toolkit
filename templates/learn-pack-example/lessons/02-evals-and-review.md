---
title: Deterministic Evals & Spaced Review
---

# Deterministic Evals & Spaced Review

An AI answer is not skill. Real engineering skill comes from checking your own recall, catching blind spots early, and revisiting weak areas on a schedule.

## 1. Deterministic First, AI Second

Whenever correctness can be verified deterministically, prefer deterministic checks over an LLM judge:

- **Multiple-choice (`select_one`, `select_many`)** and **fill-in-the-blank (`fill_blank`)** grade instantly and reproducibly offline.
- **Unit tests** (such as open + hidden test suites) verify code behavior without guesswork.
- **Optional AI feedback** is best reserved for open-ended explanations, code-reading walkthroughs, or summarizing recurring weak spots.

## 2. Spaced Repetition (1 / 3 / 7 Days)

When you miss a question:
1. It enters your **Review** queue and schedules a retry for **+1 day**.
2. Answering it correctly on retry pushes the next review out to **+3 days**, then **+7 days**, before marking it mastered.
3. Tracking **tags** on every question lets you spot systematic weak topics instead of random one-off mistakes.

## 3. Measuring Improvement

Before adopting a new prompt, model, or retrieval pipeline, define a small fixed evaluation set and measure pass rate, latency, and failure modes before and after the change.

Next, check the mini-project instructions in [project/README.md](../project/README.md) and its grading criteria in [project/rubric.md](../project/rubric.md).
