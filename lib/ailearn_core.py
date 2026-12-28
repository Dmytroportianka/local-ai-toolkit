"""Core engine for ailearn: learning packs, validator, SQLite progress/review, provider adapter, and installer."""

from datetime import date, datetime, timedelta
import hashlib
import json
import os
import re
import shlex
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

import local_ai_kb

DEFAULT_PASS_THRESHOLD = 0.80
REVIEW_INTERVALS_DAYS = (1, 3, 7)
PACK_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
SAFE_GH_SHORTHAND_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
VALID_QUESTION_TYPES = {
    "select_one",
    "select_many",
    "fill_blank",
    "short_text",
    "explain",
    "code",
    "code_fix",
    "code_reading",
    # Legacy aliases
    "mcq",
    "short",
    "freetext",
}
VALID_PROVIDERS = (
    "none",
    "local",
    "agy",
    "codex",
    "claude",
    "opencode",
    "command",
    "openai-compatible",
)
REMOTE_PROVIDERS = frozenset({"agy", "codex", "claude", "opencode"})


def get_ailearn_db_path() -> str:
    return os.path.expanduser(os.environ.get("AILEARN_DB") or "~/.cache/ailearn/progress.sqlite")


def get_ailearn_config_path() -> str:
    return os.path.expanduser(
        os.environ.get("AILEARN_CONFIG") or os.path.join(local_ai_kb.KNOWLEDGE_DIR, "ailearn.json")
    )


def load_ailearn_config() -> dict:
    defaults = {
        "provider": "none",
        "model": "",
        "command": "",
        "endpoint": "",
        "allow_remote": False,
    }
    cfg_path = get_ailearn_config_path()
    try:
        with open(cfg_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            return defaults
    except (OSError, ValueError):
        return defaults

    merged = dict(defaults)
    prov = str(raw.get("provider") or "none").strip().lower()
    merged["provider"] = prov if prov in VALID_PROVIDERS else "none"
    merged["model"] = str(raw.get("model") or "").strip()
    merged["command"] = str(raw.get("command") or "").strip()
    merged["endpoint"] = str(raw.get("endpoint") or "").strip()
    merged["allow_remote"] = bool(raw.get("allow_remote", False))
    return merged


def save_ailearn_config(cfg: dict) -> dict:
    prov = str(cfg.get("provider") or "none").strip().lower()
    if prov not in VALID_PROVIDERS:
        raise ValueError(f"Unsupported provider '{prov}' (expected {', '.join(VALID_PROVIDERS)})")
    clean = {
        "provider": prov,
        "model": str(cfg.get("model") or "").strip(),
        "command": str(cfg.get("command") or "").strip(),
        "endpoint": str(cfg.get("endpoint") or "").strip(),
        "allow_remote": bool(cfg.get("allow_remote", False)),
    }
    cfg_path = get_ailearn_config_path()
    os.makedirs(os.path.dirname(cfg_path), exist_ok=True)
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(clean, f, indent=2, sort_keys=True)
        f.write("\n")
    return clean


def _is_within_dir(base_dir: str, target_path: str) -> bool:
    base_real = os.path.realpath(base_dir)
    target_real = os.path.realpath(target_path)
    try:
        return os.path.commonpath([base_real, target_real]) == base_real
    except ValueError:
        return False


def normalize_question_type(raw_type: str, has_choices: bool = False, multi_correct: bool = False) -> str:
    t = (raw_type or "").strip().lower().replace("-", "_")
    if t in ("mcq",):
        return "select_many" if multi_correct else "select_one"
    if t == "short":
        return "short_text"
    if t == "freetext":
        return "explain"
    if t in ("select_one", "select_many", "fill_blank", "short_text", "explain", "code", "code_fix", "code_reading"):
        return t
    if has_choices:
        return "select_many" if multi_correct else "select_one"
    return "short_text"


def _normalize_quiz_question(raw_q: dict, fallback_id: str) -> dict:
    q = dict(raw_q)
    qid = str(q.get("id") or fallback_id).strip()
    choices = [str(c) for c in (q.get("choices") or q.get("options") or [])]

    raw_correct = q.get("correct_indices")
    raw_answer = q.get("answer")
    if raw_correct is None and choices:
        if isinstance(raw_answer, list):
            idxs = []
            for item in raw_answer:
                if isinstance(item, int) and 0 <= item < len(choices):
                    idxs.append(item)
                elif isinstance(item, str):
                    if item.isdigit() and 0 <= int(item) < len(choices):
                        idxs.append(int(item))
                    elif item in choices:
                        idxs.append(choices.index(item))
            raw_correct = idxs
        elif isinstance(raw_answer, int) and 0 <= raw_answer < len(choices):
            raw_correct = [raw_answer]
        elif isinstance(raw_answer, str):
            if raw_answer.isdigit() and 0 <= int(raw_answer) < len(choices):
                raw_correct = [int(raw_answer)]
            elif raw_answer in choices:
                raw_correct = [choices.index(raw_answer)]
            else:
                raw_correct = []
        else:
            raw_correct = []

    correct_indices = sorted({int(i) for i in (raw_correct or []) if isinstance(i, int) and 0 <= i < len(choices)})
    qtype = normalize_question_type(str(q.get("type") or ""), has_choices=bool(choices), multi_correct=len(correct_indices) > 1)
    tags = [local_ai_kb._normalize_tag(str(t)) for t in (q.get("tags") or []) if str(t).strip()]
    tags = [t for t in dict.fromkeys(tags) if t]

    out = {
        "id": qid,
        "type": qtype,
        "prompt": str(q.get("prompt") or "").strip(),
        "description": str(q.get("description") or "").strip(),
        "choices": choices,
        "options": choices,
        "correct_indices": correct_indices,
        "answer": raw_answer if raw_answer is not None else "",
        "rubric": str(q.get("rubric") or "").strip(),
        "reference": str(q.get("reference") or "").strip(),
        "explanation": str(q.get("explanation") or "").strip(),
        "tags": tags,
        "lang": str(q.get("lang") or "ts").strip().lower(),
        "entry": str(q.get("entry") or "").strip(),
        "starter": str(q.get("starter") or ""),
        "open_tests": str(q.get("open_tests") or ""),
        "open_tests_format": str(q.get("open_tests_format") or "bun").strip().lower(),
        "hidden_tests": str(q.get("hidden_tests") or ""),
        "hidden_tests_format": str(q.get("hidden_tests_format") or "bun").strip().lower(),
    }
    if out["type"] in ("code", "code_fix") and not out["entry"] and out["starter"]:
        out["entry"] = local_ai_kb._infer_entry_function(out["starter"])
    return out


def load_quiz_json_file(quiz_path: str) -> tuple[list[dict], float | None, list[str]]:
    errors: list[str] = []
    try:
        with open(quiz_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        return [], None, [f"Invalid JSON in {os.path.basename(quiz_path)}: {e}"]

    pass_threshold: float | None = None
    if isinstance(data, dict):
        raw_qs = data.get("questions")
        if data.get("pass_threshold") is not None:
            try:
                pass_threshold = float(data["pass_threshold"])
            except (TypeError, ValueError):
                errors.append(f"{os.path.basename(quiz_path)}: pass_threshold must be a number")
    elif isinstance(data, list):
        raw_qs = data
    else:
        return [], None, [f"{os.path.basename(quiz_path)}: root must be an object with 'questions' or a JSON array"]

    if not isinstance(raw_qs, list) or not raw_qs:
        return [], pass_threshold, [f"{os.path.basename(quiz_path)}: 'questions' must be a non-empty list"]

    questions: list[dict] = []
    seen_ids: set[str] = set()
    for idx, item in enumerate(raw_qs, start=1):
        if not isinstance(item, dict):
            errors.append(f"{os.path.basename(quiz_path)} question #{idx}: must be an object")
            continue
        raw_id = str(item.get("id") or "").strip()
        if not raw_id:
            errors.append(f"{os.path.basename(quiz_path)} question #{idx}: missing 'id'")
            raw_id = f"q{idx}"
        if raw_id in seen_ids:
            errors.append(f"{os.path.basename(quiz_path)} question '{raw_id}': duplicate question id")
        seen_ids.add(raw_id)

        raw_type = str(item.get("type") or "").strip().lower().replace("-", "_")
        if raw_type not in VALID_QUESTION_TYPES:
            errors.append(f"{os.path.basename(quiz_path)} question '{raw_id}': invalid type '{item.get('type')}'")
            continue

        norm = _normalize_quiz_question(item, fallback_id=raw_id)
        if not norm["prompt"]:
            errors.append(f"{os.path.basename(quiz_path)} question '{raw_id}': missing 'prompt'")

        qt = norm["type"]
        if qt in ("select_one", "select_many"):
            if len(norm["choices"]) < 2:
                errors.append(f"{os.path.basename(quiz_path)} question '{raw_id}': select question needs >= 2 choices")
            if not norm["correct_indices"]:
                errors.append(f"{os.path.basename(quiz_path)} question '{raw_id}': missing or out-of-range correct answer")
            if qt == "select_one" and len(norm["correct_indices"]) > 1:
                errors.append(f"{os.path.basename(quiz_path)} question '{raw_id}': select_one must have exactly 1 correct answer")
        elif qt == "fill_blank":
            ans = norm["answer"]
            valid_ans = (isinstance(ans, str) and bool(ans.strip())) or (
                isinstance(ans, list) and any(str(a).strip() for a in ans)
            )
            if not valid_ans:
                errors.append(f"{os.path.basename(quiz_path)} question '{raw_id}': fill_blank requires non-empty 'answer'")
        elif qt in ("short_text", "explain", "code_reading"):
            has_ref = bool(norm["rubric"] or norm["reference"] or (isinstance(norm["answer"], str) and norm["answer"].strip()))
            if not has_ref:
                errors.append(
                    f"{os.path.basename(quiz_path)} question '{raw_id}': {qt} requires 'answer', 'rubric', or 'reference'"
                )
        elif qt in ("code", "code_fix"):
            if not norm["open_tests"] and not norm["hidden_tests"]:
                errors.append(
                    f"{os.path.basename(quiz_path)} question '{raw_id}': {qt} requires 'open_tests' and/or 'hidden_tests'"
                )

        questions.append(norm)

    return questions, pass_threshold, errors


def _check_markdown_relative_links(md_path: str, pack_dir: str) -> list[str]:
    broken: list[str] = []
    try:
        with open(md_path, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read()
    except OSError:
        return broken

    cleaned = re.sub(r"```.*?```", "", raw, flags=re.DOTALL)
    for m in re.finditer(r"!?\[[^\]]*\]\(([^)]+)\)", cleaned):
        href = m.group(1).strip().split()[0].split("#", 1)[0].split("?", 1)[0]
        if not href or href.startswith(("http://", "https://", "mailto:", "data:")):
            continue
        target = os.path.normpath(os.path.join(os.path.dirname(md_path), href))
        if not _is_within_dir(pack_dir, target) or not os.path.exists(target):
            rel_md = os.path.relpath(md_path, pack_dir).replace("\\", "/")
            broken.append(f"{rel_md}: broken relative link '{href}'")
    return broken


def validate_pack(pack_dir: str) -> dict:
    """Validate a structured learning pack directory against the ailearn pack spec."""
    abs_pack = os.path.abspath(os.path.expanduser(pack_dir))
    errors: list[str] = []
    warnings: list[str] = []
    summary: dict = {
        "id": "",
        "title": "",
        "author": "",
        "version": "",
        "license": "",
        "level": "",
        "estimated_hours": 0,
        "prerequisites": [],
        "pass_threshold": DEFAULT_PASS_THRESHOLD,
        "lesson_count": 0,
        "quiz_count": 0,
        "question_count": 0,
        "has_project": False,
        "has_sources": False,
    }

    if not os.path.isdir(abs_pack):
        return {"valid": False, "errors": [f"Pack directory not found: {pack_dir}"], "warnings": [], "summary": summary}

    manifest_path = os.path.join(abs_pack, "manifest.json")
    if not os.path.isfile(manifest_path):
        return {
            "valid": False,
            "errors": ["Missing required manifest.json at pack root"],
            "warnings": [],
            "summary": summary,
        }

    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)
    except (OSError, ValueError) as e:
        return {"valid": False, "errors": [f"Invalid manifest.json: {e}"], "warnings": [], "summary": summary}

    if not isinstance(manifest, dict):
        return {"valid": False, "errors": ["manifest.json must be a JSON object"], "warnings": [], "summary": summary}

    for field in ("id", "title", "author", "version", "license"):
        val = str(manifest.get(field) or "").strip()
        summary[field] = val
        if not val:
            errors.append(f"manifest.json: missing required field '{field}'")

    if summary["id"] and not PACK_ID_RE.match(summary["id"]):
        errors.append(f"manifest.json: invalid id '{summary['id']}' (use lowercase a-z, 0-9, '-', '_')")

    summary["level"] = str(manifest.get("level") or "intermediate").strip().lower()
    raw_prereqs = manifest.get("prerequisites") or []
    summary["prerequisites"] = [str(p).strip() for p in raw_prereqs if str(p).strip()] if isinstance(raw_prereqs, list) else []

    raw_hours = manifest.get("estimated_hours", 0)
    try:
        hours_val = float(raw_hours)
        if hours_val < 0:
            raise ValueError
        summary["estimated_hours"] = hours_val
    except (TypeError, ValueError):
        errors.append("manifest.json: 'estimated_hours' must be a non-negative number")

    raw_thresh = manifest.get("pass_threshold", DEFAULT_PASS_THRESHOLD)
    try:
        thresh_val = float(raw_thresh)
        if not (0.0 < thresh_val <= 1.0):
            raise ValueError
        summary["pass_threshold"] = thresh_val
    except (TypeError, ValueError):
        errors.append("manifest.json: 'pass_threshold' must be between 0 and 1 (e.g. 0.8)")

    raw_lessons = manifest.get("lessons")
    if not isinstance(raw_lessons, list) or not raw_lessons:
        errors.append("manifest.json: 'lessons' must be a non-empty ordered list")
        raw_lessons = []

    seen_lesson_ids: set[str] = set()
    lesson_count = 0
    quiz_count = 0
    question_count = 0

    for idx, entry in enumerate(raw_lessons, start=1):
        if isinstance(entry, str):
            lid = entry.strip()
            l_rel = f"lessons/{lid}.md" if not lid.endswith((".md", ".pdf")) else f"lessons/{lid}"
            q_rel = f"quizzes/{os.path.splitext(lid)[0]}.json"
            explicit_quiz = False
        elif isinstance(entry, dict):
            lid = str(entry.get("id") or "").strip()
            l_rel = str(entry.get("file") or (f"lessons/{lid}.md" if lid else "")).strip()
            q_rel = str(entry.get("quiz") or (f"quizzes/{lid}.json" if lid else "")).strip()
            explicit_quiz = bool(entry.get("quiz"))
        else:
            errors.append(f"manifest.json: lesson #{idx} must be a string ID or object")
            continue

        lid_clean = os.path.splitext(os.path.basename(lid))[0]
        if not lid_clean:
            errors.append(f"manifest.json: lesson #{idx} is missing an id")
            continue
        if lid_clean in seen_lesson_ids:
            errors.append(f"manifest.json: duplicate lesson id '{lid_clean}'")
        seen_lesson_ids.add(lid_clean)

        lesson_abs = os.path.normpath(os.path.join(abs_pack, l_rel))
        if not _is_within_dir(abs_pack, lesson_abs):
            errors.append(f"Lesson '{lid_clean}': path escapes pack directory ({l_rel})")
            continue
        if not os.path.isfile(lesson_abs):
            errors.append(f"Lesson '{lid_clean}': missing file '{l_rel}'")
            continue

        lesson_count += 1
        if lesson_abs.lower().endswith(".md"):
            for broken in _check_markdown_relative_links(lesson_abs, abs_pack):
                errors.append(broken)

        quiz_abs = os.path.normpath(os.path.join(abs_pack, q_rel)) if q_rel else ""
        if quiz_abs and not _is_within_dir(abs_pack, quiz_abs):
            errors.append(f"Lesson '{lid_clean}': quiz path escapes pack directory ({q_rel})")
            continue

        if quiz_abs and os.path.isfile(quiz_abs):
            qs, _, q_errs = load_quiz_json_file(quiz_abs)
            errors.extend(q_errs)
            if qs:
                quiz_count += 1
                question_count += len(qs)
        else:
            # Check embedded ## Quiz in Markdown as fallback
            embedded_qs: list[dict] = []
            if lesson_abs.lower().endswith(".md"):
                try:
                    with open(lesson_abs, "r", encoding="utf-8", errors="replace") as f:
                        embedded_qs = local_ai_kb.parse_lesson_quiz(f.read())
                except OSError:
                    pass
            if embedded_qs:
                quiz_count += 1
                question_count += len(embedded_qs)
            elif explicit_quiz:
                errors.append(f"Lesson '{lid_clean}': specified quiz file not found '{q_rel}'")
            else:
                warnings.append(f"Lesson '{lid_clean}': no quiz file at '{q_rel}' and no embedded ## Quiz")

    summary["lesson_count"] = lesson_count
    summary["quiz_count"] = quiz_count
    summary["question_count"] = question_count
    summary["has_project"] = os.path.isfile(os.path.join(abs_pack, "project", "README.md"))
    summary["has_sources"] = os.path.isfile(os.path.join(abs_pack, "sources.md"))

    if summary["has_project"]:
        for broken in _check_markdown_relative_links(os.path.join(abs_pack, "project", "README.md"), abs_pack):
            warnings.append(broken)

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "summary": summary,
    }


# ---------------------------------------------------------------------------
# SQLite progress, attempts, spaced-repetition review, notes & provider cache
# ---------------------------------------------------------------------------


def open_ailearn_db(readonly: bool = False) -> sqlite3.Connection:
    db_path = get_ailearn_db_path()
    if readonly:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=30.0)
        conn.execute("PRAGMA busy_timeout=30000")
        return conn

    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS lesson_progress (
            vault_key TEXT NOT NULL,
            topic_id TEXT NOT NULL,
            lesson_id TEXT NOT NULL,
            status TEXT NOT NULL,
            best_score REAL NOT NULL DEFAULT 0.0,
            score_label TEXT NOT NULL DEFAULT '',
            passed_on TEXT NOT NULL DEFAULT '',
            attempts_count INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (vault_key, topic_id, lesson_id)
        );
        CREATE TABLE IF NOT EXISTS quiz_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vault_key TEXT NOT NULL,
            topic_id TEXT NOT NULL,
            lesson_id TEXT NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            pct REAL NOT NULL,
            passed INTEGER NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS question_results (
            vault_key TEXT NOT NULL,
            topic_id TEXT NOT NULL,
            lesson_id TEXT NOT NULL,
            question_id TEXT NOT NULL,
            question_prompt TEXT NOT NULL DEFAULT '',
            tags_json TEXT NOT NULL DEFAULT '[]',
            last_correct INTEGER NOT NULL DEFAULT 0,
            wrong_count INTEGER NOT NULL DEFAULT 0,
            streak INTEGER NOT NULL DEFAULT 0,
            next_due TEXT NOT NULL DEFAULT '',
            last_answer TEXT NOT NULL DEFAULT '',
            last_seen TEXT NOT NULL DEFAULT '',
            PRIMARY KEY (vault_key, topic_id, lesson_id, question_id)
        );
        CREATE TABLE IF NOT EXISTS lesson_notes (
            vault_key TEXT NOT NULL,
            topic_id TEXT NOT NULL,
            lesson_id TEXT NOT NULL,
            notes_md TEXT NOT NULL DEFAULT '',
            confusing_json TEXT NOT NULL DEFAULT '[]',
            updated_at TEXT NOT NULL,
            PRIMARY KEY (vault_key, topic_id, lesson_id)
        );
        CREATE TABLE IF NOT EXISTS provider_cache (
            cache_key TEXT PRIMARY KEY,
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            task_type TEXT NOT NULL,
            response_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reading_positions (
            vault_key TEXT NOT NULL,
            topic_id TEXT NOT NULL,
            lesson_id TEXT NOT NULL,
            first_block_idx INTEGER NOT NULL DEFAULT 0,
            last_block_idx INTEGER NOT NULL DEFAULT 0,
            first_snippet TEXT NOT NULL DEFAULT '',
            last_snippet TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL,
            PRIMARY KEY (vault_key, topic_id, lesson_id)
        );
        """
    )
    return conn


def _vault_key(learn_dir: str) -> str:
    return os.path.realpath(learn_dir)


def _migrate_legacy_json_progress(conn: sqlite3.Connection, learn_dir: str) -> None:
    """Import any completions from legacy ainote_state.json into SQLite without overwriting existing rows."""
    vkey = _vault_key(learn_dir)
    legacy = local_ai_kb.get_learn_progress(local_ai_kb.load_ainote_state(), learn_dir)
    if not legacy:
        return
    now_iso = datetime.now().isoformat(timespec="seconds")
    for rel_path, info in legacy.items():
        norm_rel = rel_path.replace("\\", "/")
        if "/" in norm_rel:
            topic_id, fname = norm_rel.split("/", 1)
        else:
            topic_id, fname = "general", norm_rel
        lesson_id = os.path.splitext(os.path.basename(fname))[0]
        pct = float(info.get("pct") or 100) / 100.0
        score_lbl = str(info.get("score") or "")
        passed_on = str(info.get("passed_on") or date.today().isoformat())
        conn.execute(
            """
            INSERT OR IGNORE INTO lesson_progress
                (vault_key, topic_id, lesson_id, status, best_score, score_label, passed_on, attempts_count, updated_at)
            VALUES (?, ?, ?, 'done', ?, ?, ?, 1, ?)
            """,
            (vkey, topic_id, lesson_id, pct, score_lbl, passed_on, now_iso),
        )
    conn.commit()


def get_sqlite_progress_map(learn_dir: str) -> dict[tuple[str, str], dict]:
    conn = open_ailearn_db(readonly=False)
    try:
        _migrate_legacy_json_progress(conn, learn_dir)
        vkey = _vault_key(learn_dir)
        rows = conn.execute(
            """
            SELECT topic_id, lesson_id, status, best_score, score_label, passed_on, attempts_count
            FROM lesson_progress
            WHERE vault_key = ?
            """,
            (vkey,),
        ).fetchall()
        out: dict[tuple[str, str], dict] = {}
        for tid, lid, status, best_score, score_label, passed_on, attempts_count in rows:
            out[(tid, lid)] = {
                "status": status,
                "best_score": float(best_score),
                "score_label": score_label,
                "passed_on": passed_on,
                "attempts_count": int(attempts_count),
            }
        return out
    finally:
        conn.close()


def record_quiz_attempt(
    learn_dir: str,
    topic_id: str,
    lesson_id: str,
    score: int,
    total: int,
    passed: bool,
    question_outcomes: list[dict],
    today: date | None = None,
) -> dict:
    """Persist quiz attempt, lesson progress unlock, and per-question 1/3/7d review schedule."""
    ref = today or date.today()
    today_str = ref.isoformat()
    now_iso = datetime.now().isoformat(timespec="seconds")
    pct = (score / total) if total > 0 else 0.0
    score_lbl = f"{score}/{total}"
    vkey = _vault_key(learn_dir)

    conn = open_ailearn_db(readonly=False)
    try:
        conn.execute(
            """
            INSERT INTO quiz_attempts (vault_key, topic_id, lesson_id, score, total, pct, passed, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (vkey, topic_id, lesson_id, score, total, round(pct, 4), 1 if passed else 0, now_iso),
        )

        prev = conn.execute(
            "SELECT status, best_score, score_label, passed_on, attempts_count FROM lesson_progress WHERE vault_key=? AND topic_id=? AND lesson_id=?",
            (vkey, topic_id, lesson_id),
        ).fetchone()
        prev_status = prev[0] if prev else "in_progress"
        prev_best = float(prev[1]) if prev else 0.0
        prev_label = prev[2] if prev else ""
        prev_passed_on = prev[3] if prev else ""
        prev_attempts = int(prev[4]) if prev else 0

        new_status = "done" if (passed or prev_status == "done") else "in_progress"
        new_best = max(prev_best, pct)
        new_label = score_lbl if pct >= prev_best else prev_label
        new_passed_on = prev_passed_on or (today_str if passed else "")

        conn.execute(
            """
            INSERT INTO lesson_progress
                (vault_key, topic_id, lesson_id, status, best_score, score_label, passed_on, attempts_count, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(vault_key, topic_id, lesson_id) DO UPDATE SET
                status=excluded.status,
                best_score=excluded.best_score,
                score_label=excluded.score_label,
                passed_on=excluded.passed_on,
                attempts_count=excluded.attempts_count,
                updated_at=excluded.updated_at
            """,
            (vkey, topic_id, lesson_id, new_status, round(new_best, 4), new_label, new_passed_on, prev_attempts + 1, now_iso),
        )

        for outcome in question_outcomes:
            _upsert_question_result(
                conn,
                vkey=vkey,
                topic_id=topic_id,
                lesson_id=lesson_id,
                question_id=str(outcome["question_id"]),
                question_prompt=str(outcome.get("prompt") or ""),
                tags=list(outcome.get("tags") or []),
                correct=bool(outcome["correct"]),
                user_answer=str(outcome.get("user_answer") or "")[:500],
                today=ref,
            )

        conn.commit()
    finally:
        conn.close()

    return {"passed": passed, "score": score, "total": total, "pct": round(pct * 100)}


def _upsert_question_result(
    conn: sqlite3.Connection,
    vkey: str,
    topic_id: str,
    lesson_id: str,
    question_id: str,
    question_prompt: str,
    tags: list[str],
    correct: bool,
    user_answer: str,
    today: date,
) -> dict:
    today_str = today.isoformat()
    row = conn.execute(
        """
        SELECT wrong_count, streak, last_correct
        FROM question_results
        WHERE vault_key=? AND topic_id=? AND lesson_id=? AND question_id=?
        """,
        (vkey, topic_id, lesson_id, question_id),
    ).fetchone()
    prev_wrong = int(row[0]) if row else 0
    prev_streak = int(row[1]) if row else 0
    prev_correct = int(row[2]) if row else 1

    if not correct:
        wrong_count = prev_wrong + 1
        streak = 0
        next_due = (today + timedelta(days=REVIEW_INTERVALS_DAYS[0])).isoformat()
        last_correct = 0
    else:
        wrong_count = prev_wrong
        last_correct = 1
        if prev_wrong > 0 or prev_correct == 0:
            streak = prev_streak + 1
            if streak < len(REVIEW_INTERVALS_DAYS):
                days_ahead = REVIEW_INTERVALS_DAYS[streak]
                next_due = (today + timedelta(days=days_ahead)).isoformat()
            else:
                next_due = ""
        else:
            streak = prev_streak + 1
            next_due = ""

    conn.execute(
        """
        INSERT INTO question_results
            (vault_key, topic_id, lesson_id, question_id, question_prompt, tags_json, last_correct, wrong_count, streak, next_due, last_answer, last_seen)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(vault_key, topic_id, lesson_id, question_id) DO UPDATE SET
            question_prompt=excluded.question_prompt,
            tags_json=excluded.tags_json,
            last_correct=excluded.last_correct,
            wrong_count=excluded.wrong_count,
            streak=excluded.streak,
            next_due=excluded.next_due,
            last_answer=excluded.last_answer,
            last_seen=excluded.last_seen
        """,
        (
            vkey,
            topic_id,
            lesson_id,
            question_id,
            question_prompt,
            json.dumps(tags),
            last_correct,
            wrong_count,
            streak,
            next_due,
            user_answer,
            today_str,
        ),
    )
    return {"correct": correct, "wrong_count": wrong_count, "streak": streak, "next_due": next_due}


def record_single_review_outcome(
    learn_dir: str,
    topic_id: str,
    lesson_id: str,
    question_id: str,
    question_prompt: str,
    tags: list[str],
    correct: bool,
    user_answer: str,
    today: date | None = None,
) -> dict:
    ref = today or date.today()
    conn = open_ailearn_db(readonly=False)
    try:
        res = _upsert_question_result(
            conn,
            vkey=_vault_key(learn_dir),
            topic_id=topic_id,
            lesson_id=lesson_id,
            question_id=question_id,
            question_prompt=question_prompt,
            tags=tags,
            correct=correct,
            user_answer=user_answer[:500],
            today=ref,
        )
        conn.commit()
        return res
    finally:
        conn.close()


def reset_sqlite_progress(learn_dir: str, topic_id: str | None = None, lesson_id: str | None = None) -> int:
    vkey = _vault_key(learn_dir)
    conn = open_ailearn_db(readonly=False)
    try:
        if topic_id and lesson_id:
            cur = conn.execute(
                "DELETE FROM lesson_progress WHERE vault_key=? AND topic_id=? AND lesson_id=?",
                (vkey, topic_id, lesson_id),
            )
            conn.execute(
                "DELETE FROM question_results WHERE vault_key=? AND topic_id=? AND lesson_id=?",
                (vkey, topic_id, lesson_id),
            )
        elif topic_id:
            cur = conn.execute(
                "DELETE FROM lesson_progress WHERE vault_key=? AND topic_id=?",
                (vkey, topic_id),
            )
            conn.execute(
                "DELETE FROM question_results WHERE vault_key=? AND topic_id=?",
                (vkey, topic_id),
            )
        else:
            cur = conn.execute("DELETE FROM lesson_progress WHERE vault_key=?", (vkey,))
            conn.execute("DELETE FROM question_results WHERE vault_key=?", (vkey,))
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def get_lesson_notes(learn_dir: str, topic_id: str, lesson_id: str, notes_file_path: str | None = None) -> dict:
    vkey = _vault_key(learn_dir)
    conn = open_ailearn_db(readonly=False)
    try:
        row = conn.execute(
            "SELECT notes_md, confusing_json, updated_at FROM lesson_notes WHERE vault_key=? AND topic_id=? AND lesson_id=?",
            (vkey, topic_id, lesson_id),
        ).fetchone()
    finally:
        conn.close()

    notes_md = row[0] if row else ""
    confusing = []
    if row and row[1]:
        try:
            parsed = json.loads(row[1])
            if isinstance(parsed, list):
                confusing = [str(x) for x in parsed if str(x).strip()]
        except ValueError:
            pass
    updated_at = row[2] if row else ""

    if not notes_md and notes_file_path and os.path.isfile(notes_file_path):
        try:
            with open(notes_file_path, "r", encoding="utf-8", errors="replace") as f:
                notes_md = f.read()
        except OSError:
            pass

    return {"notes_md": notes_md, "confusing": confusing, "updated_at": updated_at}


def save_lesson_notes(
    learn_dir: str,
    topic_id: str,
    lesson_id: str,
    notes_md: str,
    confusing: list[str],
    notes_file_path: str | None = None,
) -> dict:
    vkey = _vault_key(learn_dir)
    now_iso = datetime.now().isoformat(timespec="seconds")
    clean_confusing = [str(x).strip() for x in (confusing or []) if str(x).strip()]

    conn = open_ailearn_db(readonly=False)
    try:
        conn.execute(
            """
            INSERT INTO lesson_notes (vault_key, topic_id, lesson_id, notes_md, confusing_json, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(vault_key, topic_id, lesson_id) DO UPDATE SET
                notes_md=excluded.notes_md,
                confusing_json=excluded.confusing_json,
                updated_at=excluded.updated_at
            """,
            (vkey, topic_id, lesson_id, notes_md, json.dumps(clean_confusing), now_iso),
        )
        conn.commit()
    finally:
        conn.close()

    if notes_file_path:
        try:
            os.makedirs(os.path.dirname(notes_file_path), exist_ok=True)
            content = notes_md.rstrip()
            if clean_confusing:
                conf_block = "\n".join(f"- {c}" for c in clean_confusing)
                content = (f"{content}\n\n" if content else "") + f"## Confusing Parts\n{conf_block}"
            if content:
                with open(notes_file_path, "w", encoding="utf-8") as f:
                    f.write(content + "\n")
            elif os.path.isfile(notes_file_path):
                os.remove(notes_file_path)
        except OSError:
            pass

    return {"notes_md": notes_md, "confusing": clean_confusing, "updated_at": now_iso}


def get_reading_position(learn_dir: str, topic_id: str, lesson_id: str) -> dict | None:
    vkey = _vault_key(learn_dir)
    conn = open_ailearn_db(readonly=False)
    try:
        row = conn.execute(
            """
            SELECT first_block_idx, last_block_idx, first_snippet, last_snippet, updated_at
            FROM reading_positions
            WHERE vault_key=? AND topic_id=? AND lesson_id=?
            """,
            (vkey, topic_id, lesson_id),
        ).fetchone()
    finally:
        conn.close()
    if not row:
        return None
    return {
        "topic_id": topic_id,
        "lesson_id": lesson_id,
        "first_block_idx": int(row[0]),
        "last_block_idx": int(row[1]),
        "first_snippet": row[2] or "",
        "last_snippet": row[3] or "",
        "updated_at": row[4] or "",
    }


def get_last_reading_position(learn_dir: str) -> dict | None:
    vkey = _vault_key(learn_dir)
    conn = open_ailearn_db(readonly=False)
    try:
        row = conn.execute(
            """
            SELECT topic_id, lesson_id, first_block_idx, last_block_idx, first_snippet, last_snippet, updated_at
            FROM reading_positions
            WHERE vault_key=?
            ORDER BY updated_at DESC
            LIMIT 1
            """,
            (vkey,),
        ).fetchone()
    finally:
        conn.close()
    if not row:
        return None
    return {
        "topic_id": row[0],
        "lesson_id": row[1],
        "first_block_idx": int(row[2]),
        "last_block_idx": int(row[3]),
        "first_snippet": row[4] or "",
        "last_snippet": row[5] or "",
        "updated_at": row[6] or "",
    }


def save_reading_position(
    learn_dir: str,
    topic_id: str,
    lesson_id: str,
    first_block_idx: int,
    last_block_idx: int,
    first_snippet: str = "",
    last_snippet: str = "",
) -> dict:
    vkey = _vault_key(learn_dir)
    now_iso = datetime.now().isoformat(timespec="seconds")
    f_idx = max(0, int(first_block_idx))
    l_idx = max(f_idx, int(last_block_idx))
    f_snip = str(first_snippet or "").strip()[:160]
    l_snip = str(last_snippet or "").strip()[:160]
    conn = open_ailearn_db(readonly=False)
    try:
        conn.execute(
            """
            INSERT INTO reading_positions
                (vault_key, topic_id, lesson_id, first_block_idx, last_block_idx, first_snippet, last_snippet, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(vault_key, topic_id, lesson_id) DO UPDATE SET
                first_block_idx=excluded.first_block_idx,
                last_block_idx=excluded.last_block_idx,
                first_snippet=excluded.first_snippet,
                last_snippet=excluded.last_snippet,
                updated_at=excluded.updated_at
            """,
            (vkey, topic_id, lesson_id, f_idx, l_idx, f_snip, l_snip, now_iso),
        )
        conn.commit()
    finally:
        conn.close()
    return {
        "topic_id": topic_id,
        "lesson_id": lesson_id,
        "first_block_idx": f_idx,
        "last_block_idx": l_idx,
        "first_snippet": f_snip,
        "last_snippet": l_snip,
        "updated_at": now_iso,
    }


# ---------------------------------------------------------------------------
# Unified topic & lesson discovery (structured packs + legacy flat folders)
# ---------------------------------------------------------------------------


def _load_structured_pack(pack_dir: str, vault_dir: str) -> dict | None:
    manifest_path = os.path.join(pack_dir, "manifest.json")
    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(manifest, dict):
        return None

    pack_id = str(manifest.get("id") or os.path.basename(pack_dir)).strip()
    pass_thresh = float(manifest.get("pass_threshold") or DEFAULT_PASS_THRESHOLD)
    lessons: list[dict] = []

    for idx, entry in enumerate(manifest.get("lessons") or [], start=1):
        if isinstance(entry, str):
            lid = os.path.splitext(os.path.basename(entry.strip()))[0]
            l_rel = f"lessons/{entry.strip()}" if entry.strip().endswith((".md", ".pdf")) else f"lessons/{lid}.md"
            q_rel = f"quizzes/{lid}.json"
            explicit_title = ""
            est_mins = None
        elif isinstance(entry, dict):
            lid = os.path.splitext(os.path.basename(str(entry.get("id") or f"lesson-{idx}")))[0]
            l_rel = str(entry.get("file") or f"lessons/{lid}.md").strip()
            q_rel = str(entry.get("quiz") or f"quizzes/{lid}.json").strip()
            explicit_title = str(entry.get("title") or "").strip()
            est_mins = entry.get("estimated_minutes")
        else:
            continue

        lesson_abs = os.path.normpath(os.path.join(pack_dir, l_rel))
        if not _is_within_dir(pack_dir, lesson_abs) or not os.path.isfile(lesson_abs):
            continue

        ext = os.path.splitext(lesson_abs)[1].lower()
        raw = ""
        title = explicit_title or lid
        if ext == ".md":
            try:
                with open(lesson_abs, "r", encoding="utf-8", errors="replace") as f:
                    raw = f.read()
            except OSError:
                continue
            meta, body = local_ai_kb.parse_frontmatter(raw)
            if not explicit_title:
                if meta.get("title"):
                    title = str(meta["title"]).strip()
                else:
                    h1 = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
                    if h1:
                        title = h1.group(1).strip()

        quiz_abs = os.path.normpath(os.path.join(pack_dir, q_rel)) if q_rel else ""
        questions: list[dict] = []
        quiz_thresh = pass_thresh
        if quiz_abs and _is_within_dir(pack_dir, quiz_abs) and os.path.isfile(quiz_abs):
            qs, q_t, _ = load_quiz_json_file(quiz_abs)
            questions = qs
            if q_t is not None:
                quiz_thresh = q_t
        elif ext == ".md":
            embedded = local_ai_kb.parse_lesson_quiz(raw)
            questions = [
                _normalize_quiz_question(q, fallback_id=f"{lid}-q{qi}")
                for qi, q in enumerate(embedded, start=1)
            ]

        notes_file = os.path.join(pack_dir, "notes", f"{lid}.notes.md")
        lessons.append(
            {
                "id": 0,
                "lesson_id": lid,
                "topic_id": pack_id,
                "topic": pack_id,
                "rel_path": f"{pack_id}/{lid}{ext}",
                "vault_rel_path": os.path.relpath(lesson_abs, vault_dir).replace("\\", "/") if _is_within_dir(vault_dir, lesson_abs) else f"{pack_id}/{l_rel}",
                "abs_path": lesson_abs,
                "stem": lid,
                "ext": ext,
                "title": title,
                "estimated_minutes": est_mins,
                "pass_threshold": quiz_thresh,
                "questions": questions,
                "has_quiz": len(questions) > 0,
                "raw": raw,
                "notes_file": notes_file,
                "is_pack": True,
            }
        )

    project_md = ""
    project_readme = os.path.join(pack_dir, "project", "README.md")
    if os.path.isfile(project_readme):
        try:
            with open(project_readme, "r", encoding="utf-8", errors="replace") as f:
                project_md = f.read()
        except OSError:
            pass

    return {
        "id": pack_id,
        "title": str(manifest.get("title") or pack_id).strip(),
        "author": str(manifest.get("author") or "").strip(),
        "version": str(manifest.get("version") or "1.0.0").strip(),
        "license": str(manifest.get("license") or "").strip(),
        "level": str(manifest.get("level") or "").strip(),
        "description": str(manifest.get("description") or "").strip(),
        "estimated_hours": manifest.get("estimated_hours"),
        "prerequisites": manifest.get("prerequisites") or [],
        "pass_threshold": pass_thresh,
        "sources": manifest.get("sources") or [],
        "is_pack": True,
        "pack_dir": pack_dir,
        "has_project": bool(project_md),
        "lessons": lessons,
    }


def discover_topics_and_lessons(vault_dir: str, learn_dir_override: str | None = None) -> tuple[str, list[dict], list[dict]]:
    """Discover both structured learning packs (manifest.json) and flat lesson folders in learn/."""
    learn_dir = local_ai_kb.resolve_learn_dir(vault_dir, learn_dir_override)
    if not os.path.isdir(learn_dir):
        return learn_dir, [], []

    topics: list[dict] = []
    pack_dirs_seen: set[str] = set()

    # 1. Discover structured packs (subdirectories with manifest.json)
    for entry in sorted(os.listdir(learn_dir), key=local_ai_kb._natural_sort_key):
        if entry.startswith("."):
            continue
        sub_abs = os.path.join(learn_dir, entry)
        if os.path.isdir(sub_abs) and os.path.isfile(os.path.join(sub_abs, "manifest.json")):
            pack = _load_structured_pack(sub_abs, vault_dir)
            if pack and pack["lessons"]:
                topics.append(pack)
                pack_dirs_seen.add(os.path.realpath(sub_abs))

    # 2. Discover legacy flat topic folders & top-level files (excluding packs and notes/ dirs)
    legacy_buckets: dict[str, list[dict]] = {}
    for root, dirs, files in os.walk(learn_dir):
        if os.path.realpath(root) in pack_dirs_seen:
            dirs[:] = []
            continue
        dirs[:] = sorted(
            d
            for d in dirs
            if not d.startswith(".")
            and d != "notes"
            and os.path.realpath(os.path.join(root, d)) not in pack_dirs_seen
        )
        for fname in sorted(files):
            if fname.startswith(".") or fname.endswith(".notes.md"):
                continue
            ext = os.path.splitext(fname)[1].lower()
            if ext not in (".md", ".pdf"):
                continue
            abs_p = os.path.join(root, fname)
            rel_p = os.path.relpath(abs_p, learn_dir).replace("\\", "/")
            topic_id = rel_p.split("/", 1)[0] if "/" in rel_p else "general"
            stem = os.path.splitext(fname)[0]
            raw = ""
            title = stem
            questions: list[dict] = []
            if ext == ".md":
                try:
                    with open(abs_p, "r", encoding="utf-8", errors="replace") as f:
                        raw = f.read()
                except OSError:
                    continue
                meta, body = local_ai_kb.parse_frontmatter(raw)
                if meta.get("title"):
                    title = str(meta["title"]).strip()
                else:
                    h1 = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
                    if h1:
                        title = h1.group(1).strip()
                embedded = local_ai_kb.parse_lesson_quiz(raw)
                questions = [
                    _normalize_quiz_question(q, fallback_id=f"{stem}-q{qi}")
                    for qi, q in enumerate(embedded, start=1)
                ]

            notes_dir = os.path.join(os.path.dirname(abs_p), "notes")
            legacy_buckets.setdefault(topic_id, []).append(
                {
                    "id": 0,
                    "lesson_id": stem,
                    "topic_id": topic_id,
                    "topic": "" if topic_id == "general" else topic_id,
                    "rel_path": rel_p,
                    "vault_rel_path": os.path.relpath(abs_p, vault_dir).replace("\\", "/") if _is_within_dir(vault_dir, abs_p) else rel_p,
                    "abs_path": abs_p,
                    "stem": stem,
                    "ext": ext,
                    "title": title,
                    "estimated_minutes": None,
                    "pass_threshold": DEFAULT_PASS_THRESHOLD,
                    "questions": questions,
                    "has_quiz": len(questions) > 0,
                    "raw": raw,
                    "notes_file": os.path.join(notes_dir, f"{stem}.notes.md"),
                    "is_pack": False,
                }
            )

    for tid in sorted(legacy_buckets.keys(), key=local_ai_kb._natural_sort_key):
        t_lessons = sorted(legacy_buckets[tid], key=lambda x: local_ai_kb._natural_sort_key(x["rel_path"]))
        topics.append(
            {
                "id": tid,
                "title": tid.replace("-", " ").replace("_", " ").title(),
                "author": "",
                "version": "",
                "license": "",
                "level": "",
                "description": "",
                "estimated_hours": None,
                "prerequisites": [],
                "pass_threshold": DEFAULT_PASS_THRESHOLD,
                "sources": [],
                "is_pack": False,
                "pack_dir": os.path.join(learn_dir, tid) if tid != "general" else learn_dir,
                "has_project": False,
                "lessons": t_lessons,
            }
        )

    topics.sort(key=lambda t: local_ai_kb._natural_sort_key(t["id"]))

    # Attach SQLite progress & compute per-topic DONE / NEXT / LOCKED + global 1-based numeric IDs
    progress_map = get_sqlite_progress_map(learn_dir)
    all_lessons: list[dict] = []
    global_id = 1
    for topic in topics:
        found_next = False
        done_count = 0
        for ls in topic["lessons"]:
            ls["id"] = global_id
            global_id += 1
            pinfo = progress_map.get((topic["id"], ls["lesson_id"]))
            if pinfo and pinfo["status"] == "done":
                ls["state"] = "DONE"
                ls["score_label"] = pinfo["score_label"]
                ls["best_score"] = pinfo["best_score"]
                ls["passed_on"] = pinfo["passed_on"]
                done_count += 1
            elif not found_next:
                ls["state"] = "NEXT"
                ls["score_label"] = pinfo["score_label"] if pinfo else ""
                ls["best_score"] = pinfo["best_score"] if pinfo else 0.0
                ls["passed_on"] = ""
                found_next = True
            else:
                ls["state"] = "LOCKED"
                ls["score_label"] = ""
                ls["best_score"] = 0.0
                ls["passed_on"] = ""
            all_lessons.append(ls)
        topic["done_count"] = done_count
        topic["total_count"] = len(topic["lessons"])
        next_ls = next((x for x in topic["lessons"] if x["state"] == "NEXT"), None)
        topic["next_lesson_id"] = next_ls["lesson_id"] if next_ls else None
        topic["next_lesson_title"] = next_ls["title"] if next_ls else None

    return learn_dir, topics, all_lessons


# ---------------------------------------------------------------------------
# Provider-flexible AI adapter (privacy-first + SQLite caching)
# ---------------------------------------------------------------------------


class ProviderPrivacyError(Exception):
    """Raised when a remote provider is requested without explicit allow_remote opt-in."""


def _provider_cache_key(provider: str, model: str, task_type: str, scope_id: str, payload_text: str) -> str:
    h = hashlib.sha256(f"{provider}|{model}|{task_type}|{scope_id}|{payload_text}".encode("utf-8")).hexdigest()
    return h


def _read_provider_cache(cache_key: str) -> dict | None:
    conn = open_ailearn_db(readonly=False)
    try:
        row = conn.execute(
            "SELECT provider, model, response_json, created_at FROM provider_cache WHERE cache_key=?",
            (cache_key,),
        ).fetchone()
        if not row:
            return None
        parsed = json.loads(row[2])
        if isinstance(parsed, dict):
            parsed["_provider"] = row[0]
            parsed["_model"] = row[1]
            parsed["_cached"] = True
            parsed["_cached_at"] = row[3]
            return parsed
        return None
    except (sqlite3.Error, ValueError):
        return None
    finally:
        conn.close()


def _write_provider_cache(cache_key: str, provider: str, model: str, task_type: str, result: dict) -> None:
    conn = open_ailearn_db(readonly=False)
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO provider_cache (cache_key, provider, model, task_type, response_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (cache_key, provider, model, task_type, json.dumps(result), datetime.now().isoformat(timespec="seconds")),
        )
        conn.commit()
    except sqlite3.Error:
        pass
    finally:
        conn.close()


def is_remote_provider(cfg: dict) -> bool:
    prov = (cfg.get("provider") or "none").lower()
    if prov in REMOTE_PROVIDERS:
        return True
    if prov == "openai-compatible":
        ep = (cfg.get("endpoint") or "").strip()
        if not ep:
            return False
        parsed = urllib.parse.urlparse(ep)
        host = parsed.hostname or ""
        return not local_ai_kb.is_loopback_host(host)
    return False


def call_ai_provider(
    prompt: str,
    system_prompt: str = "",
    task_type: str = "feedback",
    scope_id: str = "",
    cfg: dict | None = None,
    confirm_remote: bool = False,
    use_cache: bool = True,
    timeout: int = 90,
) -> dict:
    """Invoke the configured AI provider with strict privacy checks and local SQLite caching."""
    conf = load_ailearn_config() if cfg is None else dict(cfg)
    prov = (conf.get("provider") or "none").strip().lower()
    model = str(conf.get("model") or "").strip()

    if prov == "none":
        return {"ok": False, "provider": "none", "model": "", "text": "", "error": "AI provider is set to 'none'."}

    if is_remote_provider(conf) and not conf.get("allow_remote") and not confirm_remote:
        raise ProviderPrivacyError(
            f"Provider '{prov}' sends lesson/answer text off-machine. "
            "Set allow_remote=true in ailearn.json or confirm per-action before sending."
        )

    ckey = _provider_cache_key(prov, model, task_type, scope_id, f"{system_prompt}\n{prompt}")
    if use_cache:
        cached = _read_provider_cache(ckey)
        if cached is not None:
            return {
                "ok": True,
                "provider": cached.get("_provider", prov),
                "model": cached.get("_model", model),
                "text": str(cached.get("text") or ""),
                "cached": True,
                "cached_at": cached.get("_cached_at", ""),
                "error": "",
            }

    full_prompt = f"{system_prompt.strip()}\n\n{prompt.strip()}".strip() if system_prompt else prompt.strip()
    out_text = ""
    used_model = model

    if prov == "local":
        try:
            base_url, models = local_ai_kb.ensure_server()
            text_model, _ = local_ai_kb.pick_best_text_model(models, model or None)
            used_model = text_model
            payload = {
                "model": text_model,
                "stream": False,
                "temperature": 0.1,
                "max_tokens": 600,
                "chat_template_kwargs": {"enable_thinking": False},
                "messages": [
                    {"role": "system", "content": system_prompt or "You are a concise, accurate tutor."},
                    {"role": "user", "content": prompt},
                ],
            }
            req = urllib.request.Request(
                f"{base_url}/v1/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with local_ai_kb.urlopen_local(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            out_text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "").strip()
        except (SystemExit, urllib.error.URLError, OSError, TimeoutError, ValueError) as e:
            return {"ok": False, "provider": prov, "model": used_model, "text": "", "cached": False, "error": str(e)}

    elif prov == "openai-compatible":
        endpoint = (conf.get("endpoint") or "").rstrip("/")
        if not endpoint:
            return {"ok": False, "provider": prov, "model": model, "text": "", "cached": False, "error": "Missing endpoint in ailearn.json"}
        url = endpoint if endpoint.endswith("/chat/completions") else f"{endpoint}/v1/chat/completions"
        headers = {"Content-Type": "application/json"}
        api_key = os.environ.get("AILEARN_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        payload = {
            "model": model or "default",
            "stream": False,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": system_prompt or "You are a concise, accurate tutor."},
                {"role": "user", "content": prompt},
            ],
        }
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        try:
            if not is_remote_provider(conf):
                with local_ai_kb.urlopen_local(req, timeout=timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            else:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            out_text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "").strip()
        except (urllib.error.URLError, OSError, TimeoutError, ValueError) as e:
            return {"ok": False, "provider": prov, "model": model, "text": "", "cached": False, "error": str(e)}

    elif prov == "command":
        tmpl = (conf.get("command") or "").strip()
        if not tmpl:
            return {"ok": False, "provider": prov, "model": model, "text": "", "cached": False, "error": "Missing 'command' in ailearn.json"}
        try:
            argv = [tok.replace("{model}", model) for tok in shlex.split(tmpl)]
            proc = subprocess.run(
                argv,
                input=full_prompt,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                errors="replace",
                timeout=timeout,
                check=False,
            )
            if proc.returncode != 0:
                err_msg = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
                return {"ok": False, "provider": prov, "model": model, "text": "", "cached": False, "error": err_msg}
            out_text = (proc.stdout or "").strip()
        except (OSError, subprocess.TimeoutExpired, ValueError) as e:
            return {"ok": False, "provider": prov, "model": model, "text": "", "cached": False, "error": str(e)}

    elif prov in REMOTE_PROVIDERS:
        bin_path = shutil.which(prov)
        if not bin_path:
            return {"ok": False, "provider": prov, "model": model, "text": "", "cached": False, "error": f"'{prov}' CLI not found on PATH"}
        if prov == "agy":
            argv = [bin_path, "-p", full_prompt]
            if model:
                argv = [bin_path, "--model", model, "-p", full_prompt]
        elif prov == "claude":
            argv = [bin_path, "-p", full_prompt]
            if model:
                argv = [bin_path, "--model", model, "-p", full_prompt]
        elif prov == "codex":
            argv = [bin_path, "exec", full_prompt]
            if model:
                argv = [bin_path, "exec", "-m", model, full_prompt]
        else:  # opencode
            argv = [bin_path, "run", full_prompt]
            if model:
                argv = [bin_path, "run", "-m", model, full_prompt]
        try:
            proc = subprocess.run(
                argv,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                errors="replace",
                timeout=timeout,
                check=False,
            )
            if proc.returncode != 0:
                err_msg = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
                return {"ok": False, "provider": prov, "model": model, "text": "", "cached": False, "error": err_msg}
            out_text = (proc.stdout or "").strip()
        except (OSError, subprocess.TimeoutExpired) as e:
            return {"ok": False, "provider": prov, "model": model, "text": "", "cached": False, "error": str(e)}

    if use_cache and out_text:
        _write_provider_cache(ckey, prov, used_model, task_type, {"text": out_text})

    return {
        "ok": bool(out_text),
        "provider": prov,
        "model": used_model,
        "text": out_text,
        "cached": False,
        "error": "" if out_text else "Provider returned empty response.",
    }


# ---------------------------------------------------------------------------
# Deterministic + provider-optional question grading
# ---------------------------------------------------------------------------


def _norm_text(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


def grade_question_deterministic(question: dict, user_answer) -> dict:
    """Grade deterministic question types without calling any AI provider."""
    qt = question.get("type") or "select_one"
    choices = question.get("choices") or question.get("options") or []
    explanation = question.get("explanation") or ""

    if qt == "select_one":
        chosen_idx = None
        if isinstance(user_answer, int):
            chosen_idx = user_answer
        elif isinstance(user_answer, str):
            s = user_answer.strip()
            if s.isdigit():
                val = int(s)
                chosen_idx = val if 0 <= val < len(choices) else None
            elif len(s) == 1 and "a" <= s.lower() <= "z":
                val = ord(s.lower()) - ord("a")
                chosen_idx = val if 0 <= val < len(choices) else None
            elif s in choices:
                chosen_idx = choices.index(s)
        expected = question.get("correct_indices") or []
        correct = chosen_idx is not None and [chosen_idx] == expected
        expected_labels = [choices[i] for i in expected if 0 <= i < len(choices)]
        return {
            "deterministic": True,
            "correct": correct,
            "expected": expected_labels[0] if expected_labels else "",
            "expected_indices": expected,
            "explanation": explanation,
            "feedback": "Correct!" if correct else f"Expected: {', '.join(expected_labels)}",
        }

    if qt == "select_many":
        chosen_set: set[int] = set()
        raw_items = user_answer if isinstance(user_answer, list) else re.split(r"[\s,;]+", str(user_answer or "").strip())
        for item in raw_items:
            if isinstance(item, int) and 0 <= item < len(choices):
                chosen_set.add(item)
            elif isinstance(item, str):
                s = item.strip().rstrip(".)")
                if not s:
                    continue
                if s.isdigit() and 0 <= int(s) < len(choices):
                    chosen_set.add(int(s))
                elif len(s) == 1 and "a" <= s.lower() <= "z":
                    idx = ord(s.lower()) - ord("a")
                    if 0 <= idx < len(choices):
                        chosen_set.add(idx)
                elif s in choices:
                    chosen_set.add(choices.index(s))
        expected = question.get("correct_indices") or []
        correct = bool(expected) and chosen_set == set(expected)
        expected_labels = [choices[i] for i in expected if 0 <= i < len(choices)]
        return {
            "deterministic": True,
            "correct": correct,
            "expected": expected_labels,
            "expected_indices": expected,
            "explanation": explanation,
            "feedback": "Correct!" if correct else f"Expected: {', '.join(expected_labels)}",
        }

    if qt == "fill_blank":
        ans_raw = question.get("answer")
        accepted = ans_raw if isinstance(ans_raw, list) else [str(ans_raw or "")]
        norm_user = _norm_text(str(user_answer or ""))
        norm_acc = [_norm_text(a) for a in accepted if str(a).strip()]
        correct = bool(norm_user) and norm_user in norm_acc
        return {
            "deterministic": True,
            "correct": correct,
            "expected": accepted[0] if accepted else "",
            "explanation": explanation,
            "feedback": "Correct!" if correct else f"Expected: {' / '.join(str(a) for a in accepted)}",
        }

    if qt == "short_text":
        ans_raw = question.get("answer") or question.get("reference") or ""
        accepted = ans_raw if isinstance(ans_raw, list) else [str(ans_raw)]
        norm_user = _norm_text(str(user_answer or ""))
        matched = False
        for acc in accepted:
            na = _norm_text(str(acc))
            if norm_user and na and (norm_user == na or (len(na) >= 4 and na in norm_user)):
                matched = True
                break
        return {
            "deterministic": matched,
            "correct": matched,
            "needs_review": not matched and bool(norm_user),
            "expected": accepted[0] if accepted else "",
            "rubric": question.get("rubric") or "",
            "explanation": explanation,
            "feedback": "Correct!" if matched else f"Reference: {accepted[0] if accepted else question.get('rubric', '')}",
        }

    if qt in ("code", "code_fix"):
        res = local_ai_kb.run_bun_code_tests(str(user_answer or ""), question)
        return {
            "deterministic": True,
            "correct": bool(res.get("passed")),
            "code_result": res,
            "explanation": explanation,
            "feedback": "All open and hidden tests passed!" if res.get("passed") else (res.get("error") or "Some tests failed."),
        }

    # explain / code_reading: deterministic rubric-keyword fallback or provider judgment
    user_str = str(user_answer or "").strip()
    ref_text = question.get("reference") or (question.get("answer") if isinstance(question.get("answer"), str) else "") or ""
    return {
        "deterministic": False,
        "correct": False,
        "needs_review": bool(user_str),
        "expected": ref_text,
        "rubric": question.get("rubric") or "",
        "explanation": explanation,
        "feedback": "Compare your response against the rubric/reference or request optional AI feedback.",
    }


def grade_text_with_provider(
    question: dict,
    user_answer: str,
    lesson_excerpt: str = "",
    cfg: dict | None = None,
    confirm_remote: bool = False,
) -> dict:
    system_prompt = (
        "You grade a learner's answer concisely against the rubric and reference.\n"
        'Return ONLY JSON: {"passed": true|false, "score": 0-100, "feedback": "<2-3 concrete sentences>"}.\n'
        "Set passed=true if score >= 70 and core rubric points are accurate."
    )
    parts = [f"Question: {question['prompt']}"]
    if question.get("rubric"):
        parts.append(f"Rubric: {question['rubric']}")
    ref = question.get("reference") or (question.get("answer") if isinstance(question.get("answer"), str) else "")
    if ref:
        parts.append(f"Reference: {ref}")
    if lesson_excerpt:
        parts.append(f"Lesson excerpt:\n{lesson_excerpt[:1500]}")
    parts.append(f"Learner answer:\n{user_answer.strip()}")

    res = call_ai_provider(
        "\n\n".join(parts),
        system_prompt=system_prompt,
        task_type="grade_text",
        scope_id=str(question.get("id") or ""),
        cfg=cfg,
        confirm_remote=confirm_remote,
    )
    if not res["ok"]:
        return {
            "ok": False,
            "provider": res["provider"],
            "model": res["model"],
            "cached": False,
            "passed": None,
            "score": None,
            "feedback": "",
            "error": res["error"],
        }
    parsed = local_ai_kb._extract_first_json_object(res["text"])
    if isinstance(parsed, dict) and "passed" in parsed:
        score = int(parsed["score"]) if isinstance(parsed.get("score"), (int, float)) else (100 if parsed["passed"] else 0)
        return {
            "ok": True,
            "provider": res["provider"],
            "model": res["model"],
            "cached": res.get("cached", False),
            "passed": bool(parsed["passed"]),
            "score": max(0, min(100, score)),
            "feedback": str(parsed.get("feedback") or "").strip(),
            "error": "",
        }
    return {
        "ok": True,
        "provider": res["provider"],
        "model": res["model"],
        "cached": res.get("cached", False),
        "passed": None,
        "score": None,
        "feedback": res["text"],
        "error": "",
    }


# ---------------------------------------------------------------------------
# Review queue & weak-spot summary (1, 3, 7 day schedule)
# ---------------------------------------------------------------------------


def get_review_summary(vault_dir: str, learn_dir_override: str | None = None, today: date | None = None) -> dict:
    ref = today or date.today()
    today_str = ref.isoformat()
    learn_dir, topics, all_lessons = discover_topics_and_lessons(vault_dir, learn_dir_override)
    lesson_lookup = {(ls["topic_id"], ls["lesson_id"]): ls for ls in all_lessons}

    conn = open_ailearn_db(readonly=False)
    try:
        rows = conn.execute(
            """
            SELECT topic_id, lesson_id, question_id, question_prompt, tags_json,
                   last_correct, wrong_count, streak, next_due, last_answer, last_seen
            FROM question_results
            WHERE vault_key = ?
            ORDER BY wrong_count DESC, next_due ASC
            """,
            (_vault_key(learn_dir),),
        ).fetchall()
    finally:
        conn.close()

    wrong_answers: list[dict] = []
    due_repetitions: list[dict] = []
    topic_weak: dict[str, dict] = {}
    tag_weak: dict[str, int] = {}

    for tid, lid, qid, prompt, tags_json, last_ok, wrong_cnt, streak, next_due, last_ans, last_seen in rows:
        try:
            tags = json.loads(tags_json) if tags_json else []
        except ValueError:
            tags = []
        ls = lesson_lookup.get((tid, lid))
        q_obj = next((q for q in (ls["questions"] if ls else []) if q["id"] == qid), None)

        entry = {
            "topic_id": tid,
            "lesson_id": lid,
            "lesson_title": ls["title"] if ls else lid,
            "question_id": qid,
            "prompt": (q_obj["prompt"] if q_obj else prompt) or qid,
            "type": q_obj["type"] if q_obj else "short_text",
            "tags": tags,
            "last_correct": bool(last_ok),
            "wrong_count": int(wrong_cnt),
            "streak": int(streak),
            "next_due": next_due or "",
            "last_answer": last_ans or "",
            "last_seen": last_seen or "",
            "question": sanitize_question_for_client(q_obj) if q_obj else None,
        }

        if not last_ok:
            wrong_answers.append(entry)

        if next_due and next_due <= today_str:
            due_repetitions.append(entry)

        if int(wrong_cnt) > 0:
            tw = topic_weak.setdefault(tid, {"topic_id": tid, "wrong_total": 0, "missed_questions": 0})
            tw["wrong_total"] += int(wrong_cnt)
            tw["missed_questions"] += 1
            for tg in tags:
                tag_weak[tg] = tag_weak.get(tg, 0) + int(wrong_cnt)

    weak_topics = sorted(topic_weak.values(), key=lambda x: x["wrong_total"], reverse=True)
    weak_tags = [
        {"tag": k, "wrong_count": v}
        for k, v in sorted(tag_weak.items(), key=lambda item: item[1], reverse=True)
    ]

    return {
        "today": today_str,
        "wrong_answers": wrong_answers,
        "due_repetitions": due_repetitions,
        "weak_topics": weak_topics,
        "weak_tags": weak_tags,
    }


def sanitize_question_for_client(q: dict) -> dict:
    """Return client-safe question dict without leaking correct answers or hidden tests."""
    return {
        "id": q["id"],
        "type": q["type"],
        "prompt": q["prompt"],
        "description": q.get("description") or "",
        "choices": q.get("choices") or [],
        "tags": q.get("tags") or [],
        "lang": q.get("lang") or "ts",
        "starter": q.get("starter") or "",
        "open_tests": q.get("open_tests") or "",
        "has_hidden_tests": bool(q.get("hidden_tests")),
    }


# ---------------------------------------------------------------------------
# Pack installer (local folder or GitHub URL, preserving existing progress)
# ---------------------------------------------------------------------------


def _parse_github_source(source: str) -> tuple[str, str, str] | None:
    """Return (clone_url, branch, subdir) if source is a safe GitHub URL or owner/repo shorthand."""
    s = source.strip()
    if SAFE_GH_SHORTHAND_RE.match(s):
        return f"https://github.com/{s}.git", "", ""
    m = re.match(
        r"^https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?(?:/tree/([^/]+)(?:/(.*))?)?/?$",
        s,
    )
    if m:
        repo = m.group(1)
        branch = (m.group(2) or "").strip()
        subdir = (m.group(3) or "").strip().strip("/")
        return f"https://github.com/{repo}.git", branch, subdir
    return None


def _materialize_pack_source(source: str) -> tuple[str, tempfile.TemporaryDirectory | None, str]:
    """Resolve local directory or shallow-clone GitHub repo. Returns (pack_dir, tmp_handle, error)."""
    expanded = os.path.expanduser(source.strip())
    if os.path.isdir(expanded):
        return os.path.abspath(expanded), None, ""

    gh = _parse_github_source(source)
    if gh is None:
        return "", None, f"Source is neither an existing directory nor a supported GitHub HTTPS URL: {source}"

    git_bin = shutil.which("git")
    if not git_bin:
        return "", None, "git is required to install packs from GitHub URLs."

    clone_url, branch, subdir = gh
    tmp = tempfile.TemporaryDirectory(prefix="ailearn_pack_")
    clone_dir = os.path.join(tmp.name, "repo")
    cmd = [git_bin, "clone", "--depth", "1"]
    if branch:
        cmd.extend(["--branch", branch])
    cmd.extend(["--", clone_url, clone_dir])
    try:
        proc = subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        tmp.cleanup()
        return "", None, f"git clone failed: {e}"

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
        tmp.cleanup()
        return "", None, f"git clone failed: {err}"

    pack_dir = os.path.normpath(os.path.join(clone_dir, subdir)) if subdir else clone_dir
    if not _is_within_dir(clone_dir, pack_dir) or not os.path.isdir(pack_dir):
        tmp.cleanup()
        return "", None, f"Subdirectory '{subdir}' not found in cloned repository."

    return pack_dir, tmp, ""


def preview_pack_source(source: str) -> dict:
    pack_dir, tmp, err = _materialize_pack_source(source)
    try:
        if err:
            return {"valid": False, "errors": [err], "warnings": [], "summary": {}}
        return validate_pack(pack_dir)
    finally:
        if tmp is not None:
            tmp.cleanup()


def install_pack(
    source: str,
    vault_dir: str,
    learn_dir_override: str | None = None,
    overwrite_files: bool = False,
) -> dict:
    """Validate and install a learning pack into <vault>/learn/<pack_id>/ without overwriting SQLite progress."""
    pack_dir, tmp, err = _materialize_pack_source(source)
    try:
        if err:
            return {"installed": False, "errors": [err], "warnings": [], "summary": {}, "dest": ""}

        validation = validate_pack(pack_dir)
        if not validation["valid"]:
            return {
                "installed": False,
                "errors": validation["errors"],
                "warnings": validation["warnings"],
                "summary": validation["summary"],
                "dest": "",
            }

        pack_id = validation["summary"]["id"]
        learn_dir = local_ai_kb.resolve_learn_dir(vault_dir, learn_dir_override)
        os.makedirs(learn_dir, exist_ok=True)
        dest_dir = os.path.join(learn_dir, pack_id)

        if not _is_within_dir(learn_dir, dest_dir):
            return {"installed": False, "errors": [f"Unsafe pack id '{pack_id}'"], "warnings": [], "summary": validation["summary"], "dest": ""}

        if os.path.exists(dest_dir) and not overwrite_files:
            return {
                "installed": False,
                "errors": [f"Pack '{pack_id}' is already installed at {dest_dir} (pass --force / overwrite to update files; progress is preserved)."],
                "warnings": validation["warnings"],
                "summary": validation["summary"],
                "dest": dest_dir,
            }

        if os.path.realpath(pack_dir) == os.path.realpath(dest_dir):
            return {
                "installed": True,
                "errors": [],
                "warnings": validation["warnings"],
                "summary": validation["summary"],
                "dest": dest_dir,
            }

        # Preserve any existing user notes/ folder inside dest_dir when updating!
        os.makedirs(dest_dir, exist_ok=True)
        for item in os.listdir(pack_dir):
            if item in (".git", ".github", "notes", "__pycache__"):
                continue
            src_item = os.path.join(pack_dir, item)
            dst_item = os.path.join(dest_dir, item)
            if os.path.isdir(src_item):
                if os.path.exists(dst_item):
                    shutil.rmtree(dst_item)
                shutil.copytree(src_item, dst_item, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
            else:
                shutil.copy2(src_item, dst_item)

        return {
            "installed": True,
            "errors": [],
            "warnings": validation["warnings"],
            "summary": validation["summary"],
            "dest": dest_dir,
        }
    finally:
        if tmp is not None:
            tmp.cleanup()


def find_bundled_starter_pack() -> str | None:
    """Locate the bundled starter learning pack (repo templates/ or ~/.local/share/local-ai-toolkit/)."""
    if os.environ.get("AILEARN_NO_STARTER", "").strip().lower() in ("1", "true", "yes"):
        return None
    env_override = os.environ.get("AILEARN_STARTER_PACK", "").strip()
    if env_override:
        cand = os.path.expanduser(env_override)
        return cand if os.path.isfile(os.path.join(cand, "manifest.json")) else None

    lib_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(os.path.dirname(lib_dir), "templates", "starter-pack-coding-agents"),
        os.path.expanduser("~/.local/share/local-ai-toolkit/starter-pack-coding-agents"),
    ]
    for cand in candidates:
        if os.path.isfile(os.path.join(cand, "manifest.json")):
            return cand
    return None


def ensure_starter_pack_if_empty(
    vault_dir: str,
    learn_dir_override: str | None = None,
) -> dict | None:
    """Seed the bundled starter pack into an empty learn/ folder so first-time users can study immediately."""
    _, topics, _ = discover_topics_and_lessons(vault_dir, learn_dir_override)
    if topics:
        return None
    starter = find_bundled_starter_pack()
    if not starter:
        return None
    res = install_pack(starter, vault_dir, learn_dir_override=learn_dir_override, overwrite_files=False)
    return res if res.get("installed") else None
