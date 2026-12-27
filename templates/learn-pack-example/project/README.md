# Mini-Project: Author Your Own Learning Pack

Create a 2-lesson learning pack on any engineering topic you want to master (e.g., Git internals, SQL indexing, or HTTP caching).

## Requirements

1. Create a folder with `manifest.json`, `lessons/`, `quizzes/`, and `sources.md`.
2. Include at least one `select_one` or `select_many` question and one `fill_blank` or `short_text` question per lesson, tagged with topic tags.
3. Validate the pack with `ailearn validate <your-pack-dir>` until it prints `Status: VALID` with zero errors.
4. Install it into your vault with `ailearn install <your-pack-dir>` and complete both lessons via `ailearn serve` or the CLI.

See [rubric.md](rubric.md) for self-evaluation criteria.
