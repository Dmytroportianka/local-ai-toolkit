"""Unit tests for bin/* CLI scripts (no LLM server or network required)."""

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


if __name__ == "__main__":
    unittest.main()
