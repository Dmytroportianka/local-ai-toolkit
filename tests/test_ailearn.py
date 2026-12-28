import importlib.machinery
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import date, timedelta
from unittest import mock

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB_DIR = os.path.join(REPO_ROOT, "lib")
BIN_DIR = os.path.join(REPO_ROOT, "bin")
EXAMPLE_PACK_DIR = os.path.join(REPO_ROOT, "templates", "learn-pack-example")
STARTER_PACK_DIR = os.path.join(REPO_ROOT, "templates", "starter-pack-coding-agents")
sys.path.insert(0, LIB_DIR)

import ailearn_core  # noqa: E402
import ailearn_web  # noqa: E402
import local_ai_kb  # noqa: E402


def _load_cli_module(name: str):
    path = os.path.join(BIN_DIR, name)
    loader = importlib.machinery.SourceFileLoader(f"{name}_ailearn_test", path)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


ailearn_cli = _load_cli_module("ailearn")


class TestAilearnPackValidation(unittest.TestCase):
    def test_example_pack_is_valid(self) -> None:
        res = ailearn_core.validate_pack(EXAMPLE_PACK_DIR)
        self.assertTrue(res["valid"], res["errors"])
        self.assertEqual(res["errors"], [])
        self.assertEqual(res["warnings"], [])
        s = res["summary"]
        self.assertEqual(s["id"], "local-ai-basics")
        self.assertEqual(s["lesson_count"], 2)
        self.assertEqual(s["quiz_count"], 2)
        self.assertEqual(s["question_count"], 6)
        self.assertTrue(s["has_project"])
        self.assertTrue(s["has_sources"])

    def test_starter_coding_agents_pack_is_valid_and_auto_seeds_empty_vault(self) -> None:
        res = ailearn_core.validate_pack(STARTER_PACK_DIR)
        self.assertTrue(res["valid"], res["errors"])
        self.assertEqual(res["errors"], [])
        self.assertEqual(res["warnings"], [])
        s = res["summary"]
        self.assertEqual(s["id"], "00-working-with-coding-agents")
        self.assertEqual(s["lesson_count"], 4)
        self.assertEqual(s["quiz_count"], 4)
        self.assertEqual(s["question_count"], 15)
        self.assertTrue(s["has_project"])
        self.assertTrue(s["has_sources"])

        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            db_path = os.path.join(tmp, "progress.sqlite")
            state_path = os.path.join(tmp, "state.json")
            with mock.patch.dict(os.environ, {"AILEARN_DB": db_path, "AINOTE_STATE_FILE": state_path}, clear=False):
                os.environ.pop("AILEARN_NO_STARTER", None)
                # Empty vault gets seeded automatically
                seeded = ailearn_core.ensure_starter_pack_if_empty(vault)
                self.assertIsNotNone(seeded)
                assert seeded is not None
                self.assertTrue(seeded["installed"])
                _, topics, _ = ailearn_core.discover_topics_and_lessons(vault)
                self.assertEqual(len(topics), 1)
                self.assertEqual(topics[0]["id"], "00-working-with-coding-agents")
                self.assertEqual([ls["state"] for ls in topics[0]["lessons"]], ["NEXT", "LOCKED", "LOCKED", "LOCKED"])

                # Non-empty vault is never re-seeded
                self.assertIsNone(ailearn_core.ensure_starter_pack_if_empty(vault))

                # Opt-out flag prevents seeding
                vault2 = os.path.join(tmp, "vault2")
                with mock.patch.dict(os.environ, {"AILEARN_NO_STARTER": "1"}):
                    self.assertIsNone(ailearn_core.ensure_starter_pack_if_empty(vault2))

        # Verify the embedded Bun coding task passes with a real solution and fails with the starter stub
        if shutil.which("bun"):
            qs, _, q_errs = ailearn_core.load_quiz_json_file(
                os.path.join(STARTER_PACK_DIR, "quizzes", "02-verification-and-hardening.json")
            )
            self.assertEqual(q_errs, [])
            code_q = next(q for q in qs if q["type"] == "code")
            bad_run = local_ai_kb.run_bun_code_tests(code_q["starter"], code_q)
            self.assertFalse(bad_run["passed"])
            good_solution = (
                "export function isSafeLoopbackHost(host) {\n"
                "  if (typeof host !== 'string' || !host || host.trim() !== host) return false;\n"
                "  const h = host.toLowerCase();\n"
                "  if (h === 'localhost' || h === 'localhost.' || h === '::1' || h === '[::1]') return true;\n"
                "  const m = /^127\\.(\\d{1,3})\\.(\\d{1,3})\\.(\\d{1,3})$/.exec(h);\n"
                "  if (!m) return false;\n"
                "  return m.slice(1).every((n) => Number(n) >= 0 && Number(n) <= 255);\n"
                "}\n"
            )
            good_run = local_ai_kb.run_bun_code_tests(good_solution, code_q)
            self.assertTrue(good_run["passed"], good_run)

    def test_invalid_packs_report_clear_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Missing manifest
            empty_pack = os.path.join(tmp, "empty")
            os.makedirs(empty_pack)
            r0 = ailearn_core.validate_pack(empty_pack)
            self.assertFalse(r0["valid"])
            self.assertTrue(any("manifest.json" in e for e in r0["errors"]))

            # Bad ID, path traversal, broken link, duplicate question ID, out-of-range answer
            bad_pack = os.path.join(tmp, "bad")
            os.makedirs(os.path.join(bad_pack, "lessons"))
            os.makedirs(os.path.join(bad_pack, "quizzes"))
            with open(os.path.join(bad_pack, "lessons", "01.md"), "w", encoding="utf-8") as f:
                f.write("# Lesson 1\n\nSee [broken](../missing-doc.md) for details.\n")
            with open(os.path.join(bad_pack, "quizzes", "01.json"), "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "questions": [
                            {
                                "id": "dup",
                                "type": "select_one",
                                "prompt": "Pick one",
                                "choices": ["A", "B"],
                                "answer": 9,
                            },
                            {
                                "id": "dup",
                                "type": "fill_blank",
                                "prompt": "Fill",
                                "answer": "",
                            },
                        ]
                    },
                    f,
                )
            with open(os.path.join(bad_pack, "manifest.json"), "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "id": "Invalid Pack!",
                        "title": "Bad",
                        "author": "Test",
                        "version": "1.0",
                        "license": "MIT",
                        "lessons": [
                            {"id": "01", "file": "lessons/01.md", "quiz": "quizzes/01.json"},
                            {"id": "02", "file": "../escape.md"},
                            {"id": "03", "file": "lessons/missing.md"},
                        ],
                    },
                    f,
                )

            r1 = ailearn_core.validate_pack(bad_pack)
            self.assertFalse(r1["valid"])
            joined = "\n".join(r1["errors"])
            self.assertIn("invalid id", joined)
            self.assertIn("broken relative link", joined)
            self.assertIn("duplicate question id", joined)
            self.assertIn("out-of-range", joined)
            self.assertIn("fill_blank requires non-empty 'answer'", joined)
            self.assertIn("escapes pack directory", joined)
            self.assertIn("missing file", joined)


class TestAilearnProgressGradingAndReview(unittest.TestCase):
    def test_progress_unlock_persists_across_restarts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            db_path = os.path.join(tmp, "progress.sqlite")
            state_path = os.path.join(tmp, "state.json")
            with mock.patch.dict(os.environ, {"AILEARN_DB": db_path, "AINOTE_STATE_FILE": state_path}):
                inst = ailearn_core.install_pack(EXAMPLE_PACK_DIR, vault)
                self.assertTrue(inst["installed"], inst["errors"])

                learn_dir, topics, _ = ailearn_core.discover_topics_and_lessons(vault)
                self.assertEqual(len(topics), 1)
                self.assertEqual([ls["state"] for ls in topics[0]["lessons"]], ["NEXT", "LOCKED"])

                # Failing lesson 1 keeps lesson 2 LOCKED
                ailearn_core.record_quiz_attempt(
                    learn_dir,
                    "local-ai-basics",
                    "01-loopback-and-models",
                    score=1,
                    total=3,
                    passed=False,
                    question_outcomes=[
                        {"question_id": "q1-loopback-host", "prompt": "P1", "tags": ["networking"], "correct": False, "user_answer": "0"},
                    ],
                    today=date(2026, 12, 26),
                )
                _, topics2, _ = ailearn_core.discover_topics_and_lessons(vault)
                self.assertEqual([ls["state"] for ls in topics2[0]["lessons"]], ["NEXT", "LOCKED"])

                # Passing lesson 1 unlocks lesson 2 and survives fresh SQLite read
                ailearn_core.record_quiz_attempt(
                    learn_dir,
                    "local-ai-basics",
                    "01-loopback-and-models",
                    score=3,
                    total=3,
                    passed=True,
                    question_outcomes=[
                        {"question_id": "q1-loopback-host", "prompt": "P1", "tags": ["networking"], "correct": True, "user_answer": "1"},
                    ],
                    today=date(2026, 12, 26),
                )
                _, topics3, _ = ailearn_core.discover_topics_and_lessons(vault)
                self.assertEqual([ls["state"] for ls in topics3[0]["lessons"]], ["DONE", "NEXT"])
                self.assertEqual(topics3[0]["done_count"], 1)
                self.assertEqual(topics3[0]["lessons"][0]["score_label"], "3/3")

    def test_deterministic_grading_all_question_types(self) -> None:
        q_one = {"type": "select_one", "choices": ["A", "B", "C"], "correct_indices": [1], "explanation": "B is right"}
        self.assertTrue(ailearn_core.grade_question_deterministic(q_one, 1)["correct"])
        self.assertTrue(ailearn_core.grade_question_deterministic(q_one, "b")["correct"])
        self.assertFalse(ailearn_core.grade_question_deterministic(q_one, "a")["correct"])

        q_many = {"type": "select_many", "choices": ["A", "B", "C"], "correct_indices": [0, 2]}
        self.assertTrue(ailearn_core.grade_question_deterministic(q_many, [0, 2])["correct"])
        self.assertTrue(ailearn_core.grade_question_deterministic(q_many, "a, c")["correct"])
        self.assertFalse(ailearn_core.grade_question_deterministic(q_many, [0])["correct"])

        q_blank = {"type": "fill_blank", "answer": ["q8_0", "Q8_0"]}
        self.assertTrue(ailearn_core.grade_question_deterministic(q_blank, "Q8_0")["correct"])
        self.assertFalse(ailearn_core.grade_question_deterministic(q_blank, "fp16")["correct"])

        q_short = {"type": "short_text", "answer": ["1, 3, 7"], "rubric": "1, 3, 7 days"}
        self.assertTrue(ailearn_core.grade_question_deterministic(q_short, "Intervals are 1, 3, 7 days")["correct"])
        r_short_miss = ailearn_core.grade_question_deterministic(q_short, "some other phrasing")
        self.assertFalse(r_short_miss["correct"])
        self.assertTrue(r_short_miss["needs_review"])

        q_exp = {"type": "explain", "rubric": "Explain baseline", "reference": "Fixed dataset"}
        r_exp = ailearn_core.grade_question_deterministic(q_exp, "Keep a fixed set")
        self.assertFalse(r_exp["deterministic"])
        self.assertTrue(r_exp["needs_review"])

    def test_review_wrong_answers_and_1_3_7_day_schedule(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            db_path = os.path.join(tmp, "progress.sqlite")
            state_path = os.path.join(tmp, "state.json")
            day0 = date(2026, 12, 26)
            with mock.patch.dict(os.environ, {"AILEARN_DB": db_path, "AINOTE_STATE_FILE": state_path}):
                ailearn_core.install_pack(EXAMPLE_PACK_DIR, vault)
                learn_dir = local_ai_kb.resolve_learn_dir(vault)

                # Day 0: miss q1 -> scheduled for +1 day (2026-12-27)
                ailearn_core.record_quiz_attempt(
                    learn_dir,
                    "local-ai-basics",
                    "01-loopback-and-models",
                    score=2,
                    total=3,
                    passed=False,
                    question_outcomes=[
                        {
                            "question_id": "q1-loopback-host",
                            "prompt": "Loopback host?",
                            "tags": ["networking", "privacy"],
                            "correct": False,
                            "user_answer": "0.0.0.0",
                        },
                    ],
                    today=day0,
                )

                rev_d0 = ailearn_core.get_review_summary(vault, today=day0)
                self.assertEqual(len(rev_d0["wrong_answers"]), 1)
                self.assertEqual(len(rev_d0["due_repetitions"]), 0)
                self.assertEqual(rev_d0["wrong_answers"][0]["next_due"], (day0 + timedelta(days=1)).isoformat())
                self.assertEqual(rev_d0["weak_topics"][0]["topic_id"], "local-ai-basics")
                self.assertEqual({t["tag"] for t in rev_d0["weak_tags"]}, {"networking", "privacy"})

                # Day +1: question is due! Answering correctly advances to +3 days
                day1 = day0 + timedelta(days=1)
                rev_d1 = ailearn_core.get_review_summary(vault, today=day1)
                self.assertEqual(len(rev_d1["due_repetitions"]), 1)

                s1 = ailearn_core.record_single_review_outcome(
                    learn_dir, "local-ai-basics", "01-loopback-and-models",
                    "q1-loopback-host", "Loopback host?", ["networking", "privacy"],
                    correct=True, user_answer="127.0.0.1", today=day1,
                )
                self.assertEqual(s1["next_due"], (day1 + timedelta(days=3)).isoformat())
                self.assertEqual(s1["streak"], 1)

                # Day +4 (3 days later): answering correctly advances to +7 days
                day4 = day1 + timedelta(days=3)
                self.assertEqual(len(ailearn_core.get_review_summary(vault, today=day4)["due_repetitions"]), 1)
                s2 = ailearn_core.record_single_review_outcome(
                    learn_dir, "local-ai-basics", "01-loopback-and-models",
                    "q1-loopback-host", "Loopback host?", ["networking", "privacy"],
                    correct=True, user_answer="127.0.0.1", today=day4,
                )
                self.assertEqual(s2["next_due"], (day4 + timedelta(days=7)).isoformat())
                self.assertEqual(s2["streak"], 2)

                # Day +11 (7 days later): answering correctly marks mastered (next_due == "")
                day11 = day4 + timedelta(days=7)
                s3 = ailearn_core.record_single_review_outcome(
                    learn_dir, "local-ai-basics", "01-loopback-and-models",
                    "q1-loopback-host", "Loopback host?", ["networking", "privacy"],
                    correct=True, user_answer="127.0.0.1", today=day11,
                )
                self.assertEqual(s3["next_due"], "")
                self.assertEqual(len(ailearn_core.get_review_summary(vault, today=day11 + timedelta(days=30))["due_repetitions"]), 0)


class TestAilearnProviderAdapter(unittest.TestCase):
    def test_mock_command_provider_executes_and_caches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "progress.sqlite")
            cfg_path = os.path.join(tmp, "ailearn.json")
            counter_file = os.path.join(tmp, "calls.txt")
            mock_script = os.path.join(tmp, "mock_provider.py")
            with open(mock_script, "w", encoding="utf-8") as f:
                f.write(
                    "import json, sys\n"
                    f"with open({counter_file!r}, 'a') as cf: cf.write('1\\n')\n"
                    "prompt = sys.stdin.read()\n"
                    'print(json.dumps({"passed": True, "score": 88, "feedback": "Good explanation."}))\n'
                )

            with mock.patch.dict(os.environ, {"AILEARN_DB": db_path, "AILEARN_CONFIG": cfg_path}):
                ailearn_core.save_ailearn_config(
                    {
                        "provider": "command",
                        "model": "mock-v1",
                        "command": f"{sys.executable} {mock_script}",
                        "endpoint": "",
                        "allow_remote": False,
                    }
                )
                q = {"id": "q-exp", "prompt": "Explain evals", "rubric": "Fixed set", "reference": "Baseline"}
                r1 = ailearn_core.grade_text_with_provider(q, "We use a fixed set for baseline.")
                self.assertTrue(r1["ok"])
                self.assertTrue(r1["passed"])
                self.assertEqual(r1["score"], 88)
                self.assertFalse(r1["cached"])

                # Second identical call hits SQLite cache without invoking mock_provider.py again
                r2 = ailearn_core.grade_text_with_provider(q, "We use a fixed set for baseline.")
                self.assertTrue(r2["ok"])
                self.assertTrue(r2["cached"])
                with open(counter_file, "r", encoding="utf-8") as cf:
                    self.assertEqual(len(cf.readlines()), 1)

    def test_remote_provider_requires_explicit_opt_in(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "progress.sqlite")
            cfg_path = os.path.join(tmp, "ailearn.json")
            with mock.patch.dict(os.environ, {"AILEARN_DB": db_path, "AILEARN_CONFIG": cfg_path}):
                remote_cfg = {"provider": "claude", "model": "", "command": "", "endpoint": "", "allow_remote": False}
                with self.assertRaises(ailearn_core.ProviderPrivacyError):
                    ailearn_core.call_ai_provider("hello", cfg=remote_cfg, confirm_remote=False)

                remote_ep_cfg = {
                    "provider": "openai-compatible",
                    "model": "gpt-test",
                    "command": "",
                    "endpoint": "https://api.example.com",
                    "allow_remote": False,
                }
                self.assertTrue(ailearn_core.is_remote_provider(remote_ep_cfg))
                with self.assertRaises(ailearn_core.ProviderPrivacyError):
                    ailearn_core.call_ai_provider("hello", cfg=remote_ep_cfg, confirm_remote=False)

                loopback_ep_cfg = dict(remote_ep_cfg, endpoint="http://127.0.0.1:9931")
                self.assertFalse(ailearn_core.is_remote_provider(loopback_ep_cfg))


class TestAilearnPackInstallAndWebapp(unittest.TestCase):
    def test_install_preserves_progress_and_user_notes_on_reinstall(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            db_path = os.path.join(tmp, "progress.sqlite")
            state_path = os.path.join(tmp, "state.json")
            with mock.patch.dict(os.environ, {"AILEARN_DB": db_path, "AINOTE_STATE_FILE": state_path}):
                r1 = ailearn_core.install_pack(EXAMPLE_PACK_DIR, vault)
                self.assertTrue(r1["installed"])

                # Duplicate install without overwrite is rejected
                r_dup = ailearn_core.install_pack(EXAMPLE_PACK_DIR, vault, overwrite_files=False)
                self.assertFalse(r_dup["installed"])
                self.assertTrue(any("already installed" in e for e in r_dup["errors"]))

                # Save progress and user note
                learn_dir, topics, _ = ailearn_core.discover_topics_and_lessons(vault)
                ls0 = topics[0]["lessons"][0]
                ailearn_core.record_quiz_attempt(
                    learn_dir, "local-ai-basics", ls0["lesson_id"], 3, 3, True, [], today=date(2026, 12, 26)
                )
                ailearn_core.save_lesson_notes(
                    learn_dir, "local-ai-basics", ls0["lesson_id"], "My personal study note", ["KV cache"], notes_file_path=ls0["notes_file"]
                )

                # Reinstall with overwrite_files=True preserves both SQLite progress and notes/
                r2 = ailearn_core.install_pack(EXAMPLE_PACK_DIR, vault, overwrite_files=True)
                self.assertTrue(r2["installed"])
                _, topics_after, _ = ailearn_core.discover_topics_and_lessons(vault)
                self.assertEqual(topics_after[0]["lessons"][0]["state"], "DONE")
                self.assertTrue(os.path.isfile(ls0["notes_file"]))
                with open(ls0["notes_file"], "r", encoding="utf-8") as f:
                    self.assertIn("My personal study note", f.read())

    def test_cli_validate_install_and_review_subcommands(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            db_path = os.path.join(tmp, "progress.sqlite")
            state_path = os.path.join(tmp, "state.json")
            with mock.patch.dict(os.environ, {"AILEARN_DB": db_path, "AINOTE_STATE_FILE": state_path}):
                out_val = io.StringIO()
                with mock.patch("sys.argv", ["ailearn", "validate", EXAMPLE_PACK_DIR]), mock.patch("sys.stdout", out_val):
                    ailearn_cli.main()
                self.assertIn("Status:    VALID", out_val.getvalue())

                out_inst = io.StringIO()
                with mock.patch("sys.argv", ["ailearn", "install", EXAMPLE_PACK_DIR, "-d", vault]), mock.patch("sys.stdout", out_inst):
                    ailearn_cli.main()
                self.assertIn("Installed:", out_inst.getvalue())

                out_rev = io.StringIO()
                with mock.patch("sys.argv", ["ailearn", "review", "--dry-run", "-d", vault]), mock.patch("sys.stdout", out_rev):
                    ailearn_cli.main()
                self.assertIn("No wrong answers or due repetitions right now", out_rev.getvalue())

    def test_webapp_loopback_guard_and_end_to_end_study_api(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            db_path = os.path.join(tmp, "progress.sqlite")
            cfg_path = os.path.join(tmp, "ailearn.json")
            state_path = os.path.join(tmp, "state.json")

            # Non-loopback host MUST be rejected
            with self.assertRaises(ValueError):
                ailearn_web.create_server(vault, host="0.0.0.0", port=0)

            with mock.patch.dict(
                os.environ,
                {"AILEARN_DB": db_path, "AILEARN_CONFIG": cfg_path, "AINOTE_STATE_FILE": state_path},
            ):
                server = ailearn_web.create_server(vault, host="127.0.0.1", port=0)
                port = server.server_address[1]
                base = f"http://127.0.0.1:{port}"
                th = threading.Thread(target=server.serve_forever, daemon=True)
                th.start()
                try:
                    def req_json(method: str, path: str, body: dict | None = None):
                        data = json.dumps(body).encode("utf-8") if body is not None else None
                        headers = {"Content-Type": "application/json"} if data is not None else {}
                        r = urllib.request.Request(base + path, data=data, headers=headers, method=method)
                        try:
                            with urllib.request.urlopen(r, timeout=10) as resp:
                                return resp.status, json.loads(resp.read().decode("utf-8"))
                        except urllib.error.HTTPError as e:
                            try:
                                return e.code, json.loads(e.read().decode("utf-8"))
                            finally:
                                e.close()

                    # 1. Index HTML loads
                    with urllib.request.urlopen(base + "/", timeout=10) as resp:
                        html = resp.read().decode("utf-8")
                    self.assertIn("ailearn", html)
                    self.assertIn("127.0.0.1", html)

                    # 2. Preview & install example pack via API
                    st, prev = req_json("POST", "/api/pack/preview", {"source": EXAMPLE_PACK_DIR})
                    self.assertEqual(st, 200)
                    self.assertTrue(prev["valid"])

                    st, inst = req_json("POST", "/api/pack/install", {"source": EXAMPLE_PACK_DIR})
                    self.assertEqual(st, 200)
                    self.assertTrue(inst["installed"])

                    # 3. Topics endpoint lists installed pack with lesson 1 NEXT and lesson 2 LOCKED
                    st, top = req_json("GET", "/api/topics")
                    self.assertEqual(st, 200)
                    self.assertEqual(len(top["topics"]), 1)
                    self.assertEqual(top["topics"][0]["id"], "local-ai-basics")
                    self.assertEqual([x["state"] for x in top["topics"][0]["lessons"]], ["NEXT", "LOCKED"])

                    # 4. Reading locked lesson 2 returns 403; reading lesson 1 returns 200
                    st, _ = req_json("GET", "/api/lesson?topic=local-ai-basics&lesson=02-evals-and-review")
                    self.assertEqual(st, 403)
                    st, l1 = req_json("GET", "/api/lesson?topic=local-ai-basics&lesson=01-loopback-and-models")
                    self.assertEqual(st, 200)
                    self.assertIn("Loopback-Only Networking", l1["study_md"])

                    # 5. Save notes + confusing parts and verify persisted to vault file
                    st, saved_notes = req_json(
                        "POST",
                        "/api/notes",
                        {
                            "topic_id": "local-ai-basics",
                            "lesson_id": "01-loopback-and-models",
                            "notes_md": "Remember 127.0.0.1 vs 0.0.0.0",
                            "confusing": ["q8_0 KV cache sizing"],
                        },
                    )
                    self.assertEqual(st, 200)
                    self.assertEqual(saved_notes["confusing"], ["q8_0 KV cache sizing"])

                    # 5b. Save & restore viewport-independent reading position (first & last visible block + snippets)
                    st, saved_pos = req_json(
                        "POST",
                        "/api/reading-position",
                        {
                            "topic_id": "local-ai-basics",
                            "lesson_id": "01-loopback-and-models",
                            "first_block_idx": 3,
                            "last_block_idx": 7,
                            "first_snippet": "Matching Model Size to Hardware",
                            "last_snippet": "KV cache quantization",
                        },
                    )
                    self.assertEqual(st, 200)
                    self.assertEqual(saved_pos["first_block_idx"], 3)
                    self.assertEqual(saved_pos["last_block_idx"], 7)

                    st, l1_again = req_json("GET", "/api/lesson?topic=local-ai-basics&lesson=01-loopback-and-models")
                    self.assertEqual(st, 200)
                    self.assertEqual(l1_again["reading_position"]["first_block_idx"], 3)
                    self.assertEqual(l1_again["reading_position"]["first_snippet"], "Matching Model Size to Hardware")

                    st, top_resume = req_json("GET", "/api/topics")
                    self.assertEqual(st, 200)
                    self.assertEqual(top_resume["last_reading"]["lesson_id"], "01-loopback-and-models")
                    self.assertEqual(top_resume["last_reading"]["first_block_idx"], 3)

                    # 6. GET /api/quiz must NOT leak correct answers
                    st, qz = req_json("GET", "/api/quiz?topic=local-ai-basics&lesson=01-loopback-and-models")
                    self.assertEqual(st, 200)
                    self.assertEqual(len(qz["questions"]), 3)
                    for q_client in qz["questions"]:
                        self.assertNotIn("correct_indices", q_client)
                        self.assertNotIn("answer", q_client)
                        self.assertNotIn("hidden_tests", q_client)

                    # 6b. POST /api/quiz/reveal returns self-study answer & explanation on demand
                    st, rev_help = req_json(
                        "POST",
                        "/api/quiz/reveal",
                        {
                            "topic_id": "local-ai-basics",
                            "lesson_id": "01-loopback-and-models",
                            "question_id": "q1-loopback-host",
                        },
                    )
                    self.assertEqual(st, 200)
                    self.assertEqual(rev_help["correct_indices"], [1])
                    self.assertTrue(any("127.0.0.1" in line for line in rev_help["answer_lines"]))
                    self.assertIn("loopback", rev_help["explanation"].lower())

                    # 7. Submit wrong answers -> fails, adds to Review, keeps lesson 2 locked
                    st, bad_sub = req_json(
                        "POST",
                        "/api/quiz/check",
                        {
                            "topic_id": "local-ai-basics",
                            "lesson_id": "01-loopback-and-models",
                            "answers": {
                                "q1-loopback-host": 0,
                                "q2-privacy-rules": [1],
                                "q3-kv-cache-quant": "wrong",
                            },
                        },
                    )
                    self.assertEqual(st, 200)
                    self.assertFalse(bad_sub["passed"])
                    st, rev = req_json("GET", "/api/review")
                    self.assertEqual(len(rev["wrong_answers"]), 3)

                    # 8. Submit passing answers -> unlocks lesson 2!
                    st, ok_sub = req_json(
                        "POST",
                        "/api/quiz/check",
                        {
                            "topic_id": "local-ai-basics",
                            "lesson_id": "01-loopback-and-models",
                            "answers": {
                                "q1-loopback-host": 1,
                                "q2-privacy-rules": [0, 2, 3],
                                "q3-kv-cache-quant": "q8_0",
                            },
                        },
                    )
                    self.assertEqual(st, 200)
                    self.assertTrue(ok_sub["passed"])
                    self.assertEqual(ok_sub["unlocked_lesson"]["lesson_id"], "02-evals-and-review")

                    # Lesson 2 is now unlocked!
                    st, l2 = req_json("GET", "/api/lesson?topic=local-ai-basics&lesson=02-evals-and-review")
                    self.assertEqual(st, 200)
                    self.assertIn("Spaced Repetition", l2["study_md"])

                    # 9. Config GET/POST works and defaults to 'none'
                    st, cfg0 = req_json("GET", "/api/config")
                    self.assertEqual(cfg0["provider"], "none")
                    st, cfg1 = req_json("POST", "/api/config", {"provider": "local", "allow_remote": False})
                    self.assertEqual(st, 200)
                    self.assertEqual(cfg1["provider"], "local")

                    # 10. Hover Ask-AI (/api/ai/assist explain_excerpt) respects mock command provider & remote privacy guard
                    mock_script = os.path.join(tmp, "mock_explain.py")
                    with open(mock_script, "w", encoding="utf-8") as mf:
                        mf.write("import sys; _ = sys.stdin.read(); print('Loopback keeps traffic on your own machine.')\n")
                    st, _ = req_json(
                        "POST",
                        "/api/config",
                        {"provider": "command", "model": "mock", "command": f"{sys.executable} {mock_script}", "allow_remote": False},
                    )
                    self.assertEqual(st, 200)
                    st, exp_res = req_json(
                        "POST",
                        "/api/ai/assist",
                        {
                            "action": "explain_excerpt",
                            "kind": "lesson_text",
                            "topic_id": "local-ai-basics",
                            "lesson_id": "01-loopback-and-models",
                            "selected_text": "127.0.0.1 binds strictly to loopback.",
                            "user_question": "Explain simply",
                        },
                    )
                    self.assertEqual(st, 200)
                    self.assertTrue(exp_res["ok"])
                    self.assertIn("Loopback keeps traffic", exp_res["text"])

                    # Remote provider requires confirmation before sending excerpt
                    st, _ = req_json("POST", "/api/config", {"provider": "claude", "allow_remote": False})
                    self.assertEqual(st, 200)
                    st, rem_res = req_json(
                        "POST",
                        "/api/ai/assist",
                        {
                            "action": "explain_excerpt",
                            "kind": "question",
                            "topic_id": "local-ai-basics",
                            "lesson_id": "01-loopback-and-models",
                            "question_id": "q1-loopback-host",
                            "selected_text": "Which bind address keeps traffic local?",
                        },
                    )
                    self.assertEqual(st, 200)
                    self.assertFalse(rem_res["ok"])
                    self.assertTrue(rem_res["needs_remote_confirm"])
                    self.assertEqual(rem_res["provider"], "claude")
                finally:
                    server.shutdown()
                    server.server_close()


if __name__ == "__main__":
    unittest.main()
