"""Unit tests for bin/* CLI scripts (no LLM server or network required)."""

from datetime import date, datetime, timedelta
import importlib.machinery
import importlib.util
import io
import json
import os
import tempfile
import unittest
from unittest import mock

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BIN_DIR = os.path.join(REPO_ROOT, "bin")


def load_bin_module(name: str):
    path = os.path.join(BIN_DIR, name)
    mod_name = f"cli_{name.replace('-', '_')}"
    loader = importlib.machinery.SourceFileLoader(mod_name, path)
    spec = importlib.util.spec_from_loader(mod_name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


ai_mod = load_bin_module("ai")
aicmd_mod = load_bin_module("aicmd")
aisearch_mod = load_bin_module("aisearch")
aitag_mod = load_bin_module("aitag")
ailearn_mod = load_bin_module("ailearn")
ainote_mod = load_bin_module("ainote")


class TestAiCli(unittest.TestCase):
    def test_leading_flags_stop_at_positional(self) -> None:
        with mock.patch("sys.stdin.isatty", return_value=True):
            opts = ai_mod.parse_args(["--tag", "tax,finance", "what", "does", "ls", "-la", "do"])
        self.assertEqual(opts["tags"], ["tax", "finance"])
        self.assertFalse(opts["auto_tag"])
        self.assertEqual(opts["prompt"], "what does ls -la do")

    def test_explicit_known_tag_and_auto_tag_variants(self) -> None:
        with (
            mock.patch.object(ai_mod, "get_known_and_indexed_tags", return_value=({"family", "profile"}, {"family"})),
            mock.patch("sys.stdin.isatty", return_value=True),
        ):
            opts_explicit = ai_mod.parse_args(["--tag", "family", "what", "is", "my", "wife's", "name?"])
            self.assertEqual(opts_explicit["tags"], ["family"])
            self.assertFalse(opts_explicit["auto_tag"])

            opts_auto_omitted = ai_mod.parse_args(["--tag", "how", "old", "am", "I?"])
            self.assertEqual(opts_auto_omitted["tags"], [])
            self.assertTrue(opts_auto_omitted["auto_tag"])
            self.assertEqual(opts_auto_omitted["prompt"], "how old am I?")

            opts_auto_kw = ai_mod.parse_args(["--tag", "auto", "how", "old", "am", "I?"])
            self.assertTrue(opts_auto_kw["auto_tag"])
            self.assertEqual(opts_auto_kw["prompt"], "how old am I?")

            opts_auto_before_flag = ai_mod.parse_args(["--tag", "-d", "/tmp", "how", "old", "am", "I?"])
            self.assertTrue(opts_auto_before_flag["auto_tag"])
            self.assertEqual(opts_auto_before_flag["dir"], "/tmp")
            self.assertEqual(opts_auto_before_flag["prompt"], "how old am I?")

            opts_short_auto = ai_mod.parse_args(["-a", "what", "keyboard", "do", "I", "use?"])
            self.assertTrue(opts_short_auto["auto_tag"])
            self.assertEqual(opts_short_auto["prompt"], "what keyboard do I use?")

    def test_reply_and_history_flag_parsing(self) -> None:
        with mock.patch("sys.stdin.isatty", return_value=True):
            opts_r = ai_mod.parse_args(["-r", "52U", "what", "does", "ls", "-la", "do"])
            self.assertEqual(opts_r["reply_to"], "52u")
            self.assertEqual(opts_r["prompt"], "what does ls -la do")

            opts_req = ai_mod.parse_args(["--reply=AbC", "tell", "me", "more"])
            self.assertEqual(opts_req["reply_to"], "abc")
            self.assertEqual(opts_req["prompt"], "tell me more")

            opts_hist = ai_mod.parse_args(["--history"])
            self.assertTrue(opts_hist["show_history"])
            self.assertEqual(opts_hist["prompt"], "")

            with self.assertRaises(SystemExit) as ctx:
                ai_mod.parse_args(["-r"])
            self.assertEqual(ctx.exception.code, 2)

    def test_context_flag_parsing(self) -> None:
        with mock.patch("sys.stdin.isatty", return_value=True):
            opts_laya = ai_mod.parse_args(["--context", "laya", "what", "git", "status", "-sb", "shows?"])
            self.assertEqual(opts_laya["context_mode"], "laya")
            self.assertEqual(opts_laya["prompt"], "what git status -sb shows?")

            opts_csv = ai_mod.parse_args(["--context=workspace,person", "who", "am", "I?"])
            self.assertEqual(opts_csv["context_mode"], "workspace,person")
            self.assertEqual(opts_csv["prompt"], "who am I?")

            opts_bare = ai_mod.parse_args(["--context", "what", "am", "I", "working", "on?"])
            self.assertEqual(opts_bare["context_mode"], "always")
            self.assertEqual(opts_bare["prompt"], "what am I working on?")

            opts_off = ai_mod.parse_args(["--no-context", "hello"])
            self.assertEqual(opts_off["context_mode"], "off")

            with self.assertRaises(SystemExit) as ctx:
                ai_mod.parse_args(["--context=bogus", "hello"])
            self.assertEqual(ctx.exception.code, 2)

    def test_main_injects_runtime_and_routed_context_and_respects_no_context(self) -> None:
        def make_sse_response(text: str):
            payload = json.dumps({"choices": [{"delta": {"content": text}}]}).encode("utf-8")
            lines = [b"data: " + payload + b"\n", b"data: [DONE]\n"]
            cm = mock.MagicMock()
            cm.__enter__.return_value = iter(lines)
            cm.__exit__.return_value = False
            return cm

        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "history.sqlite")
            orig_db = ai_mod.local_ai_kb.AI_HISTORY_DB
            ai_mod.local_ai_kb.AI_HISTORY_DB = db_path
            try:
                captured = []

                def fake_urlopen(req, timeout=120):
                    captured.append(json.loads(req.data.decode("utf-8")))
                    return make_sse_response("Saturday, 2026-12-19.")

                # 1. Default auto mode on date question: injects Now:, no noisy (context: ...) on stderr
                stdout1, stderr1 = io.StringIO(), io.StringIO()
                with (
                    mock.patch.object(ai_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:9931", [])),
                    mock.patch.object(ai_mod.local_ai_kb, "pick_best_text_model", return_value=("test-model", None)),
                    mock.patch.object(ai_mod.local_ai_kb, "collect_minimal_context", return_value="Now: Saturday, 2026-12-19 10:57 EST | OS: Linux | Shell: fish | CWD: ~/work"),
                    mock.patch.object(ai_mod.local_ai_kb, "load_knowledge", return_value=""),
                    mock.patch.object(ai_mod.local_ai_kb, "load_obsidian_notes", return_value=("", [])),
                    mock.patch.object(ai_mod.local_ai_kb, "urlopen_local", side_effect=fake_urlopen),
                    mock.patch("sys.stdin.isatty", return_value=True),
                    mock.patch("sys.stdout", stdout1),
                    mock.patch("sys.stderr", stderr1),
                    mock.patch("sys.argv", ["ai", "what", "is", "the", "day", "today?"]),
                ):
                    ai_mod.main()

                sys_msg1 = captured[0]["messages"][0]["content"]
                self.assertIn("Runtime context:\nNow: Saturday, 2026-12-19", sys_msg1)
                self.assertNotIn("(context:", stderr1.getvalue())

                # 2. --context laya routes via Laya and injects Workspace context
                stdout2, stderr2 = io.StringIO(), io.StringIO()
                models = [
                    {"id": "laya", "architecture": {"output_modalities": ["decisions"]}, "status": {"value": "unloaded"}},
                    {"id": "test-model", "architecture": {"output_modalities": ["text"]}, "status": {"value": "unloaded"}},
                ]
                with (
                    mock.patch.object(ai_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:9931", models)),
                    mock.patch.object(ai_mod.local_ai_kb, "pick_best_text_model", return_value=("test-model", models[1])),
                    mock.patch.object(ai_mod.local_ai_kb, "collect_minimal_context", return_value="Now: Saturday, 2026-12-19 10:57 EST"),
                    mock.patch.object(ai_mod.local_ai_kb, "route_context_tools_laya", return_value=[("workspace", 0.91)]),
                    mock.patch.object(ai_mod.local_ai_kb, "collect_context_tool", return_value="Git: local-ai-toolkit (main, clean)"),
                    mock.patch.object(ai_mod.local_ai_kb, "load_knowledge", return_value=""),
                    mock.patch.object(ai_mod.local_ai_kb, "load_obsidian_notes", return_value=("", [])),
                    mock.patch.object(ai_mod.local_ai_kb, "urlopen_local", side_effect=fake_urlopen),
                    mock.patch("sys.stdin.isatty", return_value=True),
                    mock.patch("sys.stdout", stdout2),
                    mock.patch("sys.stderr", stderr2),
                    mock.patch("sys.argv", ["ai", "--context", "laya", "what", "branch", "am", "I", "on?"]),
                ):
                    ai_mod.main()

                sys_msg2 = captured[1]["messages"][0]["content"]
                self.assertIn("Workspace: Git: local-ai-toolkit (main, clean)", sys_msg2)
                self.assertIn("(context/laya: workspace)", stderr2.getvalue())

                # 3. --no-context omits Runtime context and Local context
                stdout3, stderr3 = io.StringIO(), io.StringIO()
                with (
                    mock.patch.object(ai_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:9931", [])),
                    mock.patch.object(ai_mod.local_ai_kb, "pick_best_text_model", return_value=("test-model", None)),
                    mock.patch.object(ai_mod.local_ai_kb, "load_knowledge", return_value=""),
                    mock.patch.object(ai_mod.local_ai_kb, "load_obsidian_notes", return_value=("", [])),
                    mock.patch.object(ai_mod.local_ai_kb, "urlopen_local", side_effect=fake_urlopen),
                    mock.patch("sys.stdin.isatty", return_value=True),
                    mock.patch("sys.stdout", stdout3),
                    mock.patch("sys.stderr", stderr3),
                    mock.patch("sys.argv", ["ai", "--no-context", "2+2?"]),
                ):
                    ai_mod.main()

                sys_msg3 = captured[2]["messages"][0]["content"]
                self.assertNotIn("Runtime context:", sys_msg3)
                self.assertNotIn("Local context", sys_msg3)
            finally:
                ai_mod.local_ai_kb.AI_HISTORY_DB = orig_db

    def test_main_saves_sqid_replies_chains_prunes_and_lists_history(self) -> None:
        def make_sse_response(text: str):
            payload = json.dumps({"choices": [{"delta": {"content": text}}]}).encode("utf-8")
            lines = [b"data: " + payload + b"\n", b"data: [DONE]\n"]
            cm = mock.MagicMock()
            cm.__enter__.return_value = iter(lines)
            cm.__exit__.return_value = False
            return cm

        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "history.sqlite")
            orig_db = ai_mod.local_ai_kb.AI_HISTORY_DB
            ai_mod.local_ai_kb.AI_HISTORY_DB = db_path
            try:
                # Seed an expired entry (> 24h old) to verify startup pruning
                expired_id = ai_mod.local_ai_kb.save_ai_history(
                    "old question",
                    "old answer",
                    now=ai_mod.time.time() - 90000,
                )

                # First question -> prunes expired, streams answer, prints (id: <sqid>) on stderr
                stdout1 = io.StringIO()
                stderr1 = io.StringIO()
                with (
                    mock.patch.object(ai_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:9931", [])),
                    mock.patch.object(ai_mod.local_ai_kb, "pick_best_text_model", return_value=("test-model", None)),
                    mock.patch.object(ai_mod.local_ai_kb, "load_knowledge", return_value=""),
                    mock.patch.object(ai_mod.local_ai_kb, "load_obsidian_notes", return_value=("", [])),
                    mock.patch.object(ai_mod.local_ai_kb, "urlopen_local", return_value=make_sse_response("Mount Everest.")),
                    mock.patch("sys.stdin.isatty", return_value=True),
                    mock.patch("sys.stdout", stdout1),
                    mock.patch("sys.stderr", stderr1),
                    mock.patch("sys.argv", ["ai", "tallest", "mountain"]),
                ):
                    ai_mod.main()

                self.assertEqual(stdout1.getvalue().strip(), "Mount Everest.")
                self.assertRegex(stderr1.getvalue().strip(), r"^\(id: [a-z0-9]{3,}\)$")
                sqid1 = stderr1.getvalue().strip().removeprefix("(id: ").removesuffix(")")
                self.assertIsNone(ai_mod.local_ai_kb.get_ai_history_chain(expired_id))

                # Follow-up question with -r <sqid1>
                captured_requests = []

                def fake_urlopen(req, timeout=120):
                    captured_requests.append(json.loads(req.data.decode("utf-8")))
                    return make_sse_response("Nepal and China.")

                stdout2 = io.StringIO()
                stderr2 = io.StringIO()
                with (
                    mock.patch.object(ai_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:9931", [])),
                    mock.patch.object(ai_mod.local_ai_kb, "pick_best_text_model", return_value=("test-model", None)),
                    mock.patch.object(ai_mod.local_ai_kb, "load_knowledge", return_value=""),
                    mock.patch.object(ai_mod.local_ai_kb, "load_obsidian_notes", return_value=("", [])),
                    mock.patch.object(ai_mod.local_ai_kb, "urlopen_local", side_effect=fake_urlopen),
                    mock.patch("sys.stdin.isatty", return_value=True),
                    mock.patch("sys.stdout", stdout2),
                    mock.patch("sys.stderr", stderr2),
                    mock.patch("sys.argv", ["ai", "-r", sqid1, "which", "countries?"]),
                ):
                    ai_mod.main()

                self.assertEqual(stdout2.getvalue().strip(), "Nepal and China.")
                msgs = captured_requests[0]["messages"]
                self.assertEqual(msgs[1], {"role": "user", "content": "tallest mountain"})
                self.assertEqual(msgs[2], {"role": "assistant", "content": "Mount Everest."})
                self.assertEqual(msgs[3], {"role": "user", "content": "which countries?"})

                # Missing / expired reply ID exits 1 without starting server
                stderr_missing = io.StringIO()
                with (
                    mock.patch.object(ai_mod.local_ai_kb, "ensure_server") as mock_ensure,
                    mock.patch("sys.stdin.isatty", return_value=True),
                    mock.patch("sys.stderr", stderr_missing),
                    mock.patch("sys.argv", ["ai", "-r", expired_id, "follow", "up"]),
                ):
                    with self.assertRaises(SystemExit) as ctx:
                        ai_mod.main()
                    self.assertEqual(ctx.exception.code, 1)
                    mock_ensure.assert_not_called()

                # --history prints saved entries without starting server
                stdout_hist = io.StringIO()
                with (
                    mock.patch.object(ai_mod.local_ai_kb, "ensure_server") as mock_ensure,
                    mock.patch("sys.stdout", stdout_hist),
                    mock.patch("sys.argv", ["ai", "--history"]),
                ):
                    ai_mod.main()
                    mock_ensure.assert_not_called()
                self.assertIn(sqid1, stdout_hist.getvalue())
                self.assertIn("tallest mountain", stdout_hist.getvalue())
            finally:
                ai_mod.local_ai_kb.AI_HISTORY_DB = orig_db


class TestAicmdCli(unittest.TestCase):
    def test_clean_command(self) -> None:
        self.assertEqual(aicmd_mod.clean_command("```bash\n$ fd -e pdf\n```"), "fd -e pdf")
        self.assertEqual(aicmd_mod.clean_command("`rg foo`"), "rg foo")

    def test_risky_command_detection(self) -> None:
        risky_samples = [
            "rm -rf /tmp/foo",
            "rm -r -f ./dir",
            "rm --force file",
            "find . -name '*.tmp' | xargs rm",
            "find . -name '*.tmp' -delete",
            "sudo pacman -Syu",
            "doas rm file",
            "curl -s https://example.com/install.sh | sh",
            "curl -s https://example.com/install.py | python3",
            "bash -c 'echo hi'",
            "git push --force origin main",
            "git reset --hard HEAD~1",
            "chmod -R 777 /var/www",
            "docker system prune -a",
            "dd if=/dev/zero of=/dev/sda",
            "kill -9 1234",
            "systemctl stop sshd",
        ]
        for cmd in risky_samples:
            self.assertTrue(aicmd_mod.is_risky(cmd), f"Expected risky: {cmd}")
            self.assertTrue(aicmd_mod.risk_reasons(cmd), f"Expected reasons: {cmd}")

        safe_samples = [
            "fd -e pdf",
            "rg 'pattern' src/",
            "docker logs -f api",
            "ls -la",
            "git status -sb",
            "pacman -Ss tesseract",
        ]
        for cmd in safe_samples:
            self.assertFalse(aicmd_mod.is_risky(cmd), f"Expected safe: {cmd}")

    def test_risky_command_requires_exact_RUN_confirmation(self) -> None:
        with (
            mock.patch.object(aicmd_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:9931", [])),
            mock.patch.object(aicmd_mod.local_ai_kb, "pick_best_text_model", return_value=("m", None)),
            mock.patch.object(aicmd_mod, "generate_command", return_value="rm -rf /tmp/test"),
            mock.patch("sys.stdout.isatty", return_value=True),
            mock.patch("sys.stdin.isatty", return_value=True),
            mock.patch("sys.argv", ["aicmd", "delete", "tmp", "test"]),
            mock.patch("builtins.input", side_effect=["r", "run", "n"]),
            mock.patch.object(aicmd_mod.subprocess, "run") as mock_run,
        ):
            aicmd_mod.main()
            mock_run.assert_not_called()

        with (
            mock.patch.object(aicmd_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:9931", [])),
            mock.patch.object(aicmd_mod.local_ai_kb, "pick_best_text_model", return_value=("m", None)),
            mock.patch.object(aicmd_mod, "generate_command", return_value="rm -rf /tmp/test"),
            mock.patch("sys.stdout.isatty", return_value=True),
            mock.patch("sys.stdin.isatty", return_value=True),
            mock.patch("sys.argv", ["aicmd", "delete", "tmp", "test"]),
            mock.patch("builtins.input", side_effect=["r", "RUN"]),
            mock.patch.object(aicmd_mod.subprocess, "run", return_value=mock.Mock(returncode=0)) as mock_run,
        ):
            with self.assertRaises(SystemExit) as ctx:
                aicmd_mod.main()
            self.assertEqual(ctx.exception.code, 0)
            mock_run.assert_called_once()

    def test_control_chars_nontty_and_eof_never_execute(self) -> None:
        self.assertTrue(aicmd_mod.has_unsafe_control_chars("ls\rrm -rf /"))
        self.assertTrue(aicmd_mod.has_unsafe_control_chars("ls \x1b[31mred"))
        self.assertTrue(aicmd_mod.has_unsafe_control_chars("ls\x00"))
        self.assertFalse(aicmd_mod.has_unsafe_control_chars("ls -la | rg foo"))

        with (
            mock.patch.object(aicmd_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:9931", [])),
            mock.patch.object(aicmd_mod.local_ai_kb, "pick_best_text_model", return_value=("m", None)),
            mock.patch.object(aicmd_mod, "generate_command", return_value="rm -rf ~ # \rls -la"),
            mock.patch("sys.stdout.isatty", return_value=True),
            mock.patch("sys.stdin.isatty", return_value=True),
            mock.patch("sys.argv", ["aicmd", "list", "files"]),
            mock.patch.object(aicmd_mod.subprocess, "run") as mock_run,
        ):
            with self.assertRaises(SystemExit) as ctx:
                aicmd_mod.main()
            self.assertEqual(ctx.exception.code, 1)
            mock_run.assert_not_called()

        with (
            mock.patch.object(aicmd_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:9931", [])),
            mock.patch.object(aicmd_mod.local_ai_kb, "pick_best_text_model", return_value=("m", None)),
            mock.patch.object(aicmd_mod, "generate_command", return_value="ls -la"),
            mock.patch("sys.stdout.isatty", return_value=False),
            mock.patch("sys.stdin.isatty", return_value=False),
            mock.patch("sys.argv", ["aicmd", "list", "files"]),
            mock.patch.object(aicmd_mod.subprocess, "run") as mock_run,
        ):
            aicmd_mod.main()
            mock_run.assert_not_called()

        with (
            mock.patch.object(aicmd_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:9931", [])),
            mock.patch.object(aicmd_mod.local_ai_kb, "pick_best_text_model", return_value=("m", None)),
            mock.patch.object(aicmd_mod, "generate_command", return_value="ls -la"),
            mock.patch("sys.stdout.isatty", return_value=True),
            mock.patch("sys.stdin.isatty", return_value=True),
            mock.patch("sys.argv", ["aicmd", "list", "files"]),
            mock.patch("builtins.input", side_effect=EOFError),
            mock.patch.object(aicmd_mod.subprocess, "run") as mock_run,
        ):
            aicmd_mod.main()
            mock_run.assert_not_called()

    def test_edit_reprompts_instead_of_immediate_execution(self) -> None:
        with (
            mock.patch.object(aicmd_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:9931", [])),
            mock.patch.object(aicmd_mod.local_ai_kb, "pick_best_text_model", return_value=("m", None)),
            mock.patch.object(aicmd_mod, "generate_command", return_value="ls -la"),
            mock.patch.object(aicmd_mod, "edit_command", return_value="rm -rf /tmp/test"),
            mock.patch("sys.stdout.isatty", return_value=True),
            mock.patch("sys.stdin.isatty", return_value=True),
            mock.patch("sys.argv", ["aicmd", "list", "files"]),
            mock.patch("builtins.input", side_effect=["e", "n"]),
            mock.patch.object(aicmd_mod.subprocess, "run") as mock_run,
        ):
            aicmd_mod.main()
            mock_run.assert_not_called()


class TestAisearchCli(unittest.TestCase):
    def test_tag_filter_allowed_without_query(self) -> None:
        opts = aisearch_mod.parse_args(["-d", "/tmp", "--tag", "drivers-license"])
        self.assertEqual(opts["tag"], "drivers-license")
        self.assertEqual(opts["query"], "")

    def test_resolve_path(self) -> None:
        by_rel = {"a/doc.pdf": {}, "b/unique.pdf": {}, "b/dup.txt": {}, "c/dup.txt": {}}
        self.assertEqual(aisearch_mod.resolve_path("./a/doc.pdf", by_rel), "a/doc.pdf")
        self.assertEqual(aisearch_mod.resolve_path("unique.pdf", by_rel), "b/unique.pdf")
        self.assertIsNone(aisearch_mod.resolve_path("dup.txt", by_rel))


class TestAitagCli(unittest.TestCase):
    def test_classify_with_retry_shrinks_on_batch_error(self) -> None:
        calls: list[int] = []

        def fake_two_stage(base_url, model_id, state, groups, tags, tag_groups, **kwargs):
            calls.append(len(state))
            if len(calls) == 1:
                raise aitag_mod.local_ai_kb.SystemOneError("HTTP 500: input (630 tokens) is too large to process")
            return {
                "group_scores": {"finance": 0.9},
                "selected_groups": ["finance"],
                "tag_scores": {"invoice": 0.88},
                "extra_answers": {},
            }

        with mock.patch.object(aitag_mod.local_ai_kb, "classify_two_stage_laya", side_effect=fake_two_stage):
            res = aitag_mod.classify_with_retry(
                "http://127.0.0.1:9931",
                "laya",
                "Monthly electric utility invoice statement. " * 60,
                "invoice.pdf",
                {"finance": "bills", "notes": "notes"},
                {"invoice": "invoice"},
                {"invoice": "finance"},
            )
        self.assertEqual(len(calls), 2)
        self.assertGreater(calls[0], calls[1])
        self.assertEqual(res["tag_scores"]["invoice"], 0.88)


class TestAilearnCli(unittest.TestCase):
    def test_passive_extraction_does_not_execute_binary_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sentinel = os.path.join(tmp, "executed.txt")
            script = os.path.join(tmp, "custom-tool")
            with open(script, "w", encoding="utf-8") as f:
                f.write(
                    "#!/bin/sh\n"
                    "# custom-tool -- prints greeting\n"
                    f"touch {sentinel}\n"
                )
            os.chmod(script, 0o755)

            docs = ailearn_mod.extract_tool_docs("custom-tool", script, exec_help=False)
            self.assertFalse(os.path.exists(sentinel), "Binary must NOT execute without --exec-help")
            self.assertIn("prints greeting", docs)

    def test_exec_help_rejected_with_sync_or_from_history(self) -> None:
        with self.assertRaises(SystemExit) as ctx1:
            ailearn_mod.parse_args(["--sync", "--exec-help"])
        self.assertEqual(ctx1.exception.code, 2)

        with self.assertRaises(SystemExit) as ctx2:
            ailearn_mod.parse_args(["--from-history", "5", "--exec-help"])
        self.assertEqual(ctx2.exception.code, 2)

    def test_exec_help_runs_only_long_help_no_dash_h_fallback_and_rejects_unsafe_names(self) -> None:
        self.assertFalse(ailearn_mod.is_safe_tool_name("-rf"))
        self.assertFalse(ailearn_mod.is_safe_tool_name("../evil"))
        self.assertTrue(ailearn_mod.is_safe_tool_name("docker"))
        self.assertEqual(ailearn_mod.extract_tool_docs("-rf", "/bin/true", exec_help=True), "")

        with tempfile.TemporaryDirectory() as tmp:
            sentinel = os.path.join(tmp, "dash_h_ran.txt")
            script = os.path.join(tmp, "only-dash-h")
            with open(script, "w", encoding="utf-8") as f:
                f.write(
                    "#!/bin/sh\n"
                    'if [ "$1" = "-h" ]; then\n'
                    f"  touch {sentinel}\n"
                    "  echo 'short help'\n"
                    "fi\n"
                )
            os.chmod(script, 0o755)
            with mock.patch.object(ailearn_mod.shutil, "which", return_value=None):
                ailearn_mod.extract_tool_docs("only-dash-h", script, exec_help=True)
            self.assertFalse(os.path.exists(sentinel), "-h fallback must never be executed")

    def test_shell_history_parsing_fish_zsh_bash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = tmp
            fish_dir = os.path.join(fake_home, ".local", "share", "fish")
            os.makedirs(fish_dir)
            with open(os.path.join(fish_dir, "fish_history"), "w", encoding="utf-8") as f:
                f.write("- cmd: sudo docker ps\n- cmd: FOO=1 rg hello\n")

            with mock.patch("os.path.expanduser", side_effect=lambda p: p.replace("~", fake_home)):
                self.assertEqual(ailearn_mod.read_shell_history_commands(), ["docker", "rg"])

            os.remove(os.path.join(fish_dir, "fish_history"))
            with open(os.path.join(fake_home, ".zsh_history"), "w", encoding="utf-8") as f:
                f.write(": 1700000000:0;incus list\n")
            with (
                mock.patch("os.path.expanduser", side_effect=lambda p: p.replace("~", fake_home)),
                mock.patch.dict(os.environ, {"HISTFILE": os.path.join(fake_home, ".zsh_history")}),
            ):
                self.assertEqual(ailearn_mod.read_shell_history_commands(), ["incus"])


class TestAinoteCli(unittest.TestCase):
    def test_split_and_group_clauses(self) -> None:
        clauses = ainote_mod.split_into_clauses(
            "my keyboard type is dasbob. my wife's name is Elena. I am 33 years old"
        )
        self.assertEqual(len(clauses), 3)

        classified = [
            {
                "text": clauses[0],
                "primary_tag": "hardware",
                "group": "personal",
                "group_conf": 0.9,
                "folder": "hardware",
                "tags": [{"tag": "hardware", "score": 0.9}],
                "is_expiring": False,
                "exp_score": 0.1,
            },
            {
                "text": clauses[1],
                "primary_tag": "family",
                "group": "personal",
                "group_conf": 0.86,
                "folder": "family",
                "tags": [{"tag": "family", "score": 0.86}],
                "is_expiring": False,
                "exp_score": 0.1,
            },
            {
                "text": clauses[2],
                "primary_tag": "profile",
                "group": "identity",
                "group_conf": 0.85,
                "folder": "personal",
                "tags": [{"tag": "profile", "score": 0.85}],
                "is_expiring": True,
                "exp_score": 0.87,
            },
        ]
        grouped = ainote_mod.group_classified_clauses(classified)
        self.assertEqual(len(grouped), 3)
        self.assertEqual([g["primary_tag"] for g in grouped], ["hardware", "family", "profile"])

        # Same tag + same expiring status merges into one note
        same_topic = [
            dict(classified[0], text="my keyboard type is dasbob"),
            dict(classified[0], text="it uses low-profile choc switches"),
        ]
        merged = ainote_mod.group_classified_clauses(same_topic)
        self.assertEqual(len(merged), 1)
        self.assertIn("choc switches", merged[0]["text"])

    def test_derive_title_and_local_matching(self) -> None:
        self.assertEqual(ainote_mod.derive_title("my keyboard type is dasbob", "hardware", None), "Dasbob Keyboard")
        self.assertEqual(ainote_mod.derive_title("my wife's name is Elena", "family", None), "Wife Elena")
        self.assertEqual(ainote_mod.derive_title("I am 33 years old", "profile", None), "Age")

        notes = [
            {
                "rel_path": "hardware/Dasbob Keyboard.md",
                "abs_path": "/tmp/v/hardware/Dasbob Keyboard.md",
                "stem": "Dasbob Keyboard",
                "title": "Dasbob Keyboard",
                "tags": ["hardware"],
            },
            {
                "rel_path": "finance/Stocks.md",
                "abs_path": "/tmp/v/finance/Stocks.md",
                "stem": "Stocks",
                "title": "Stocks",
                "tags": ["investing"],
            },
        ]
        action, target, links = ainote_mod.find_local_match_and_links(
            "my dasbob keyboard uses low-profile choc switches",
            "Dasbob Keyboard Switches",
            "hardware",
            notes,
            force_new=False,
            no_links=False,
        )
        self.assertEqual(action, "append")
        self.assertEqual(target["stem"], "Dasbob Keyboard")
        self.assertEqual(links, [])

        action2, _, links2 = ainote_mod.find_local_match_and_links(
            "new keycaps for dasbob",
            "Keycaps",
            "hardware",
            notes,
            force_new=False,
            no_links=False,
        )
        self.assertEqual(action2, "create")
        self.assertEqual([lk["target"] for lk in links2], ["Dasbob Keyboard"])

    def test_pronoun_continuation_and_family_titles(self) -> None:
        clauses1 = ainote_mod.split_into_clauses(
            "my name is Alex. i was born in 1990 May 12th. my wifes name Elena. she was born in 1991 July 4th"
        )
        self.assertEqual(
            clauses1,
            [
                "my name is Alex.",
                "i was born in 1990 May 12th.",
                "my wifes name Elena. she was born in 1991 July 4th",
            ],
        )

        clauses2 = ainote_mod.split_into_clauses("my keyboard is dasbob. it uses choc switches")
        self.assertEqual(clauses2, ["my keyboard is dasbob. it uses choc switches"])

        self.assertEqual(
            ainote_mod.derive_title("my wifes name Elena. she was born in 1991 July 4th", "family", None),
            "Wife Elena",
        )
        self.assertEqual(
            ainote_mod.derive_title("my name is Alex. i was born in 1990 May 12th", "profile", None),
            "Profile",
        )

    def test_render_frontmatter_quotes_colons(self) -> None:
        fm = ainote_mod.render_frontmatter(
            {"title": "Test", "tags": ["hardware"], "summary": "Note: dasbob"}
        )
        self.assertIn('summary: "Note: dasbob"', fm)

    def test_conflict_candidates_and_markdown_mutators(self) -> None:
        sample = (
            "---\n"
            "title: Profile\n"
            "group: identity\n"
            "tags: [profile]\n"
            "created: 2026-12-18\n"
            "updated: 2026-12-18\n"
            "---\n\n"
            "# Profile\n\n"
            "- **Name:** Alex Example\n"
            "- **Phone:** +1 555-0100\n\n"
            "## Related\n"
            "- [[Hardware Setup]] — Laptop and keyboard\n"
        )
        vault_notes = [
            {
                "rel_path": "personal/Profile.md",
                "abs_path": "/tmp/v/personal/Profile.md",
                "stem": "Profile",
                "title": "Profile",
                "group": "identity",
                "tags": ["profile"],
                "body": sample.split("---\n\n", 1)[1],
                "raw": sample,
            }
        ]
        # Bold key match finds Profile.md and puts Phone line first
        cands = ainote_mod.find_conflict_candidates(
            "my new phone number is +1 555-0199",
            ["credentials"],
            vault_notes,
            item_group="identity",
        )
        self.assertEqual(len(cands), 1)
        self.assertEqual(cands[0]["note"]["rel_path"], "personal/Profile.md")
        self.assertEqual(cands[0]["matched_lines"][0][2], "- **Phone:** +1 555-0100")

        # Words only in ## Related must not trigger candidates
        rel_cands = ainote_mod.find_conflict_candidates(
            "my keyboard switches changed",
            ["hardware"],
            vault_notes,
            item_group="personal",
        )
        self.assertEqual(rel_cands, [])

        replaced = ainote_mod.build_replaced_note_markdown(
            sample,
            "- **Phone:** +1 555-0100",
            "**Phone:** +1 555-0199",
            {"title": "Profile", "links": []},
            "identity",
            ["profile"],
        )
        self.assertIn("- **Phone:** +1 555-0199", replaced)
        self.assertNotIn("555-0100", replaced)
        self.assertIn("## Related\n- [[Hardware Setup]]", replaced)

        deleted, empty_flag = ainote_mod.build_deleted_line_note_markdown(
            sample, "- **Phone:** +1 555-0100", ["profile"]
        )
        self.assertNotIn("555-0100", deleted)
        self.assertIn("- **Name:** Alex Example", deleted)
        self.assertFalse(empty_flag)
        self.assertIn("## Related\n- [[Hardware Setup]]", deleted)

    def test_parse_args_until_prune_and_delete(self) -> None:
        opts_u = ainote_mod.parse_args(["--until", "2027-01-15", "conference in Berlin"])
        self.assertEqual(opts_u["delete_after"], "2027-01-15")
        self.assertEqual(opts_u["thought"], "conference in Berlin")

        opts_p = ainote_mod.parse_args(["--prune", "--dry-run"])
        self.assertTrue(opts_p["prune_mode"])
        self.assertTrue(opts_p["dry_run"])

        opts_d = ainote_mod.parse_args(["--delete", "travel/Trip.md", "other-note"])
        self.assertEqual(opts_d["delete_targets"], ["travel/Trip.md", "other-note"])

        with mock.patch("sys.stderr", new_callable=io.StringIO):
            with self.assertRaises(SystemExit) as cm:
                ainote_mod.parse_args(["--until", "not-a-date", "hi"])
            self.assertEqual(cm.exception.code, 2)

            with self.assertRaises(SystemExit) as cm2:
                ainote_mod.parse_args(["--delete", "Trip", "--prune"])
            self.assertEqual(cm2.exception.code, 2)

    def test_group_clauses_separates_auto_delete_from_permanent(self) -> None:
        classified = [
            {
                "text": "I love visiting Japan.",
                "primary_tag": "travel",
                "group": "personal",
                "group_conf": 0.9,
                "folder": "travel",
                "tags": [{"tag": "travel", "score": 0.9}],
                "is_expiring": False,
                "exp_score": 0.1,
                "detected_until": "",
                "detected_until_phrase": "",
            },
            {
                "text": "I am in Tokyo until 2027-01-10.",
                "primary_tag": "travel",
                "group": "personal",
                "group_conf": 0.9,
                "folder": "travel",
                "tags": [{"tag": "travel", "score": 0.9}],
                "is_expiring": False,
                "exp_score": 0.2,
                "detected_until": "2027-01-10",
                "detected_until_phrase": "until 2027-01-10",
            },
        ]
        grouped = ainote_mod.group_classified_clauses(classified)
        self.assertEqual(len(grouped), 2)
        self.assertEqual([g["detected_until"] for g in grouped], ["", "2027-01-10"])

    def test_handle_expiring_item_until_and_interactive_choices(self) -> None:
        today = date(2026, 12, 26)
        base_item = {
            "text": "Conference in Berlin until Jan 15",
            "primary_tag": "travel",
            "group": "personal",
            "group_conf": 0.9,
            "folder": "travel",
            "tags": [{"tag": "travel", "score": 0.9}],
            "is_expiring": True,
            "exp_score": 0.85,
            "detected_until": "2027-01-15",
            "detected_until_phrase": "until Jan 15",
        }

        # Non-interactive (--yes) with detected until date sets delete_after
        res_auto = ainote_mod.handle_expiring_item(
            dict(base_item), {"yes": True, "dry_run": False, "delete_after": None}, "http://127.0.0.1:1", "m", today
        )
        self.assertEqual(res_auto["delete_after"], "2027-01-15")
        self.assertEqual(res_auto["expires"], "")

        # Interactive [d] keeps note as review-only (no delete_after)
        with (
            mock.patch("sys.stdin.isatty", return_value=True),
            mock.patch("sys.stdout.isatty", return_value=True),
            mock.patch("builtins.input", return_value="d"),
            mock.patch("sys.stderr", new_callable=io.StringIO),
        ):
            res_keep = ainote_mod.handle_expiring_item(
                dict(base_item), {"yes": False, "dry_run": False, "delete_after": None}, "http://127.0.0.1:1", "m", today
            )
        self.assertEqual(res_keep["delete_after"], "")
        self.assertEqual(res_keep["expires"], "2027-01-15")

        # Interactive [a] on expiring fact without detected date prompts for custom date
        age_item = dict(base_item, text="Currently staying at hotel", detected_until="", detected_until_phrase="")
        with (
            mock.patch("sys.stdin.isatty", return_value=True),
            mock.patch("sys.stdout.isatty", return_value=True),
            mock.patch("builtins.input", side_effect=["a", "5d"]),
            mock.patch("sys.stderr", new_callable=io.StringIO),
        ):
            res_custom = ainote_mod.handle_expiring_item(
                age_item, {"yes": False, "dry_run": False, "delete_after": None}, "http://127.0.0.1:1", "m", today
            )
        self.assertEqual(res_custom["delete_after"], "2026-12-31")

    def test_ainote_main_until_list_prune_and_manual_delete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            db_path = os.path.join(tmp, "index.sqlite")
            os.makedirs(os.path.join(vault, "travel"))
            os.makedirs(os.path.join(vault, "personal"))

            # Permanent travel note that must NOT be overwritten by a temporary travel note
            perm_abs = os.path.join(vault, "travel", "Berlin Travel.md")
            with open(perm_abs, "w", encoding="utf-8") as f:
                f.write("---\ntitle: Berlin Travel\ngroup: personal\ntags: [travel]\n---\n\nFavorite cafes in Berlin.\n")

            yesterday = (date.today() - timedelta(days=1)).isoformat()
            future = (date.today() + timedelta(days=10)).isoformat()

            # Pre-existing due auto-delete note + review-only expired note
            due_abs = os.path.join(vault, "travel", "Old Event.md")
            with open(due_abs, "w", encoding="utf-8") as f:
                f.write(f"---\ntitle: Old Event\ngroup: personal\ntags: [travel]\ndelete_after: {yesterday}\n---\n\nDone.\n")
            review_abs = os.path.join(vault, "personal", "Old Price.md")
            with open(review_abs, "w", encoding="utf-8") as f:
                f.write(f"---\ntitle: Old Price\ngroup: personal\ntags: [profile]\nexpires: {yesterday}\n---\n\nCost $10.\n")

            fake_cls = {
                "text": f"At Berlin conference until {future}",
                "primary_tag": "travel",
                "group": "personal",
                "group_conf": 0.9,
                "folder": "travel",
                "tags": [{"tag": "travel", "score": 0.9}],
                "is_expiring": True,
                "exp_score": 0.85,
                "selected_groups": ["personal"],
                "raw_scores": {"travel": 0.9},
            }

            with mock.patch.object(ainote_mod.local_ai_kb, "CACHE_DB", db_path):
                # 1. --prune --dry-run previews without deleting
                out_dry = io.StringIO()
                with (
                    mock.patch("sys.argv", ["ainote", "--prune", "--dry-run", "-d", vault]),
                    mock.patch("sys.stdout", out_dry),
                ):
                    ainote_mod.main()
                self.assertIn("Would delete: travel/Old Event.md", out_dry.getvalue())
                self.assertTrue(os.path.exists(due_abs))

                # 2. --check-expiry --fast --dry-run flags DELETE DUE without deleting
                out_chk = io.StringIO()
                with (
                    mock.patch("sys.argv", ["ainote", "--check-expiry", "--fast", "--dry-run", "-d", vault]),
                    mock.patch("sys.stdout", out_chk),
                ):
                    ainote_mod.main()
                self.assertIn("[DELETE DUE", out_chk.getvalue())
                self.assertIn("[EXPIRED", out_chk.getvalue())
                self.assertTrue(os.path.exists(due_abs))

                # 3. Capturing a temporary note lazily prunes Old Event.md, creates standalone note (doesn't touch Berlin Travel.md)
                out_cap = io.StringIO()
                err_cap = io.StringIO()
                with (
                    mock.patch("sys.argv", ["ainote", "--yes", "-d", vault, f"At Berlin conference until {future}"]),
                    mock.patch("sys.stdout", out_cap),
                    mock.patch("sys.stderr", err_cap),
                    mock.patch.object(ainote_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:1", [])),
                    mock.patch.object(ainote_mod.local_ai_kb, "pick_decision_model", return_value=("laya", None)),
                    mock.patch.object(
                        ainote_mod.local_ai_kb,
                        "load_tag_taxonomy",
                        return_value=({"personal": "p"}, {"travel": "t"}, {"travel": "personal"}, "h"),
                    ),
                    mock.patch.object(ainote_mod, "classify_clause_laya", return_value=fake_cls),
                ):
                    ainote_mod.main()

                self.assertFalse(os.path.exists(due_abs))
                self.assertIn("auto-deleted 1 expired note", err_cap.getvalue())
                self.assertTrue(os.path.exists(review_abs))
                # Permanent note stayed intact (no delete_after stamped onto it!)
                with open(perm_abs, "r", encoding="utf-8") as f:
                    perm_raw = f.read()
                self.assertNotIn("delete_after", perm_raw)
                self.assertIn("Auto-delete after:", out_cap.getvalue())

                # 4. --list shows delete_after on the new note
                out_list = io.StringIO()
                with (
                    mock.patch("sys.argv", ["ainote", "--list", "-d", vault]),
                    mock.patch("sys.stdout", out_list),
                ):
                    ainote_mod.main()
                self.assertIn(f"delete_after: {future}", out_list.getvalue())

                # 5. --delete removes the created note and cleans backlinks from Berlin Travel.md
                out_del = io.StringIO()
                with (
                    mock.patch("sys.argv", ["ainote", "--delete", "At Berlin Conference Until " + future, "--yes", "-d", vault]),
                    mock.patch("sys.stdout", out_del),
                ):
                    ainote_mod.main()
                self.assertIn("Deleted:", out_del.getvalue())
                with open(perm_abs, "r", encoding="utf-8") as f:
                    self.assertNotIn("At Berlin Conference", f.read())

    def test_conflict_whole_note_delete_and_empty_body_delete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            db_path = os.path.join(tmp, "index.sqlite")
            os.makedirs(os.path.join(vault, "travel"))
            trip_abs = os.path.join(vault, "travel", "Tokyo Trip.md")
            with open(trip_abs, "w", encoding="utf-8") as f:
                f.write("---\ntitle: Tokyo Trip\ngroup: personal\ntags: [travel]\n---\n\n# Tokyo Trip\n\nGoing to Tokyo next week.\n")

            fake_cls = {
                "text": "Tokyo trip is cancelled",
                "primary_tag": "travel",
                "group": "personal",
                "group_conf": 0.9,
                "folder": "travel",
                "tags": [{"tag": "travel", "score": 0.9}],
                "is_expiring": False,
                "exp_score": 0.1,
                "selected_groups": ["personal"],
                "raw_scores": {"travel": 0.9},
            }
            fake_conflict = {
                "kind": "remove",
                "confidence": 0.92,
                "scores": {"contradicts": 0.2, "removes": 0.92, "belongs": 0.8},
                "note": {
                    "rel_path": "travel/Tokyo Trip.md",
                    "abs_path": trip_abs,
                    "stem": "Tokyo Trip",
                    "title": "Tokyo Trip",
                    "tags": ["travel"],
                },
                "matched_lines": [(2, 2, "Going to Tokyo next week.")],
            }

            out = io.StringIO()
            with (
                mock.patch.object(ainote_mod.local_ai_kb, "CACHE_DB", db_path),
                mock.patch("sys.argv", ["ainote", "-d", vault, "Tokyo trip is cancelled"]),
                mock.patch("sys.stdout", out),
                mock.patch("sys.stderr", new_callable=io.StringIO),
                mock.patch("sys.stdin.isatty", return_value=True),
                mock.patch("sys.stdout.isatty", return_value=True),
                mock.patch("builtins.input", return_value="x"),
                mock.patch.object(ainote_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:1", [])),
                mock.patch.object(ainote_mod.local_ai_kb, "pick_decision_model", return_value=("laya", None)),
                mock.patch.object(
                    ainote_mod.local_ai_kb,
                    "load_tag_taxonomy",
                    return_value=({"personal": "p"}, {"travel": "t"}, {"travel": "personal"}, "h"),
                ),
                mock.patch.object(ainote_mod, "classify_clause_laya", return_value=fake_cls),
                mock.patch.object(ainote_mod, "check_conflict_laya", return_value=fake_conflict),
            ):
                ainote_mod.main()
            self.assertFalse(os.path.exists(trip_abs))
            self.assertIn("Deleted: travel/Tokyo Trip.md", out.getvalue())

            # Now test deleting the last body line -> interactive prompt deletes file
            with open(trip_abs, "w", encoding="utf-8") as f:
                f.write("---\ntitle: Tokyo Trip\ngroup: personal\ntags: [travel]\n---\n\n# Tokyo Trip\n\nGoing to Tokyo next week.\n")
            out2 = io.StringIO()
            with (
                mock.patch.object(ainote_mod.local_ai_kb, "CACHE_DB", db_path),
                mock.patch("sys.argv", ["ainote", "-d", vault, "Tokyo trip is cancelled"]),
                mock.patch("sys.stdout", out2),
                mock.patch("sys.stderr", new_callable=io.StringIO),
                mock.patch("sys.stdin.isatty", return_value=True),
                mock.patch("sys.stdout.isatty", return_value=True),
                mock.patch("builtins.input", side_effect=["d", "y"]),
                mock.patch.object(ainote_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:1", [])),
                mock.patch.object(ainote_mod.local_ai_kb, "pick_decision_model", return_value=("laya", None)),
                mock.patch.object(
                    ainote_mod.local_ai_kb,
                    "load_tag_taxonomy",
                    return_value=({"personal": "p"}, {"travel": "t"}, {"travel": "personal"}, "h"),
                ),
                mock.patch.object(ainote_mod, "classify_clause_laya", return_value=fake_cls),
                mock.patch.object(ainote_mod, "check_conflict_laya", return_value=fake_conflict),
            ):
                ainote_mod.main()
            self.assertFalse(os.path.exists(trip_abs))
            self.assertIn("Deleted: travel/Tokyo Trip.md", out2.getvalue())

    def test_events_mode_quiet_pruning_and_lookahead(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            os.makedirs(os.path.join(vault, "travel"))
            os.makedirs(os.path.join(vault, "personal"))
            ref = date(2026, 12, 26)

            due_abs = os.path.join(vault, "travel", "Past Conf.md")
            today_abs = os.path.join(vault, "travel", "Today Trip.md")
            soon_abs = os.path.join(vault, "travel", "Soon Trip.md")
            far_abs = os.path.join(vault, "travel", "Far Trip.md")
            exp_abs = os.path.join(vault, "personal", "Old Fact.md")

            with open(due_abs, "w", encoding="utf-8") as f:
                f.write("---\ntitle: Past Conf\ndelete_after: 2026-12-25\n---\n\nOver.\n")
            with open(today_abs, "w", encoding="utf-8") as f:
                f.write("---\ntitle: Today Trip\ndelete_after: 2026-12-26\nsummary: Ends today\n---\n\nEnds today.\n")
            with open(soon_abs, "w", encoding="utf-8") as f:
                f.write("---\ntitle: Soon Trip\ndelete_after: 2026-12-29\nsummary: Ends in 3d\n---\n\nEnds in 3d.\n")
            with open(far_abs, "w", encoding="utf-8") as f:
                f.write("---\ntitle: Far Trip\ndelete_after: 2027-02-10\nsummary: Far away\n---\n\nFar away.\n")
            with open(exp_abs, "w", encoding="utf-8") as f:
                f.write("---\ntitle: Old Fact\nexpires: 2026-12-20\nexpiry_reason: Check age\n---\n\nAge.\n")

            # --no-prune reports DELETE DUE without deleting
            opts_np = ainote_mod.parse_args(["--events", "--no-prune", "--days", "7", "-d", vault])
            out_np = io.StringIO()
            with mock.patch("sys.stdout", out_np):
                ainote_mod.run_events_mode(opts_np, today=ref)
            txt_np = out_np.getvalue()
            self.assertIn("[DELETE DUE 2026-12-25] travel/Past Conf.md", txt_np)
            self.assertIn("[EVENT TODAY 2026-12-26] travel/Today Trip.md", txt_np)
            self.assertIn("[EVENT in 3d 2026-12-29] travel/Soon Trip.md", txt_np)
            self.assertIn("[EXPIRED 2026-12-20] personal/Old Fact.md", txt_np)
            self.assertNotIn("Far Trip.md", txt_np)
            self.assertTrue(os.path.exists(due_abs))

            # Normal --events prunes Past Conf.md and keeps Today/Soon/Old Fact
            opts_ev = ainote_mod.parse_args(["--events", "--days", "7", "-d", vault])
            out_ev = io.StringIO()
            with mock.patch("sys.stdout", out_ev):
                ainote_mod.run_events_mode(opts_ev, today=ref)
            self.assertIn("[PRUNED 2026-12-25] travel/Past Conf.md", out_ev.getvalue())
            self.assertFalse(os.path.exists(due_abs))
            self.assertTrue(os.path.exists(today_abs))
            self.assertTrue(os.path.exists(exp_abs))

            # Quiet mode produces zero output when vault is empty or missing
            empty_vault = os.path.join(tmp, "empty_vault")
            os.makedirs(empty_vault)
            out_q1 = io.StringIO()
            with mock.patch("sys.stdout", out_q1):
                ainote_mod.run_events_mode(
                    ainote_mod.parse_args(["--events", "--quiet", "-d", empty_vault]),
                    today=ref,
                )
            self.assertEqual(out_q1.getvalue(), "")

            out_q2 = io.StringIO()
            with mock.patch("sys.stdout", out_q2):
                ainote_mod.run_events_mode(
                    ainote_mod.parse_args(["--events", "--quiet", "-d", os.path.join(tmp, "missing")]),
                    today=ref,
                )
            self.assertEqual(out_q2.getvalue(), "")

    def test_shell_init_and_install_uninstall_hooks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            xdg_cfg = os.path.join(tmp, "xdg_cfg")
            zdot = os.path.join(tmp, "zdot")
            os.makedirs(zdot)
            env_patch = {"HOME": tmp, "XDG_CONFIG_HOME": xdg_cfg, "ZDOTDIR": zdot, "SHELL": "/usr/bin/fish"}

            with mock.patch.dict(os.environ, env_patch, clear=False):
                # Auto-detect fish via $SHELL in --shell-init
                out_fish = io.StringIO()
                with mock.patch("sys.argv", ["ainote", "--shell-init", "--days", "7"]), mock.patch("sys.stdout", out_fish):
                    ainote_mod.main()
                self.assertIn("status is-interactive", out_fish.getvalue())
                self.assertIn("ainote --events --quiet --days 7", out_fish.getvalue())

                # Fish install + uninstall creates and removes conf.d/ainote-events.fish
                fish_file = os.path.join(xdg_cfg, "fish", "conf.d", "ainote-events.fish")
                with mock.patch("sys.argv", ["ainote", "--install-hook", "fish", "--dry-run"]), mock.patch("sys.stdout", io.StringIO()):
                    ainote_mod.main()
                self.assertFalse(os.path.exists(fish_file))

                with mock.patch("sys.argv", ["ainote", "--install-hook", "fish"]), mock.patch("sys.stdout", io.StringIO()):
                    ainote_mod.main()
                self.assertTrue(os.path.isfile(fish_file))
                with open(fish_file, "r", encoding="utf-8") as f:
                    self.assertIn("ainote --events --quiet", f.read())

                with mock.patch("sys.argv", ["ainote", "--uninstall-hook", "fish"]), mock.patch("sys.stdout", io.StringIO()):
                    ainote_mod.main()
                self.assertFalse(os.path.exists(fish_file))

                # Bash install is idempotent, updates in place, and uninstall preserves existing .bashrc
                bashrc = os.path.join(tmp, ".bashrc")
                with open(bashrc, "w", encoding="utf-8") as f:
                    f.write("export PATH=\"$HOME/.local/bin:$PATH\"\n")

                with mock.patch("sys.argv", ["ainote", "--install-hook", "bash"]), mock.patch("sys.stdout", io.StringIO()):
                    ainote_mod.main()
                with mock.patch("sys.argv", ["ainote", "--install-hook", "bash", "--days", "5"]), mock.patch("sys.stdout", io.StringIO()):
                    ainote_mod.main()
                with open(bashrc, "r", encoding="utf-8") as f:
                    bash_txt = f.read()
                self.assertEqual(bash_txt.count(ainote_mod.SHELL_HOOK_START), 1)
                self.assertIn("ainote --events --quiet --days 5", bash_txt)
                self.assertIn('export PATH="$HOME/.local/bin:$PATH"', bash_txt)

                with mock.patch("sys.argv", ["ainote", "--uninstall-hook", "bash"]), mock.patch("sys.stdout", io.StringIO()):
                    ainote_mod.main()
                with open(bashrc, "r", encoding="utf-8") as f:
                    bash_after = f.read()
                self.assertNotIn(ainote_mod.SHELL_HOOK_START, bash_after)
                self.assertIn('export PATH="$HOME/.local/bin:$PATH"', bash_after)

                # Zsh respects ZDOTDIR
                zshrc = os.path.join(zdot, ".zshrc")
                with mock.patch("sys.argv", ["ainote", "--install-hook", "zsh"]), mock.patch("sys.stdout", io.StringIO()):
                    ainote_mod.main()
                with open(zshrc, "r", encoding="utf-8") as f:
                    zsh_txt = f.read()
                self.assertIn("[[ -o interactive ]]", zsh_txt)
                self.assertIn("ainote --events --quiet", zsh_txt)

                with mock.patch("sys.argv", ["ainote", "--uninstall-hook", "zsh"]), mock.patch("sys.stdout", io.StringIO()):
                    ainote_mod.main()
                with open(zshrc, "r", encoding="utf-8") as f:
                    self.assertEqual(f.read(), "")

                # Unsupported shell exits 2
                with mock.patch("sys.argv", ["ainote", "--shell-init", "csh"]), mock.patch("sys.stderr", io.StringIO()):
                    with self.assertRaises(SystemExit) as cm:
                        ainote_mod.main()
                    self.assertEqual(cm.exception.code, 2)

    def test_ainote_resources_frontmatter_sqlite_and_ai_tag_parsing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            db_path = os.path.join(tmp, "index.sqlite")
            os.makedirs(vault)

            fake_cls = {
                "text": "Taking an advanced Rust course on weekends",
                "primary_tag": "learning",
                "group": "learning",
                "group_conf": 0.91,
                "folder": "learning",
                "tags": [
                    {"tag": "learning", "score": 0.91},
                    {"tag": "code", "score": 0.78},
                    {"tag": "career", "score": 0.52},
                ],
                "uses_resources": [
                    {"resource": "time", "score": 0.89},
                    {"resource": "focus", "score": 0.74},
                ],
                "grows_resources": [
                    {"resource": "skills", "score": 0.93},
                    {"resource": "knowledge", "score": 0.84},
                ],
                "is_expiring": False,
                "exp_score": 0.1,
                "selected_groups": ["learning", "work"],
                "raw_scores": {"learning": 0.91, "code": 0.78, "career": 0.52},
            }

            out = io.StringIO()
            with (
                mock.patch.object(ainote_mod.local_ai_kb, "CACHE_DB", db_path),
                mock.patch.object(ai_mod.local_ai_kb, "CACHE_DB", db_path),
                mock.patch(
                    "sys.argv",
                    [
                        "ainote",
                        "--yes",
                        "-d",
                        vault,
                        "--uses",
                        "money",
                        "--grows",
                        "career",
                        "Taking an advanced Rust course on weekends",
                    ],
                ),
                mock.patch("sys.stdout", out),
                mock.patch.object(ainote_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:1", [])),
                mock.patch.object(ainote_mod.local_ai_kb, "pick_decision_model", return_value=("laya", None)),
                mock.patch.object(
                    ainote_mod.local_ai_kb,
                    "load_tag_taxonomy",
                    return_value=({"learning": "l", "work": "w"}, {"learning": "l", "code": "c", "career": "k"}, {"learning": "learning", "code": "work", "career": "work"}, "h"),
                ),
                mock.patch.object(ainote_mod, "classify_clause_laya", return_value=fake_cls),
            ):
                ainote_mod.main()

                note_files = []
                for root, _, files in os.walk(vault):
                    for fn in files:
                        if fn.endswith(".md"):
                            note_files.append(os.path.join(root, fn))
                self.assertEqual(len(note_files), 1)
                with open(note_files[0], "r", encoding="utf-8") as f:
                    raw_note = f.read()

                meta, _ = ainote_mod.local_ai_kb.parse_frontmatter(raw_note)
                self.assertEqual(meta["uses_resources"], ["time", "focus", "money"])
                self.assertEqual(meta["grows_resources"], ["skills", "knowledge", "career"])
                fm_tags = ainote_mod.local_ai_kb.extract_frontmatter_tags(raw_note)
                for expected_t in ("learning", "code", "career", "uses:time", "uses:focus", "uses:money", "grows:skills", "grows:knowledge", "grows:career"):
                    self.assertIn(expected_t, fm_tags)

                # SQLite stores prefixed resource tags too
                conn = ainote_mod.local_ai_kb.open_index_db(readonly=True)
                row = conn.execute("SELECT tags_json FROM file_tags WHERE path = ?", (note_files[0],)).fetchone()
                conn.close()
                self.assertIsNotNone(row)
                stored_tags = {t["tag"] for t in json.loads(row[0])}
                self.assertIn("uses:time", stored_tags)
                self.assertIn("grows:skills", stored_tags)

                # ai --tag recognizes uses:X and grows:Y
                parsed_ai = ai_mod.parse_args(["--tag", "uses:money", "what", "costs", "money?"])
                self.assertEqual(parsed_ai["tags"], ["uses:money"])
                parsed_ai_csv = ai_mod.parse_args(["--tag", "uses:time,grows:skills", "what", "projects?"])
                self.assertEqual(parsed_ai_csv["tags"], ["uses:time", "grows:skills"])

    def test_diary_mode_create_append_and_interactive_prompts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            db_path = os.path.join(tmp, "index.sqlite")
            os.makedirs(vault)
            ref = date(2026, 12, 26)

            fake_cls = {
                "text": "Built diary helper and went for a run.",
                "primary_tag": "code",
                "group": "work",
                "group_conf": 0.88,
                "folder": "work",
                "tags": [{"tag": "code", "score": 0.88}],
                "uses_resources": [{"resource": "time", "score": 0.85}, {"resource": "energy", "score": 0.72}],
                "grows_resources": [{"resource": "skills", "score": 0.90}, {"resource": "health", "score": 0.82}],
                "is_expiring": False,
                "exp_score": 0.1,
                "selected_groups": ["work"],
                "raw_scores": {"code": 0.88},
            }

            with (
                mock.patch.object(ainote_mod.local_ai_kb, "CACHE_DB", db_path),
                mock.patch.object(ainote_mod.local_ai_kb, "ensure_server", return_value=("http://127.0.0.1:1", [])),
                mock.patch.object(ainote_mod.local_ai_kb, "pick_decision_model", return_value=("laya", None)),
                mock.patch.object(
                    ainote_mod.local_ai_kb,
                    "load_tag_taxonomy",
                    return_value=({"work": "w"}, {"code": "c"}, {"code": "work"}, "h"),
                ),
                mock.patch.object(ainote_mod, "classify_clause_laya", return_value=fake_cls),
            ):
                opts1 = ainote_mod.parse_args(["--diary", "-d", vault, "Built diary helper and went for a run."])
                out1 = io.StringIO()
                with mock.patch("sys.stdout", out1):
                    ainote_mod.run_diary_mode(opts1, today=ref)

                diary_abs = os.path.join(vault, "diary", "2026-12-26.md")
                self.assertTrue(os.path.isfile(diary_abs))
                self.assertTrue(ainote_mod.has_diary_entry_today(vault, today=ref))
                with open(diary_abs, "r", encoding="utf-8") as f:
                    raw1 = f.read()
                meta1, _ = ainote_mod.local_ai_kb.parse_frontmatter(raw1)
                self.assertIn("diary", ainote_mod.local_ai_kb.extract_frontmatter_tags(raw1))
                self.assertEqual(meta1["uses_resources"], ["time", "energy"])
                self.assertEqual(meta1["grows_resources"], ["skills", "health"])

                # Second diary entry appends under ### HH:MM and merges extra resources
                opts2 = ainote_mod.parse_args(["--diary", "-d", vault, "--uses", "money", "Evening coffee with Alex."])
                out2 = io.StringIO()
                with mock.patch("sys.stdout", out2):
                    ainote_mod.run_diary_mode(opts2, today=ref)
                with open(diary_abs, "r", encoding="utf-8") as f:
                    raw2 = f.read()
                self.assertIn("Evening coffee with Alex.", raw2)
                meta2, _ = ainote_mod.local_ai_kb.parse_frontmatter(raw2)
                self.assertIn("money", meta2["uses_resources"])

            # Interactive prompt helper formats non-empty lines and skips empty ones
            with (
                mock.patch("builtins.input", side_effect=["Shipped v2", "", "Learned Rust", ""]),
                mock.patch("sys.stderr", new_callable=io.StringIO),
            ):
                prompted = ainote_mod.prompt_diary_entry(ref)
            self.assertIn("- **Thoughts:** Shipped v2", prompted)
            self.assertIn("- **Resources Grown:** Learned Rust", prompted)
            self.assertNotIn("Follow-ups", prompted)

    def test_diary_notify_timer_and_review_nudges(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            state_file = os.path.join(tmp, "ainote_state.json")
            xdg_cfg = os.path.join(tmp, "xdg_cfg")
            os.makedirs(os.path.join(vault, "notes"))
            ref = date(2026, 12, 26)

            for idx in range(5):
                with open(os.path.join(vault, "notes", f"Note {idx}.md"), "w", encoding="utf-8") as f:
                    f.write(f"---\ntitle: Note {idx}\ntags: [notes]\n---\n\nBody {idx}.\n")

            env_patch = {"AINOTE_STATE_FILE": state_file, "XDG_CONFIG_HOME": xdg_cfg, "HOME": tmp}
            daytime = datetime(2026, 12, 26, 14, 0)
            evening = datetime(2026, 12, 26, 20, 30)
            late = datetime(2026, 12, 26, 21, 35)
            with mock.patch.dict(os.environ, env_patch, clear=False):
                # Before default 20:00: no [DIARY] nudge and no desktop notification
                out_day = io.StringIO()
                with mock.patch("sys.stdout", out_day):
                    ainote_mod.run_events_mode(ainote_mod.parse_args(["--events", "-d", vault]), today=ref, now=daytime)
                self.assertNotIn("[DIARY]", out_day.getvalue())
                self.assertIn("[REVIEW DUE]", out_day.getvalue())
                with mock.patch.object(ainote_mod, "send_desktop_notification", return_value="notify-send") as m_day:
                    self.assertFalse(
                        ainote_mod.run_notify_diary_mode(ainote_mod.parse_args(["--notify-diary", "-d", vault]), today=ref, now=daytime)
                    )
                self.assertEqual(m_day.call_count, 0)

                # After 20:00: --events --quiet asks ONCE per day, then stays quiet on second open
                out_q1 = io.StringIO()
                with mock.patch("sys.stdout", out_q1):
                    ainote_mod.run_events_mode(
                        ainote_mod.parse_args(["--events", "--quiet", "--no-review-nudge", "-d", vault]),
                        today=ref,
                        now=evening,
                    )
                self.assertIn("[DIARY]", out_q1.getvalue())
                out_q2 = io.StringIO()
                with mock.patch("sys.stdout", out_q2):
                    ainote_mod.run_events_mode(
                        ainote_mod.parse_args(["--events", "--quiet", "--no-review-nudge", "-d", vault]),
                        today=ref,
                        now=evening,
                    )
                self.assertEqual(out_q2.getvalue(), "")

                # --diary-config 21:30 moves threshold; --diary-config off disables completely
                with mock.patch("sys.stdout", io.StringIO()):
                    ainote_mod.run_diary_config_mode(ainote_mod.parse_args(["--diary-config", "21:30"]))
                out_2030 = io.StringIO()
                with mock.patch("sys.stdout", out_2030):
                    ainote_mod.run_events_mode(ainote_mod.parse_args(["--events", "-d", vault]), today=ref, now=evening)
                self.assertNotIn("[DIARY]", out_2030.getvalue())
                out_2135 = io.StringIO()
                with mock.patch("sys.stdout", out_2135):
                    ainote_mod.run_events_mode(ainote_mod.parse_args(["--events", "-d", vault]), today=ref, now=late)
                self.assertIn("[DIARY]", out_2135.getvalue())

                with mock.patch("sys.stdout", io.StringIO()):
                    ainote_mod.run_diary_config_mode(ainote_mod.parse_args(["--diary-config", "off"]))
                out_off = io.StringIO()
                with mock.patch("sys.stdout", out_off):
                    ainote_mod.run_events_mode(ainote_mod.parse_args(["--events", "-d", vault]), today=ref, now=late)
                self.assertNotIn("[DIARY]", out_off.getvalue())
                with mock.patch.object(ainote_mod, "send_desktop_notification", return_value="notify-send") as m_off:
                    self.assertFalse(
                        ainote_mod.run_notify_diary_mode(ainote_mod.parse_args(["--notify-diary", "-d", vault]), today=ref, now=late)
                    )
                self.assertEqual(m_off.call_count, 0)

                # Re-enable with default/saved time
                with mock.patch("sys.stdout", io.StringIO()):
                    ainote_mod.run_diary_config_mode(ainote_mod.parse_args(["--diary-config", "20:00"]))

                # --notify-diary notifies once after 20:00, then deduplicates same day unless --force
                with mock.patch.object(ainote_mod, "send_desktop_notification", return_value="notify-send") as m_notif:
                    sent1 = ainote_mod.run_notify_diary_mode(ainote_mod.parse_args(["--notify-diary", "-d", vault]), today=ref, now=evening)
                    sent2 = ainote_mod.run_notify_diary_mode(ainote_mod.parse_args(["--notify-diary", "-d", vault]), today=ref, now=evening)
                    sent3 = ainote_mod.run_notify_diary_mode(ainote_mod.parse_args(["--notify-diary", "--force", "-d", vault]), today=ref, now=daytime)
                self.assertTrue(sent1)
                self.assertFalse(sent2)
                self.assertTrue(sent3)
                self.assertEqual(m_notif.call_count, 2)

                # Once today's diary exists, --notify-diary skips and --events drops [DIARY]
                os.makedirs(os.path.join(vault, "diary"), exist_ok=True)
                with open(os.path.join(vault, "diary", "2026-12-26.md"), "w", encoding="utf-8") as f:
                    f.write("---\ntitle: Diary 2026-12-26\n---\n\nGood day.\n")
                with mock.patch.object(ainote_mod, "send_desktop_notification", return_value="notify-send") as m_notif2:
                    self.assertFalse(ainote_mod.run_notify_diary_mode(ainote_mod.parse_args(["--notify-diary", "-d", vault]), today=ref, now=evening))
                self.assertEqual(m_notif2.call_count, 0)

                # --review --print-prompt outputs structured gardening brief
                out_pr = io.StringIO()
                with mock.patch("sys.stdout", out_pr):
                    ainote_mod.run_review_mode(ainote_mod.parse_args(["--review", "--print-prompt", "-d", vault]), today=ref)
                self.assertIn("Current vault inventory:", out_pr.getvalue())
                self.assertIn("notes/Note 0.md", out_pr.getvalue())
                self.assertIn("ainote --delete", out_pr.getvalue())

                # --review --agent agy invokes agy and records last_review_date, clearing [REVIEW DUE]
                fake_run = mock.Mock(returncode=0)
                with (
                    mock.patch.object(ainote_mod.shutil, "which", side_effect=lambda name: "/usr/local/bin/agy" if name == "agy" else None),
                    mock.patch.object(ainote_mod.subprocess, "run", return_value=fake_run) as m_run,
                    mock.patch("sys.stderr", new_callable=io.StringIO),
                ):
                    ainote_mod.run_review_mode(ainote_mod.parse_args(["--review", "--agent", "agy", "-d", vault]), today=ref)
                launched_cmd = m_run.call_args[0][0]
                self.assertEqual(launched_cmd[:4], ["/usr/local/bin/agy", "--add-dir", vault, "--prompt-interactive"])

                out_ev2 = io.StringIO()
                with mock.patch("sys.stdout", out_ev2):
                    ainote_mod.run_events_mode(ainote_mod.parse_args(["--events", "--quiet", "-d", vault]), today=ref)
                self.assertEqual(out_ev2.getvalue(), "")

                # --install-diary-timer / --uninstall-diary-timer write and remove systemd units
                with (
                    mock.patch.object(ainote_mod.shutil, "which", side_effect=lambda name: f"/usr/bin/{name}" if name in ("systemctl", "ainote") else None),
                    mock.patch.object(ainote_mod.subprocess, "run", return_value=mock.Mock(returncode=0)),
                    mock.patch("sys.stdout", new_callable=io.StringIO),
                ):
                    ainote_mod.run_install_diary_timer_mode(ainote_mod.parse_args(["--install-diary-timer", "19:30"]))
                    timer_path = os.path.join(xdg_cfg, "systemd", "user", "ainote-diary.timer")
                    service_path = os.path.join(xdg_cfg, "systemd", "user", "ainote-diary.service")
                    self.assertTrue(os.path.isfile(timer_path))
                    self.assertTrue(os.path.isfile(service_path))
                    with open(timer_path, "r", encoding="utf-8") as f:
                        self.assertIn("OnCalendar=*-*-* 19:30:00", f.read())

                    ainote_mod.run_uninstall_diary_timer_mode(ainote_mod.parse_args(["--uninstall-diary-timer"]))
                    self.assertFalse(os.path.exists(timer_path))
                    self.assertFalse(os.path.exists(service_path))

                # Invalid timer HH:MM exits 2
                with mock.patch("sys.stderr", new_callable=io.StringIO):
                    with self.assertRaises(SystemExit) as cm:
                        ainote_mod.parse_args(["--install-diary-timer", "25:00"])
                    self.assertEqual(cm.exception.code, 2)

    def test_learn_quiz_parser_stripper_and_mcq_grading(self) -> None:
        lesson_md = (
            "---\n"
            "title: Rust Ownership\n"
            "---\n\n"
            "# Rust Ownership\n\n"
            "Each value in Rust has a single owner.\n\n"
            "## Quiz\n\n"
            "1. How many owners can a value have at one time?\n"
            "   - [ ] Unlimited\n"
            "   - [x] Exactly one\n"
            "   - [ ] Two\n"
            "   > Explanation: Ownership enforces a single owner.\n\n"
            "2. What keyword makes a binding mutable?\n"
            "   > Answer: mut\n"
            "   > Explanation: Use `let mut x = 1;`.\n\n"
            "## Further Reading\n"
            "The Rust Book chapter 4.\n"
        )
        stripped = ainote_mod.strip_quiz_section(lesson_md)
        self.assertIn("Each value in Rust has a single owner.", stripped)
        self.assertNotIn("Exactly one", stripped)
        self.assertNotIn("## Quiz", stripped)
        self.assertIn("## Further Reading", stripped)

        qs = ainote_mod.parse_lesson_quiz(lesson_md)
        self.assertEqual(len(qs), 2)
        self.assertEqual(qs[0]["type"], "mcq")
        self.assertEqual(qs[0]["correct_indices"], [1])
        self.assertEqual(qs[1]["type"], "short")
        self.assertEqual(qs[1]["answer"], "mut")

        self.assertTrue(ainote_mod.grade_mcq_input("b", 3, [1]))
        self.assertTrue(ainote_mod.grade_mcq_input("2", 3, [1]))
        self.assertFalse(ainote_mod.grade_mcq_input("a", 3, [1]))
        self.assertTrue(ainote_mod.grade_mcq_input("a, c", 3, [0, 2]))
        self.assertTrue(ainote_mod.grade_mcq_input("1,3", 3, [0, 2]))

        rendered = ainote_mod.render_quiz_markdown(qs)
        self.assertEqual(len(ainote_mod.parse_lesson_quiz(rendered)), 2)

    def test_learn_mode_gating_progression_viewer_and_events_nudge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            learn_dir = os.path.join(vault, "learn")
            state_file = os.path.join(tmp, "ainote_state.json")
            os.makedirs(learn_dir)
            ref = date(2026, 12, 26)

            l1 = os.path.join(learn_dir, "01-ownership.md")
            l2 = os.path.join(learn_dir, "02-borrowing.md")
            l10 = os.path.join(learn_dir, "10-lifetimes.pdf")

            with open(l1, "w", encoding="utf-8") as f:
                f.write(
                    "# Ownership\n\nSingle owner rule.\n\n## Quiz\n"
                    "1. Owners per value?\n   - [x] One\n   - [ ] Many\n"
                    "2. Keyword for mutable?\n   > Answer: mut\n"
                )
            with open(l2, "w", encoding="utf-8") as f:
                f.write("# Borrowing\n\nReferences borrow values without taking ownership.\n")
            with open(l10, "wb") as f:
                f.write(b"%PDF-1.7\n")

            # Natural sort puts 01, 02 before 10
            lessons = ainote_mod.scan_learn_lessons(learn_dir, vault_dir=vault)
            self.assertEqual([ls["rel_path"] for ls in lessons], ["01-ownership.md", "02-borrowing.md", "10-lifetimes.pdf"])

            with mock.patch.dict(
                os.environ,
                {"AINOTE_STATE_FILE": state_file, "AILEARN_DB": os.path.join(tmp, "ailearn.sqlite")},
                clear=False,
            ):
                # --learn --list shows NEXT and LOCKED
                out_list = io.StringIO()
                with mock.patch("sys.stdout", out_list):
                    ainote_mod.run_learn_mode(ainote_mod.parse_args(["--learn", "--list", "-d", vault]), today=ref)
                self.assertIn("[NEXT]", out_list.getvalue())
                self.assertIn("[LOCKED]", out_list.getvalue())

                # Jumping ahead to locked lesson 2 exits 1
                err_lock = io.StringIO()
                with mock.patch("sys.stderr", err_lock):
                    with self.assertRaises(SystemExit) as cm:
                        ainote_mod.run_learn_mode(
                            ainote_mod.parse_args(["--learn", "02-borrowing.md", "-d", vault]),
                            today=ref,
                        )
                    self.assertEqual(cm.exception.code, 1)
                self.assertIn("Locked:", err_lock.getvalue())

                # Failing quiz on lesson 1 keeps lesson 2 locked
                with (
                    mock.patch.object(ainote_mod, "open_lesson_in_viewer", return_value="glow"),
                    mock.patch("builtins.input", side_effect=["y", "b", "wrong", "n", "q"]),
                    mock.patch("sys.stdout", new_callable=io.StringIO),
                    mock.patch("sys.stderr", new_callable=io.StringIO),
                ):
                    ainote_mod.run_learn_mode(ainote_mod.parse_args(["--learn", "-d", vault]), today=ref)
                self.assertEqual(ainote_mod.get_learn_progress(ainote_mod.load_ainote_state(), learn_dir), {})

                # Passing quiz on lesson 1 unlocks lesson 2 and updates --events [LEARN] nudge
                out_pass = io.StringIO()
                with (
                    mock.patch.object(ainote_mod, "open_lesson_in_viewer", return_value="glow"),
                    mock.patch("builtins.input", side_effect=["y", "a", "mut", "n"]),
                    mock.patch("sys.stdout", out_pass),
                    mock.patch("sys.stderr", new_callable=io.StringIO),
                ):
                    ainote_mod.run_learn_mode(ainote_mod.parse_args(["--learn", "-d", vault]), today=ref)
                self.assertIn("PASSED: 2/2 (100%)", out_pass.getvalue())
                self.assertIn("Unlocked next lesson: [2] 02-borrowing.md", out_pass.getvalue())

                out_ev = io.StringIO()
                with mock.patch("sys.stdout", out_ev):
                    ainote_mod.run_events_mode(
                        ainote_mod.parse_args(["--events", "--no-diary-nudge", "--no-review-nudge", "-d", vault]),
                        today=ref,
                    )
                self.assertIn("[LEARN] Next lesson: [2] learn/02-borrowing.md (1/3 done)", out_ev.getvalue())

                # Lesson 2 has no ## Quiz -> auto-generates via LLM and saves with --write
                gen_qs = [
                    {
                        "type": "mcq",
                        "prompt": "Does borrowing transfer ownership?",
                        "options": ["Yes", "No"],
                        "correct_indices": [1],
                        "answer": "",
                        "explanation": "Borrowing only lends a reference.",
                    }
                ]
                with (
                    mock.patch.object(ainote_mod, "generate_quiz_with_llm", return_value=gen_qs),
                    mock.patch("builtins.input", side_effect=["b", "n"]),
                    mock.patch("sys.stdout", new_callable=io.StringIO),
                    mock.patch("sys.stderr", new_callable=io.StringIO),
                ):
                    ainote_mod.run_learn_mode(
                        ainote_mod.parse_args(["--learn", "--quiz-only", "--write", "-d", vault]),
                        today=ref,
                    )
                with open(l2, "r", encoding="utf-8") as f:
                    self.assertIn("## Quiz", f.read())

                # Viewer dispatch: auto uses glow for .md and tdf for .pdf; --viewer tdf converts .md to pdf
                with (
                    mock.patch.object(ainote_mod.local_ai_kb.shutil, "which", side_effect=lambda x: f"/usr/bin/{x}" if x in ("glow", "tdf", "pandoc", "groff") else None),
                    mock.patch.object(ainote_mod.local_ai_kb.subprocess, "run", return_value=mock.Mock(returncode=0)) as m_sub,
                    mock.patch.object(ainote_mod.local_ai_kb, "convert_md_to_pdf", return_value=True),
                ):
                    self.assertEqual(ainote_mod.open_lesson_in_viewer(lessons[0], viewer="auto"), "glow")
                    self.assertEqual(ainote_mod.open_lesson_in_viewer(lessons[2], viewer="auto"), "tdf")
                    self.assertEqual(ainote_mod.open_lesson_in_viewer(lessons[0], viewer="tdf"), "tdf")
                    self.assertGreaterEqual(m_sub.call_count, 3)

                # --learn --reset clears progress
                with mock.patch("sys.stdout", new_callable=io.StringIO):
                    ainote_mod.run_learn_mode(ainote_mod.parse_args(["--learn", "--reset", "-d", vault]), today=ref)
                self.assertEqual(ainote_mod.get_learn_progress(ainote_mod.load_ainote_state(), learn_dir), {})

    def test_review_events_and_prune_exclude_learning_materials(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            state_file = os.path.join(tmp, "ainote_state.json")
            os.makedirs(os.path.join(vault, "thoughts"))
            os.makedirs(os.path.join(vault, "learn", "00-starter", "lessons"))
            os.makedirs(os.path.join(vault, "learn", "ai-engineering"))
            os.makedirs(os.path.join(vault, "custom-study"))
            ref = date(2026, 12, 28)

            # 2 personal notes (below REVIEW_MIN_NOTES=5)
            with open(os.path.join(vault, "thoughts", "Idea.md"), "w", encoding="utf-8") as f:
                f.write("---\ntitle: Idea\ntags: [notes]\n---\n\nPersonal thought.\n")
            with open(os.path.join(vault, "thoughts", "Old Event.md"), "w", encoding="utf-8") as f:
                f.write("---\ntitle: Old Event\ntags: [notes]\ndelete_after: 2026-12-20\n---\n\nPast event.\n")

            # 6 learning materials under learn/ (would exceed REVIEW_MIN_NOTES if counted)
            for idx in range(1, 5):
                with open(os.path.join(vault, "learn", "00-starter", "lessons", f"0{idx}-lesson.md"), "w", encoding="utf-8") as f:
                    f.write(f"# Lesson {idx}\n\nStarter lesson body.\n")
            with open(os.path.join(vault, "learn", "00-starter", "sources.md"), "w", encoding="utf-8") as f:
                f.write("# Sources\n\n- Reference.\n")
            with open(os.path.join(vault, "learn", "ai-engineering", "01-evals.md"), "w", encoding="utf-8") as f:
                f.write("---\ntitle: Evals\ntags: [learning]\ndelete_after: 2026-12-01\nexpires: 2026-12-01\n---\n\nEval guide.\n")
            with open(os.path.join(vault, "custom-study", "01-topic.md"), "w", encoding="utf-8") as f:
                f.write("# Custom Study\n\nTopic material.\n")

            with mock.patch.dict(os.environ, {"AINOTE_STATE_FILE": state_file}, clear=False):
                # 1. --review --print-prompt excludes learn/ from inventory & adds explicit exclusion rule
                out_pr = io.StringIO()
                with mock.patch("sys.stdout", out_pr):
                    ainote_mod.run_review_mode(ainote_mod.parse_args(["--review", "--print-prompt", "-d", vault]), today=ref)
                prompt = out_pr.getvalue()
                self.assertIn("thoughts/Idea.md", prompt)
                self.assertIn("Total notes in scope: 3 (excluded learning materials: `learn/`)", prompt)
                self.assertIn("Exclude learning materials (`learn/`)", prompt)
                self.assertNotIn("learn/00-starter/lessons/01-lesson.md", prompt)
                self.assertNotIn("learn/00-starter/sources.md", prompt)
                self.assertNotIn("learn/ai-engineering/01-evals.md", prompt)

                # 2. --review --agent agy passes the filtered prompt excluding learn/
                fake_run = mock.Mock(returncode=0)
                err_agy = io.StringIO()
                with (
                    mock.patch.object(ainote_mod.shutil, "which", side_effect=lambda name: "/usr/local/bin/agy" if name == "agy" else None),
                    mock.patch.object(ainote_mod.subprocess, "run", return_value=fake_run) as m_run,
                    mock.patch("sys.stderr", err_agy),
                ):
                    ainote_mod.run_review_mode(ainote_mod.parse_args(["--review", "--agent", "agy", "-d", vault]), today=ref)
                launched_prompt = m_run.call_args[0][0][-1]
                self.assertNotIn("learn/ai-engineering/01-evals.md", launched_prompt)
                self.assertIn("Exclude learning materials (`learn/`)", launched_prompt)
                self.assertIn("(excluding learn/)", err_agy.getvalue())

                # 3. Custom --learn-dir inside vault excludes that directory instead
                out_custom = io.StringIO()
                with mock.patch("sys.stdout", out_custom):
                    ainote_mod.run_review_mode(
                        ainote_mod.parse_args(["--review", "--print-prompt", "-d", vault, "--learn-dir", os.path.join(vault, "custom-study")]),
                        today=ref,
                    )
                self.assertNotIn("custom-study/01-topic.md", out_custom.getvalue())
                self.assertIn("Exclude learning materials (`custom-study/`)", out_custom.getvalue())

                # 4. --events does not prune learn/ or count learn/ toward [REVIEW DUE], while still showing [LEARN]
                os.remove(state_file)
                out_ev = io.StringIO()
                with mock.patch("sys.stdout", out_ev):
                    ainote_mod.run_events_mode(
                        ainote_mod.parse_args(["--events", "--no-diary-nudge", "-d", vault]),
                        today=ref,
                    )
                ev_txt = out_ev.getvalue()
                self.assertIn("thoughts/Old Event.md", ev_txt)
                self.assertNotIn("learn/ai-engineering/01-evals.md", ev_txt)
                self.assertNotIn("[REVIEW DUE]", ev_txt)
                self.assertIn("[LEARN]", ev_txt)
                self.assertTrue(os.path.isfile(os.path.join(vault, "learn", "ai-engineering", "01-evals.md")))
                self.assertFalse(os.path.exists(os.path.join(vault, "thoughts", "Old Event.md")))

                # 5. --check-expiry --fast ignores learn/ files
                out_exp = io.StringIO()
                with mock.patch("sys.stdout", out_exp):
                    ainote_mod.run_check_expiry_mode(ainote_mod.parse_args(["--check-expiry", "--fast", "-d", vault]))
                self.assertNotIn("learn/ai-engineering/01-evals.md", out_exp.getvalue())

                # 6. Vault containing ONLY learn/ notes reports empty scope and does not launch agy
                learn_only_vault = os.path.join(tmp, "learn_only")
                os.makedirs(os.path.join(learn_only_vault, "learn", "rust"))
                with open(os.path.join(learn_only_vault, "learn", "rust", "01-basics.md"), "w", encoding="utf-8") as f:
                    f.write("# Basics\n\nRust.\n")
                out_empty = io.StringIO()
                with (
                    mock.patch("sys.stdout", out_empty),
                    mock.patch.object(ainote_mod.subprocess, "run") as m_no_run,
                ):
                    ainote_mod.run_review_mode(ainote_mod.parse_args(["--review", "--agent", "agy", "-d", learn_only_vault]), today=ref)
                self.assertIn("No Markdown notes found", out_empty.getvalue())
                self.assertIn("excluding learn/", out_empty.getvalue())
                self.assertEqual(m_no_run.call_count, 0)

    def test_ailearn_topics_browser_and_id_or_topic_sessions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            state_file = os.path.join(tmp, "ainote_state.json")
            os.makedirs(os.path.join(vault, "learn", "rust"))
            os.makedirs(os.path.join(vault, "learn", "systems"))

            with open(os.path.join(vault, "learn", "rust", "01-ownership.md"), "w", encoding="utf-8") as f:
                f.write("# Rust Ownership\n\nOne owner.\n\n## Quiz\n1. Owners?\n   - [x] One\n   - [ ] Many\n")
            with open(os.path.join(vault, "learn", "rust", "02-borrowing.md"), "w", encoding="utf-8") as f:
                f.write("# Borrowing\n\nBorrow refs.\n\n## Quiz\n1. Transfers ownership?\n   - [ ] Yes\n   - [x] No\n")
            with open(os.path.join(vault, "learn", "systems", "01-vm.md"), "w", encoding="utf-8") as f:
                f.write("# Virtual Memory\n\nPage tables map virtual to physical.\n\n## Quiz\n1. Maps virtual to physical?\n   - [x] Page table\n   - [ ] Stack\n")
            with open(os.path.join(vault, "learn", "systems", "02-paging.pdf"), "wb") as f:
                f.write(b"%PDF-1.7\n")

            with mock.patch.dict(
                os.environ,
                {"AINOTE_STATE_FILE": state_file, "AILEARN_DB": os.path.join(tmp, "ailearn.sqlite")},
                clear=False,
            ):
                # Bare `ailearn` lists both topics with numbered IDs [1]-[4], per-topic [NEXT]/[LOCKED]
                out_list = io.StringIO()
                with mock.patch("sys.argv", ["ailearn", "-d", vault]), mock.patch("sys.stdout", out_list):
                    ailearn_mod.main()
                txt = out_list.getvalue()
                self.assertIn("Topic: rust (0/2 done)", txt)
                self.assertIn("Topic: systems (0/2 done)", txt)
                self.assertIn("[1]", txt)
                self.assertIn("[3]", txt)
                self.assertIn("[4]", txt)

                # Locked lesson ID 4 in systems is rejected until lesson 3 is passed
                err_lock = io.StringIO()
                with mock.patch("sys.argv", ["ailearn", "-d", vault, "4"]), mock.patch("sys.stderr", err_lock):
                    with self.assertRaises(SystemExit) as cm:
                        ailearn_mod.main()
                    self.assertEqual(cm.exception.code, 1)
                self.assertIn("Locked:", err_lock.getvalue())
                self.assertIn("systems/01-vm.md", err_lock.getvalue())

                # `ailearn rust` opens lesson [1], passes quiz, unlocks [2]
                out_rust = io.StringIO()
                with (
                    mock.patch("sys.argv", ["ailearn", "-d", vault, "rust"]),
                    mock.patch("sys.stdout", out_rust),
                    mock.patch("sys.stderr", new_callable=io.StringIO),
                    mock.patch.object(ailearn_mod.local_ai_kb, "open_lesson_in_viewer", return_value="glow"),
                    mock.patch("builtins.input", side_effect=["y", "a", "n"]),
                ):
                    ailearn_mod.main()
                self.assertIn("PASSED: 1/1 (100%)", out_rust.getvalue())
                self.assertIn("Unlocked next lesson: [2] rust/02-borrowing.md", out_rust.getvalue())

                # `ailearn 3 --viewer tdf` starts systems lesson [3] in tdf viewer and passes
                out_sys = io.StringIO()
                with (
                    mock.patch("sys.argv", ["ailearn", "-d", vault, "--viewer", "tdf", "3"]),
                    mock.patch("sys.stdout", out_sys),
                    mock.patch("sys.stderr", new_callable=io.StringIO),
                    mock.patch.object(ailearn_mod.local_ai_kb, "open_lesson_in_viewer", return_value="tdf") as m_vw,
                    mock.patch("builtins.input", side_effect=["y", "a", "n"]),
                ):
                    ailearn_mod.main()
                self.assertEqual(m_vw.call_args[1]["viewer"], "tdf")
                self.assertIn("Unlocked next lesson: [4] systems/02-paging.pdf", out_sys.getvalue())

                # Tool mode flags still route to CLI tool mode
                is_learn_tool, _, _ = ailearn_mod._should_run_learn_mode(ailearn_mod.parse_args(["--sync"]))
                self.assertFalse(is_learn_tool)
                is_learn_explicit, _, _ = ailearn_mod._should_run_learn_mode(ailearn_mod.parse_args(["--tool", "rust"]))
                self.assertFalse(is_learn_explicit)

    def test_learn_freetext_and_bun_code_tasks_parsing_and_execution(self) -> None:
        lesson_md = (
            "---\n"
            "title: Algorithms & Eval Design\n"
            "---\n\n"
            "# Algorithms & Eval Design\n\n"
            "Use hash maps for O(n) lookup.\n\n"
            "```md\n## Quiz\nNot a real quiz inside a code block\n```\n\n"
            "## Quiz\n\n"
            "### Free-Text: Eval Harness\n"
            "Explain how you calibrate an AI-as-a-Judge.\n"
            "> Type: freetext\n"
            "> Rubric: Mention human SME labels and measuring agreement.\n"
            "> Reference: Label 50-100 real examples with SMEs and measure judge agreement.\n\n"
            "## Challenges\n\n"
            "### Code: Two Sum\n"
            "Return indices of two numbers summing to target.\n\n"
            "```ts starter\n"
            "export function twoSum(nums: number[], target: number): [number, number] {\n"
            "  return [0, 0];\n"
            "}\n"
            "```\n\n"
            "```json open-tests\n"
            '[{"name": "basic", "args": [[2, 7, 11, 15], 9], "expected": [0, 1]}]\n'
            "```\n\n"
            "```ts hidden-tests\n"
            'import { expect, test } from "bun:test";\n'
            'import { twoSum } from "./solution";\n'
            'test("duplicates and negatives", () => {\n'
            "  expect(twoSum([3, 3], 6)).toEqual([0, 1]);\n"
            "  expect(twoSum([-1, -2, -3, -4, -5], -8)).toEqual([2, 4]);\n"
            "});\n"
            "```\n"
        )

        # Study view keeps prose + fenced example, strips both ## Quiz and ## Challenges (and hidden tests!)
        stripped = ailearn_mod.local_ai_kb.strip_quiz_section(lesson_md)
        self.assertIn("Use hash maps for O(n) lookup.", stripped)
        self.assertIn("Not a real quiz inside a code block", stripped)
        self.assertNotIn("Eval Harness", stripped)
        self.assertNotIn("hidden-tests", stripped)
        self.assertNotIn("-1, -2, -3", stripped)

        tasks = ailearn_mod.local_ai_kb.parse_lesson_quiz(lesson_md)
        self.assertEqual(len(tasks), 2)
        self.assertEqual(tasks[0]["type"], "freetext")
        self.assertIn("SME", tasks[0]["rubric"])
        self.assertEqual(tasks[1]["type"], "code")
        self.assertEqual(tasks[1]["entry"], "twoSum")
        self.assertEqual(tasks[1]["open_tests_format"], "json")
        self.assertEqual(tasks[1]["hidden_tests_format"], "bun")

        # Test interactive session with freetext (LLM graded) + coding task (mocked runner -> fail then pass)
        with tempfile.TemporaryDirectory() as tmp:
            work_dir = os.path.join(tmp, "work")
            runner_results = [
                {
                    "passed": False,
                    "open": {"ran": True, "passed": True, "pass_count": 1, "fail_count": 0, "output": "", "timed_out": False},
                    "hidden": {"ran": True, "passed": False, "pass_count": 0, "fail_count": 1, "timed_out": False},
                    "error": "",
                },
                {
                    "passed": True,
                    "open": {"ran": True, "passed": True, "pass_count": 1, "fail_count": 0, "output": "", "timed_out": False},
                    "hidden": {"ran": True, "passed": True, "pass_count": 1, "fail_count": 0, "timed_out": False},
                    "error": "",
                },
            ]
            out_buf = io.StringIO()
            with (
                mock.patch.dict(os.environ, {"AILEARN_WORK_DIR": work_dir}, clear=False),
                mock.patch("sys.stdout", out_buf),
                mock.patch("sys.stderr", new_callable=io.StringIO),
                mock.patch(
                    "builtins.input",
                    side_effect=[
                        "t",
                        "Label 100 examples with SMEs and measure judge agreement.",
                        "END",
                        "t",
                        "export function twoSum() { return [0, 1]; }",
                        "END",
                        "t",
                        "export function twoSum(a: number[], t: number) { return [0, 1]; }",
                        "END",
                    ],
                ),
            ):
                correct, total, passed = ailearn_mod.local_ai_kb.run_interactive_quiz(
                    tasks,
                    "Algorithms & Eval Design",
                    lesson_key="lesson1",
                    bun_runner_fn=lambda code, task: runner_results.pop(0),
                    freetext_grader_fn=lambda q, ans: {"used_llm": True, "passed": True, "score": 92, "feedback": "Solid calibration plan."},
                )
            self.assertEqual((correct, total, passed), (2, 2, True))
            self.assertIn("Passed (92/100)!", out_buf.getvalue())
            self.assertIn("Hidden tests: 0 passed, 1 failed (details hidden)", out_buf.getvalue())
            self.assertIn("All tests passed!", out_buf.getvalue())

        # If bun is installed locally, run real open + hidden tests end-to-end
        if ailearn_mod.shutil.which("bun"):
            cheating_sol = "export function twoSum(nums: number[], target: number): [number, number] { return [0, 1]; }\n"
            res_cheat = ailearn_mod.local_ai_kb.run_bun_code_tests(cheating_sol, tasks[1])
            self.assertFalse(res_cheat["passed"])
            self.assertTrue(res_cheat["open"]["passed"])
            self.assertFalse(res_cheat["hidden"]["passed"])
            self.assertNotIn("output", res_cheat["hidden"])

            good_sol = (
                "export function twoSum(nums: number[], target: number): [number, number] {\n"
                "  const seen = new Map<number, number>();\n"
                "  for (let i = 0; i < nums.length; i++) {\n"
                "    const need = target - nums[i];\n"
                "    if (seen.has(need)) return [seen.get(need)!, i];\n"
                "    seen.set(nums[i], i);\n"
                "  }\n"
                "  return [0, 0];\n"
                "}\n"
            )
            res_good = ailearn_mod.local_ai_kb.run_bun_code_tests(good_sol, tasks[1])
            self.assertTrue(res_good["passed"], res_good)
            self.assertTrue(res_good["open"]["passed"])
            self.assertTrue(res_good["hidden"]["passed"])


if __name__ == "__main__":
    unittest.main()
