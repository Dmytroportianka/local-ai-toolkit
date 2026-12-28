"""Unit tests for lib/local_ai_kb.py."""

from datetime import date, timedelta
import http.server
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
from unittest import mock

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO_ROOT, "lib"))
import local_ai_kb  # noqa: E402


class TestLoopbackValidation(unittest.TestCase):
    def test_loopback_hosts_accepted(self) -> None:
        for host in ("127.0.0.1", "127.0.1.1", "::1", "[::1]", "localhost", "LOCALHOST"):
            self.assertTrue(local_ai_kb.is_loopback_host(host), host)
            self.assertEqual(local_ai_kb.validate_host(host, allow_remote=False), host)

    def test_non_loopback_hosts_rejected_by_default(self) -> None:
        for host in ("0.0.0.0", "192.168.1.25", "10.0.0.1", "example.com", ""):
            self.assertFalse(local_ai_kb.is_loopback_host(host), host)
            with self.assertRaises(ValueError):
                local_ai_kb.validate_host(host, allow_remote=False)

    def test_remote_host_allowed_with_explicit_override(self) -> None:
        self.assertEqual(
            local_ai_kb.validate_host("192.168.1.25", allow_remote=True),
            "192.168.1.25",
        )

    def test_validate_service_args_rejects_remote_bind(self) -> None:
        with self.assertRaises(ValueError):
            local_ai_kb.validate_service_args(["--host", "0.0.0.0"], allow_remote=False)
        with self.assertRaises(ValueError):
            local_ai_kb.validate_service_args(["--host=192.168.1.5"], allow_remote=False)
        local_ai_kb.validate_service_args(["--host", "127.0.0.1", "--port", "9931"], allow_remote=False)

    def test_read_service_base_url_ipv6_and_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            svc_path = os.path.join(tmp, "service.json")
            orig = local_ai_kb.SERVICE_JSON
            local_ai_kb.SERVICE_JSON = svc_path
            try:
                with open(svc_path, "w", encoding="utf-8") as f:
                    json.dump({"host": "::1", "port": 9931}, f)
                self.assertEqual(local_ai_kb.read_service_base_url(allow_remote=False), "http://[::1]:9931")

                with open(svc_path, "w", encoding="utf-8") as f:
                    json.dump({"host": "10.0.0.5", "port": 9931}, f)
                with self.assertRaises(ValueError):
                    local_ai_kb.read_service_base_url(allow_remote=False)
            finally:
                local_ai_kb.SERVICE_JSON = orig

    def test_validate_service_args_dangling_host_and_env(self) -> None:
        with self.assertRaises(ValueError):
            local_ai_kb.validate_service_args(["--host"], allow_remote=False)
        with mock.patch.dict(os.environ, {"LLAMA_ARG_HOST": "0.0.0.0"}):
            with self.assertRaises(ValueError):
                local_ai_kb.validate_service_args(["--threads", "4"], allow_remote=False)

    def test_urlopen_local_blocks_remote_schemes_proxies_and_redirects(self) -> None:
        for bad_url in (
            "http://192.168.1.10:9931/v1/models",
            "http://example.com/v1/models",
            "https://127.0.0.1:9931/v1/models",
            "file:///etc/passwd",
        ):
            with self.assertRaises(ValueError, msg=bad_url):
                local_ai_kb.urlopen_local(bad_url, allow_remote=False)

        class RedirectOrOkHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/redir":
                    self.send_response(302)
                    self.send_header("Location", "http://example.com/")
                    self.end_headers()
                    return
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"data": []}')

            def log_message(self, format, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), RedirectOrOkHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with mock.patch.dict(os.environ, {"HTTP_PROXY": "http://192.0.2.1:9999"}):
                with local_ai_kb.urlopen_local(f"http://127.0.0.1:{port}/ok", timeout=2.0, allow_remote=False) as resp:
                    self.assertEqual(resp.status, 200)

            with self.assertRaises(urllib.error.HTTPError) as ctx:
                local_ai_kb.urlopen_local(f"http://127.0.0.1:{port}/redir", timeout=2.0, allow_remote=False)
            self.assertEqual(ctx.exception.code, 302)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_ensure_server_prepends_loopback_host_when_omitted(self) -> None:
        calls: list[list[str]] = []

        def fake_run(cmd, **kwargs):
            calls.append(cmd)
            return mock.Mock(stderr="")

        with (
            mock.patch.object(local_ai_kb, "read_service_base_url", return_value="http://127.0.0.1:9931"),
            mock.patch.object(local_ai_kb, "load_server_config", return_value={"llama_service_args": ["--threads", "4"]}),
            mock.patch.object(local_ai_kb, "fetch_models", side_effect=[None, [{"id": "m"}]]),
            mock.patch.object(local_ai_kb.shutil, "which", return_value="/usr/bin/llama"),
            mock.patch.object(local_ai_kb.os.path, "isfile", return_value=True),
            mock.patch.object(local_ai_kb.subprocess, "run", side_effect=fake_run),
            mock.patch.dict(os.environ, {}, clear=False),
        ):
            os.environ.pop("LOCAL_AI_ALLOW_REMOTE", None)
            os.environ.pop("LLAMA_ARG_HOST", None)
            base_url, models = local_ai_kb.ensure_server()

        self.assertEqual(base_url, "http://127.0.0.1:9931")
        self.assertEqual(models, [{"id": "m"}])
        self.assertEqual(calls[0][:5], ["/usr/bin/llama", "service", "start", "--host", "127.0.0.1"])


class TestTaxonomyAndKnowledge(unittest.TestCase):
    def test_load_tag_taxonomy_and_digest_invalidation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tax_path = os.path.join(tmp, "tags.md")
            with open(tax_path, "w", encoding="utf-8") as f:
                f.write(
                    "## Groups\n"
                    "- `identity`: ID docs\n"
                    "- `finance`: Bills\n\n"
                    "## Tags\n"
                    "- `drivers-license` [identity]: driver license\n"
                    "- `invoice` [finance]: utility bill\n"
                )
            groups, tags, tag_groups, d1 = local_ai_kb.load_tag_taxonomy(tax_path)
            self.assertEqual(set(groups), {"identity", "finance"})
            self.assertEqual(set(tags), {"drivers-license", "invoice"})
            self.assertEqual(tag_groups["drivers-license"], "identity")

            with open(tax_path, "a", encoding="utf-8") as f:
                f.write("- `tax` [finance]: tax form\n")
            _, tags2, _, d2 = local_ai_kb.load_tag_taxonomy(tax_path)
            self.assertIn("tax", tags2)
            self.assertNotEqual(d1, d2)

    def test_load_knowledge_skips_readme_and_unrelated_and_boosts_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "tools"), exist_ok=True)
            with open(os.path.join(tmp, "README.md"), "w", encoding="utf-8") as f:
                f.write("# Readme\nsecret_readme_marker mountain\n")
            with open(os.path.join(tmp, "ways.md"), "w", encoding="utf-8") as f:
                f.write("# Ways\n## Artifacts\nPrefer plain Markdown files.\n")
            with open(os.path.join(tmp, "tools", "docker.md"), "w", encoding="utf-8") as f:
                f.write("# docker\n- `docker logs -f api`\n")

            orig_dir = local_ai_kb.KNOWLEDGE_DIR
            local_ai_kb.KNOWLEDGE_DIR = tmp
            try:
                self.assertEqual(local_ai_kb.load_knowledge("what is the tallest mountain"), "")
                dk = local_ai_kb.load_knowledge("docker show logs")
                self.assertIn("docker logs -f api", dk)
                self.assertNotIn("secret_readme_marker", dk)
            finally:
                local_ai_kb.KNOWLEDGE_DIR = orig_dir

    def test_normalize_for_decision(self) -> None:
        raw = "STATE DEPARTMENT OF MOTOR VEHICLES\nCLASS D OPERATOR PERMIT"
        generic = local_ai_kb.normalize_for_decision(raw, filename="scan_0482.pdf")
        self.assertNotIn("scan_0482", generic)
        self.assertIn("State Department of Motor Vehicles.", generic)
        self.assertIn("Class D Operator Permit.", generic)

        named = local_ai_kb.normalize_for_decision("AMOUNT DUE: $50", filename="invoice_2025.pdf")
        self.assertTrue(named.startswith("File: invoice_2025.pdf."))

    def test_detect_cwd_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "src"))
            with open(os.path.join(tmp, "package.json"), "w", encoding="utf-8") as f:
                json.dump({"scripts": {"test": "vitest", "build": "tsc"}}, f)
            with open(os.path.join(tmp, "Makefile"), "w", encoding="utf-8") as f:
                f.write("lint:\n\techo ok\n")
            ctx = local_ai_kb.detect_cwd_context(tmp)
            self.assertIn("src/", ctx)
            self.assertIn("test, build", ctx)
            self.assertIn("Makefile targets: lint", ctx)

    def test_open_index_db_wal_and_cache_invalidation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "index.sqlite")
            orig_db = local_ai_kb.CACHE_DB
            local_ai_kb.CACHE_DB = db_path
            try:
                conn = local_ai_kb.open_index_db(readonly=False)
                mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
                self.assertEqual(mode.lower(), "wal")
                conn.execute(
                    "INSERT INTO files (path, mtime_ns, size, ocr_ver, text, needs_ocr) VALUES (?, ?, ?, ?, ?, ?)",
                    ("/tmp/doc.txt", 100, 50, 0, "hello", 0),
                )
                conn.execute(
                    "INSERT INTO file_tags (path, mtime_ns, size, taxonomy_hash, group_name, group_conf, tags_json) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    ("/tmp/doc.txt", 100, 50, "hash_v1", "notes", 0.9, '[{"tag":"notes","score":0.9}]'),
                )
                conn.commit()
                conn.close()

                ro = local_ai_kb.open_index_db(readonly=True)
                row = ro.execute("SELECT mtime_ns, size, taxonomy_hash FROM file_tags WHERE path = ?", ("/tmp/doc.txt",)).fetchone()
                ro.close()
                self.assertEqual(row, (100, 50, "hash_v1"))
                self.assertNotEqual(row[2], "hash_v2")
            finally:
                local_ai_kb.CACHE_DB = orig_db

    def test_select_multi_tags_filters_weak_cross_group_noise(self) -> None:
        tag_groups = {"ssn": "identity", "profile": "identity", "banking": "finance", "career": "work"}
        # Weak fallback group (finance=0.15 < 0.35) should be filtered out
        picked = local_ai_kb.select_multi_tags(
            {"ssn": 0.96, "profile": 0.85, "banking": 0.84},
            {"identity": 0.83, "finance": 0.15},
            tag_groups,
            primary_threshold=0.55,
            secondary_threshold=0.60,
            max_delta=0.20,
            max_tags=3,
            min_secondary_group_conf=0.35,
        )
        self.assertEqual([p["tag"] for p in picked], ["ssn", "profile"])

        # Genuine cross-group hit (both groups >= 0.35) should be kept
        picked_cross = local_ai_kb.select_multi_tags(
            {"code": 0.88, "career": 0.72},
            {"work": 0.85, "personal": 0.50},
            tag_groups,
            primary_threshold=0.55,
            secondary_threshold=0.60,
            max_delta=0.20,
            max_tags=3,
            min_secondary_group_conf=0.35,
        )
        self.assertEqual([p["tag"] for p in picked_cross], ["code", "career"])

        # Aggressive secondary threshold lower than primary threshold works
        picked_aggr = local_ai_kb.select_multi_tags(
            {"code": 0.78, "learning": 0.44, "career": 0.42, "todo": 0.30},
            {"work": 0.80, "learning": 0.40, "notes": 0.30},
            {"code": "work", "learning": "learning", "career": "work", "todo": "notes"},
            primary_threshold=0.45,
            secondary_threshold=0.40,
            max_delta=0.50,
            max_tags=6,
            min_secondary_group_conf=0.25,
        )
        self.assertEqual([p["tag"] for p in picked_aggr], ["code", "learning", "career"])

    def test_resource_taxonomy_and_classify_resources_laya(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tax_path = os.path.join(tmp, "tags.md")
            with open(tax_path, "w", encoding="utf-8") as f:
                f.write(
                    "## Groups\n- `work`: coding\n\n"
                    "## Tags\n- `code` [work]: scripts\n\n"
                    "## Resources\n"
                    "- `time`: hours and schedule\n"
                    "- `money`: budget and cost\n"
                    "- `skills`: technical craft\n"
                )
            groups, tags, _, _ = local_ai_kb.load_tag_taxonomy(tax_path)
            self.assertEqual(list(groups.keys()), ["work"])
            self.assertEqual(list(tags.keys()), ["code"])

            resources = local_ai_kb.load_resource_taxonomy(tax_path)
            self.assertEqual(list(resources.keys()), ["time", "money", "skills"])

            # Missing file falls back to DEFAULT_RESOURCES
            defaults = local_ai_kb.load_resource_taxonomy(os.path.join(tmp, "missing.md"))
            self.assertIn("time", defaults)
            self.assertIn("skills", defaults)

        # Prefixed resource tags survive normalization
        self.assertEqual(local_ai_kb._normalize_tag("uses:money"), "uses:money")
        self.assertEqual(local_ai_kb._normalize_tag("grows:skills"), "grows:skills")

        fake_responses = [
            {"answers": {"u__time": {"noul": 0.88}, "u__money": {"noul": 0.22}, "u__skills": {"noul": 0.15}}},
            {"answers": {"g__time": {"noul": 0.10}, "g__money": {"noul": 0.55}, "g__skills": {"noul": 0.91}}},
        ]
        with mock.patch.object(local_ai_kb, "call_systemone", side_effect=fake_responses):
            out = local_ai_kb.classify_resources_laya(
                "http://127.0.0.1:1",
                "laya",
                "Building a side project after work.",
                {"time": "hours", "money": "budget", "skills": "craft"},
                uses_threshold=0.50,
                grows_threshold=0.50,
            )
        self.assertEqual([r["resource"] for r in out["uses"]], ["time"])
        self.assertEqual([r["resource"] for r in out["grows"]], ["skills", "money"])

    def test_load_obsidian_notes_surfaces_resources(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "work"))
            with open(os.path.join(tmp, "work", "Kaggle.md"), "w", encoding="utf-8") as f:
                f.write(
                    "---\n"
                    "title: Kaggle\n"
                    'tags: [code, "uses:time", "grows:skills"]\n'
                    "uses_resources: [time, focus]\n"
                    "grows_resources: [skills, career]\n"
                    "---\n\n"
                    "Kaggle ML competition.\n"
                )
            ctx, names = local_ai_kb.load_obsidian_notes("what grows my skills?", vault_dir=tmp)
            self.assertIn("work/Kaggle.md", names)
            self.assertIn("uses: time, focus", ctx)
            self.assertIn("grows: skills, career", ctx)


class TestObsidianHelpers(unittest.TestCase):
    def test_parse_frontmatter_and_tags_and_wikilinks(self) -> None:
        sample = (
            "---\n"
            'title: "Dasbob Keyboard"\n'
            "group: personal\n"
            'tags: [hardware, "dasbob_v2"]\n'
            'summary: "Note: my keyboard is dasbob"\n'
            "---\n\n"
            "# Dasbob Keyboard\n\n"
            "My keyboard type is dasbob.\n\n"
            "```md\n[[NotALink]]\n```\n\n"
            "## Related\n"
            "- [[Switch Setup|My Switches]]\n"
            "- [[Family#Wife]]\n"
        )
        meta, body = local_ai_kb.parse_frontmatter(sample)
        self.assertEqual(meta["title"], "Dasbob Keyboard")
        self.assertEqual(meta["summary"], "Note: my keyboard is dasbob")
        self.assertIn("My keyboard type is dasbob.", body)
        self.assertEqual(local_ai_kb.extract_frontmatter_tags(sample), ["hardware", "dasbob-v2"])
        self.assertEqual(local_ai_kb.extract_wikilinks(sample), ["Switch Setup", "Family"])

        no_fm_meta, no_fm_body = local_ai_kb.parse_frontmatter("plain note")
        self.assertEqual(no_fm_meta, {})
        self.assertEqual(no_fm_body, "plain note")

    def test_load_obsidian_notes_scoring_and_linked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "hardware"))
            os.makedirs(os.path.join(tmp, "personal"))
            with open(os.path.join(tmp, "hardware", "Dasbob Keyboard.md"), "w", encoding="utf-8") as f:
                f.write(
                    "---\n"
                    "title: Dasbob Keyboard\n"
                    "tags: [hardware, keyboard]\n"
                    "as_of: 2026-12-18\n"
                    "updated: 2026-12-18\n"
                    "---\n\n"
                    "My keyboard is dasbob.\n\n"
                    "## Related\n"
                    "- [[Choc Switches]]\n"
                )
            with open(os.path.join(tmp, "hardware", "Choc Switches.md"), "w", encoding="utf-8") as f:
                f.write("---\ntitle: Choc Switches\ntags: [hardware]\n---\n\nLow-profile tactile switches.\n")
            with open(os.path.join(tmp, "personal", "Age.md"), "w", encoding="utf-8") as f:
                f.write(
                    "---\n"
                    "title: Age\n"
                    "tags: [profile]\n"
                    "as_of: 2026-12-18\n"
                    "expires: 2027-12-18\n"
                    "---\n\n"
                    "I am 33 years old.\n"
                )

            ctx, names = local_ai_kb.load_obsidian_notes("what keyboard do I use?", vault_dir=tmp)
            self.assertIn("hardware/Dasbob Keyboard.md", names)
            self.assertIn("hardware/Choc Switches.md", names)
            self.assertIn("as_of: 2026-12-18", ctx)
            self.assertIn("Low-profile tactile switches.", ctx)

            ctx_triv, names_triv = local_ai_kb.load_obsidian_notes("what is the tallest mountain?", vault_dir=tmp)
            self.assertEqual(ctx_triv, "")
            self.assertEqual(names_triv, [])

    def test_word_boundary_and_bold_key_obsidian_matching(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "work"))
            os.makedirs(os.path.join(tmp, "personal"))
            with open(os.path.join(tmp, "work", "Career.md"), "w", encoding="utf-8") as f:
                f.write("---\ntitle: Career\ntags: [career]\n---\n\nReliable engineering career.\n")
            with open(os.path.join(tmp, "personal", "Vehicles.md"), "w", encoding="utf-8") as f:
                f.write(
                    "---\ntitle: Vehicles\ntags: [vehicle]\n---\n\n"
                    "- **Cars:** Honda CR-V\n"
                    "- **Phone:** 555-0100\n"
                )

            _, car_names = local_ai_kb.load_obsidian_notes("what cars do I have?", vault_dir=tmp)
            self.assertIn("personal/Vehicles.md", car_names)
            self.assertNotIn("work/Career.md", car_names)

            _, phone_names = local_ai_kb.load_obsidian_notes("what is my phone number?", vault_dir=tmp)
            self.assertIn("personal/Vehicles.md", phone_names)

    def test_parse_date_spec_and_extract_until_date(self) -> None:
        ref = date(2026, 12, 26)  # Saturday
        self.assertEqual(local_ai_kb.parse_date_spec("2027-01-15", today=ref), date(2027, 1, 15))
        self.assertEqual(local_ai_kb.parse_date_spec("2027/01/15", today=ref), date(2027, 1, 15))
        self.assertEqual(local_ai_kb.parse_date_spec("today", today=ref), date(2026, 12, 26))
        self.assertEqual(local_ai_kb.parse_date_spec("tomorrow", today=ref), date(2026, 12, 27))
        self.assertEqual(local_ai_kb.parse_date_spec("7d", today=ref), date(2027, 1, 2))
        self.assertEqual(local_ai_kb.parse_date_spec("+3 days", today=ref), date(2026, 12, 29))
        self.assertEqual(local_ai_kb.parse_date_spec("2w", today=ref), date(2027, 1, 9))
        self.assertEqual(local_ai_kb.parse_date_spec("1 month", today=ref), date(2027, 1, 26))
        self.assertEqual(local_ai_kb.parse_date_spec("a week", today=ref), date(2027, 1, 2))
        self.assertEqual(local_ai_kb.parse_date_spec("eow", today=ref), date(2026, 12, 27))
        self.assertEqual(local_ai_kb.parse_date_spec("eom", today=ref), date(2026, 12, 31))
        self.assertEqual(local_ai_kb.parse_date_spec("eoy", today=ref), date(2026, 12, 31))
        self.assertEqual(local_ai_kb.parse_date_spec("friday", today=ref), date(2027, 1, 1))
        self.assertEqual(local_ai_kb.parse_date_spec("saturday", today=ref), date(2027, 1, 2))
        self.assertEqual(local_ai_kb.parse_date_spec("Jan 15", today=ref), date(2027, 1, 15))
        self.assertEqual(local_ai_kb.parse_date_spec("15th of January 2027", today=ref), date(2027, 1, 15))
        self.assertEqual(local_ai_kb.parse_date_spec("Dec 31", today=ref), date(2026, 12, 31))
        self.assertIsNone(local_ai_kb.parse_date_spec("not-a-date", today=ref))

        self.assertEqual(
            local_ai_kb.extract_until_date("I'm on vacation until 2027-01-10", today=ref)[0],
            "2027-01-10",
        )
        self.assertEqual(
            local_ai_kb.extract_until_date("Conference in Berlin untill Jan 15", today=ref)[0],
            "2027-01-15",
        )
        self.assertEqual(
            local_ai_kb.extract_until_date("Workshop from Jan 5 to Jan 12", today=ref)[0],
            "2027-01-12",
        )
        self.assertEqual(
            local_ai_kb.extract_until_date("Workshop from Jan 5-12", today=ref)[0],
            "2027-01-12",
        )
        self.assertEqual(
            local_ai_kb.extract_until_date("Out of office for 5 days", today=ref)[0],
            "2026-12-31",
        )
        self.assertEqual(
            local_ai_kb.extract_until_date("Away until Friday", today=ref)[0],
            "2027-01-01",
        )
        # Durable / historical statements must NOT trigger auto-delete dates
        self.assertEqual(local_ai_kb.extract_until_date("I was born on May 12, 1990", today=ref), (None, ""))
        self.assertEqual(local_ai_kb.extract_until_date("I lived in Paris until 2020-05-01", today=ref), (None, ""))
        self.assertEqual(local_ai_kb.extract_until_date("I am 33 years old", today=ref), (None, ""))

    def test_delete_note_file_cleans_backlinks_and_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "index.sqlite")
            vault = os.path.join(tmp, "vault")
            os.makedirs(os.path.join(vault, "travel"))
            os.makedirs(os.path.join(vault, "personal"))

            trip_abs = os.path.join(vault, "travel", "Tokyo Trip.md")
            profile_abs = os.path.join(vault, "personal", "Profile.md")
            trips_abs = os.path.join(vault, "travel", "Trips.md")

            with open(trip_abs, "w", encoding="utf-8") as f:
                f.write("---\ntitle: Tokyo Trip\ndelete_after: 2026-12-20\n---\n\nIn Tokyo.\n")
            with open(profile_abs, "w", encoding="utf-8") as f:
                f.write(
                    "---\ntitle: Profile\n---\n\nAlex.\n\n## Related\n- [[Tokyo Trip]] — Vacation\n"
                )
            with open(trips_abs, "w", encoding="utf-8") as f:
                f.write(
                    "---\ntitle: Trips\n---\n\nOverview.\n\n## Related\n"
                    "- [[Tokyo Trip]] — Vacation\n"
                    "- [[Passport]] — Docs\n"
                )

            with mock.patch.object(local_ai_kb, "CACHE_DB", db_path):
                conn = local_ai_kb.open_index_db(readonly=False)
                for p in (trip_abs, profile_abs, trips_abs):
                    st = os.stat(p)
                    conn.execute(
                        "INSERT INTO files (path, mtime_ns, size, ocr_ver, text, needs_ocr) VALUES (?, ?, ?, 0, ?, 0)",
                        (p, st.st_mtime_ns, st.st_size, "cached"),
                    )
                    conn.execute(
                        "INSERT INTO file_tags (path, mtime_ns, size, taxonomy_hash, group_name, group_conf, tags_json) "
                        "VALUES (?, ?, ?, 'h', 'personal', 0.9, '[]')",
                        (p, st.st_mtime_ns, st.st_size),
                    )
                conn.commit()
                conn.close()

                # Outside-vault path is rejected
                outside = os.path.join(tmp, "outside.md")
                with open(outside, "w", encoding="utf-8") as f:
                    f.write("nope")
                with self.assertRaises(ValueError):
                    local_ai_kb.delete_note_file(outside, vault)

                # Dry-run leaves disk and DB untouched
                dry = local_ai_kb.delete_note_file(trip_abs, vault, dry_run=True)
                self.assertFalse(dry["deleted"])
                self.assertTrue(os.path.exists(trip_abs))
                self.assertEqual(sorted(dry["cleaned_backlinks"]), ["personal/Profile.md", "travel/Trips.md"])

                # Actual delete removes file, SQLite rows, and cleans backlinks
                res = local_ai_kb.delete_note_file(trip_abs, vault, dry_run=False)
                self.assertTrue(res["deleted"])
                self.assertFalse(os.path.exists(trip_abs))

                with open(profile_abs, "r", encoding="utf-8") as f:
                    profile_after = f.read()
                self.assertNotIn("Tokyo Trip", profile_after)
                self.assertNotIn("## Related", profile_after)

                with open(trips_abs, "r", encoding="utf-8") as f:
                    trips_after = f.read()
                self.assertNotIn("Tokyo Trip", trips_after)
                self.assertIn("## Related\n- [[Passport]] — Docs", trips_after)

                conn = local_ai_kb.open_index_db(readonly=True)
                self.assertIsNone(conn.execute("SELECT path FROM files WHERE path = ?", (trip_abs,)).fetchone())
                self.assertIsNone(conn.execute("SELECT path FROM file_tags WHERE path = ?", (trip_abs,)).fetchone())
                self.assertIsNotNone(conn.execute("SELECT path FROM files WHERE path = ?", (trips_abs,)).fetchone())
                conn.close()

    def test_prune_expired_notes_and_lazy_load_obsidian_prune(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            os.makedirs(os.path.join(vault, "travel"))
            os.makedirs(os.path.join(vault, "personal"))
            ref = date(2026, 12, 26)
            yesterday = (ref - timedelta(days=1)).isoformat()
            today_iso = ref.isoformat()
            tomorrow = (ref + timedelta(days=1)).isoformat()

            due_abs = os.path.join(vault, "travel", "Berlin Conf.md")
            active_today_abs = os.path.join(vault, "travel", "Today Event.md")
            future_abs = os.path.join(vault, "travel", "Next Week Trip.md")
            review_only_abs = os.path.join(vault, "personal", "Age.md")

            with open(due_abs, "w", encoding="utf-8") as f:
                f.write(f"---\ntitle: Berlin Conf\ntags: [travel]\ndelete_after: {yesterday}\n---\n\nAt Berlin conf.\n")
            with open(active_today_abs, "w", encoding="utf-8") as f:
                f.write(f"---\ntitle: Today Event\ntags: [travel]\ndelete_after: {today_iso}\n---\n\nAt Berlin today.\n")
            with open(future_abs, "w", encoding="utf-8") as f:
                f.write(f"---\ntitle: Next Week Trip\ntags: [travel]\ndelete_after: {tomorrow}\n---\n\nTrip to Kyoto.\n")
            with open(review_only_abs, "w", encoding="utf-8") as f:
                f.write(f"---\ntitle: Age\ntags: [profile]\nexpires: {yesterday}\n---\n\nI am 33 years old.\n")

            ctx, names = local_ai_kb.load_obsidian_notes("Berlin event trip", vault_dir=vault, today=ref)
            # Due auto-delete note was lazily pruned & excluded
            self.assertFalse(os.path.exists(due_abs))
            self.assertNotIn("travel/Berlin Conf.md", names)
            # Active-on-end-date note is still kept and returned with delete_after metadata
            self.assertTrue(os.path.exists(active_today_abs))
            self.assertIn("travel/Today Event.md", names)
            self.assertIn(f"delete_after: {today_iso}", ctx)
            # Future auto-delete note and review-only expired note are untouched
            self.assertTrue(os.path.exists(future_abs))
            self.assertTrue(os.path.exists(review_only_abs))

    def test_prune_expired_notes_and_backlink_cleanup_skip_learn_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = os.path.join(tmp, "vault")
            os.makedirs(os.path.join(vault, "travel"))
            os.makedirs(os.path.join(vault, "learn", "pack", "lessons"))
            ref = date(2026, 12, 26)
            yesterday = (ref - timedelta(days=1)).isoformat()

            due_abs = os.path.join(vault, "travel", "Old Trip.md")
            lesson_abs = os.path.join(vault, "learn", "pack", "lessons", "01-intro.md")
            with open(due_abs, "w", encoding="utf-8") as f:
                f.write(f"---\ntitle: Old Trip\ndelete_after: {yesterday}\n---\n\nDone.\n")
            lesson_orig = (
                f"---\ntitle: Intro\ndelete_after: {yesterday}\n---\n\n"
                "Lesson content referencing [[Old Trip]].\n\n## Related\n- [[Old Trip]] — example\n"
            )
            with open(lesson_abs, "w", encoding="utf-8") as f:
                f.write(lesson_orig)

            pruned = local_ai_kb.prune_expired_notes(vault, today=ref, dry_run=False, clean_backlinks=True)
            self.assertEqual([p["rel_path"] for p in pruned], ["travel/Old Trip.md"])
            self.assertFalse(os.path.exists(due_abs))
            # Learning lesson was neither pruned nor edited by backlink cleanup
            self.assertTrue(os.path.exists(lesson_abs))
            with open(lesson_abs, "r", encoding="utf-8") as f:
                self.assertEqual(f.read(), lesson_orig)


class TestSqids(unittest.TestCase):
    def test_spec_vectors_and_roundtrip(self) -> None:
        sqids = local_ai_kb.Sqids()
        self.assertEqual(sqids.encode([]), "")
        self.assertEqual(sqids.encode([1, 2, 3]), "86Rf07")
        self.assertEqual(sqids.encode([0]), "bM")
        self.assertEqual(sqids.encode([1]), "Uk")
        self.assertEqual(sqids.decode("86Rf07"), [1, 2, 3])
        self.assertEqual(sqids.decode("bM"), [0])
        self.assertEqual(sqids.decode("Uk"), [1])
        self.assertEqual(sqids.decode(""), [])
        self.assertEqual(sqids.decode("invalid!"), [])

        sqids_padded = local_ai_kb.Sqids(min_length=10)
        self.assertEqual(sqids_padded.encode([1, 2, 3]), "86Rf07xd4z")
        for ml in range(0, 13):
            s = local_ai_kb.Sqids(min_length=ml)
            for nums in ([0], [1], [2], [42], [1, 2, 3], [99999]):
                encoded = s.encode(nums)
                self.assertGreaterEqual(len(encoded), ml)
                self.assertEqual(s.decode(encoded), nums)

    def test_blocklist_and_ai_sqids_format(self) -> None:
        default_sqid = local_ai_kb.Sqids(blocklist=[]).encode([1, 2, 3])
        blocked = local_ai_kb.Sqids(blocklist=[default_sqid])
        rerolled = blocked.encode([1, 2, 3])
        self.assertNotEqual(rerolled, default_sqid)
        self.assertEqual(blocked.decode(rerolled), [1, 2, 3])

        for row_id in (1, 2, 10, 50, 500, 5000):
            code = local_ai_kb.encode_ai_sqid(row_id)
            self.assertRegex(code, r"^[a-z0-9]{3,}$")
            self.assertEqual(local_ai_kb.AI_SQIDS.decode(code), [row_id])

    def test_invalid_inputs_raise(self) -> None:
        sqids = local_ai_kb.Sqids()
        with self.assertRaises(ValueError):
            sqids.encode([-1])
        with self.assertRaises(ValueError):
            sqids.encode([True])  # type: ignore[list-item]
        with self.assertRaises(ValueError):
            local_ai_kb.Sqids(alphabet="ab")
        with self.assertRaises(ValueError):
            local_ai_kb.Sqids(alphabet="aab")
        with self.assertRaises(ValueError):
            local_ai_kb.Sqids(min_length=-1)


class TestAiHistory(unittest.TestCase):
    def test_save_chain_prune_and_autoincrement_non_reuse(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "history.sqlite")
            orig_db = local_ai_kb.AI_HISTORY_DB
            local_ai_kb.AI_HISTORY_DB = db_path
            try:
                t0 = 1_700_000_000.0
                id1 = local_ai_kb.save_ai_history("first q", "first a", model="m1", now=t0)
                id2 = local_ai_kb.save_ai_history("second q", "second a", model="m1", parent_sqid=id1, now=t0 + 10)
                id3 = local_ai_kb.save_ai_history("branch q", "branch a", model="m1", parent_sqid=id1, now=t0 + 20)

                chain2 = local_ai_kb.get_ai_history_chain(id2.upper())
                self.assertIsNotNone(chain2)
                self.assertEqual([c["sqid"] for c in chain2], [id1, id2])

                chain3 = local_ai_kb.get_ai_history_chain(id3)
                self.assertIsNotNone(chain3)
                self.assertEqual([c["sqid"] for c in chain3], [id1, id3])

                # Prune at t0 + 86400 + 5 -> id1 expired, id2 and id3 still valid
                deleted = local_ai_kb.prune_ai_history(now=t0 + 86400 + 5)
                self.assertEqual(deleted, 1)
                self.assertIsNone(local_ai_kb.get_ai_history_chain(id1))

                # Chain for id2 still works cleanly without pruned ancestor id1
                chain2_after = local_ai_kb.get_ai_history_chain(id2)
                self.assertIsNotNone(chain2_after)
                self.assertEqual([c["sqid"] for c in chain2_after], [id2])

                # New row must not reuse pruned id1
                id4 = local_ai_kb.save_ai_history("fourth q", "fourth a", model="m1", now=t0 + 86400 + 6)
                self.assertNotIn(id4, {id1, id2, id3})

                listed = local_ai_kb.list_ai_history(limit=10)
                self.assertEqual([x["sqid"] for x in listed], [id4, id3, id2])
            finally:
                local_ai_kb.AI_HISTORY_DB = orig_db

    def test_history_chain_char_budget_trimming(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "history.sqlite")
            orig_db = local_ai_kb.AI_HISTORY_DB
            local_ai_kb.AI_HISTORY_DB = db_path
            try:
                t0 = 1_700_000_000.0
                id1 = local_ai_kb.save_ai_history("q1 " + ("x" * 60), "a1 " + ("y" * 60), now=t0)
                id2 = local_ai_kb.save_ai_history("q2", "a2", parent_sqid=id1, now=t0 + 1)
                chain = local_ai_kb.get_ai_history_chain(id2, max_chars=50)
                self.assertIsNotNone(chain)
                self.assertEqual([c["sqid"] for c in chain], [id2])
            finally:
                local_ai_kb.AI_HISTORY_DB = orig_db


class TestContextToolsAndRouting(unittest.TestCase):
    def test_collect_datetime_and_minimal_context(self) -> None:
        from datetime import datetime, timezone, timedelta

        fixed_dt = datetime(2026, 12, 19, 10, 57, tzinfo=timezone(timedelta(hours=-5), name="EST"))
        with (
            mock.patch.object(local_ai_kb, "detect_timezone_name", return_value="America/New_York"),
            mock.patch.object(local_ai_kb, "detect_os", return_value="Arch Linux"),
            mock.patch.dict(os.environ, {"SHELL": "/usr/bin/fish"}),
        ):
            dt_str = local_ai_kb.collect_datetime_context(now=fixed_dt)
            self.assertEqual(dt_str, "Saturday, 2026-12-19 10:57 EST (UTC-05:00, America/New_York)")
            min_str = local_ai_kb.collect_minimal_context(cwd=os.path.expanduser("~"), now=fixed_dt)
            self.assertIn("Now: Saturday, 2026-12-19 10:57 EST (UTC-05:00, America/New_York)", min_str)
            self.assertIn("OS: Arch Linux", min_str)
            self.assertIn("Shell: fish", min_str)
            self.assertIn("CWD: ~", min_str)

    def test_collect_workspace_and_system_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "README.md"), "w", encoding="utf-8") as f:
                f.write("hello")

            def fake_git(target, args):
                if args == ["rev-parse", "--show-toplevel"]:
                    return tmp + "\n"
                if args == ["rev-parse", "--abbrev-ref", "HEAD"]:
                    return "main\n"
                if args == ["status", "--porcelain"]:
                    return " M bin/ai\n?? notes.txt\n"
                return None

            with (
                mock.patch.object(local_ai_kb.shutil, "which", return_value="/usr/bin/git"),
                mock.patch.object(local_ai_kb, "_run_git_brief", side_effect=fake_git),
            ):
                ws = local_ai_kb.collect_workspace_context(cwd=tmp, max_chars=360)
                self.assertIn("Git:", ws)
                self.assertIn("(main, 1 modified, 1 untracked)", ws)
                self.assertIn("Files: README.md", ws)
                self.assertLessEqual(len(ws), 360)

            sys_ctx = local_ai_kb.collect_system_context(cwd=tmp, max_chars=320)
            self.assertIn("OS:", sys_ctx)
            self.assertIn("Disk:", sys_ctx)
            self.assertLessEqual(len(sys_ctx), 320)

    def test_collect_person_context_excludes_sensitive_notes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            kb_dir = os.path.join(tmp, "kb")
            vault_dir = os.path.join(tmp, "vault")
            os.makedirs(kb_dir)
            os.makedirs(vault_dir)

            with open(os.path.join(kb_dir, "profile.md"), "w", encoding="utf-8") as f:
                f.write("# Profile\n- Name: Ada Lovelace\n- Location: London\n")
            with open(os.path.join(kb_dir, "ways-of-work.md"), "w", encoding="utf-8") as f:
                f.write("# Prefs\n- Keep terminal answers brief\n")
            with open(os.path.join(vault_dir, "Profile.md"), "w", encoding="utf-8") as f:
                f.write("---\ntags: [profile]\nupdated: 2026-12-18\n---\nEnjoys espresso and Neovim.\n")
            with open(os.path.join(vault_dir, "WiFi.md"), "w", encoding="utf-8") as f:
                f.write("---\ntags: [profile, credentials]\n---\nSECRET_WIFI_PASS_123\n")
            with open(os.path.join(vault_dir, "passwords.md"), "w", encoding="utf-8") as f:
                f.write("---\ntags: [profile]\n---\nSECRET_DB_PASS_456\n")

            orig_kb = local_ai_kb.KNOWLEDGE_DIR
            local_ai_kb.KNOWLEDGE_DIR = kb_dir
            try:
                person = local_ai_kb.collect_person_context(max_chars=420, vault_dir=vault_dir)
            finally:
                local_ai_kb.KNOWLEDGE_DIR = orig_kb

            self.assertIn("Ada Lovelace", person)
            self.assertIn("espresso", person)
            self.assertNotIn("SECRET_WIFI_PASS_123", person)
            self.assertNotIn("SECRET_DB_PASS_456", person)
            self.assertLessEqual(len(person), 420)

    def test_configured_models_max_and_laya_routing_policy(self) -> None:
        self.assertEqual(
            local_ai_kb.configured_models_max({"llama_service_args": ["--threads", "6", "--models-max", "1"]}),
            1,
        )
        self.assertEqual(
            local_ai_kb.configured_models_max({"llama_service_args": ["--models-max=2"]}),
            2,
        )
        self.assertIsNone(local_ai_kb.configured_models_max({"llama_service_args": ["--threads", "6"]}))

        models_unloaded = [
            {"id": "laya", "architecture": {"output_modalities": ["decisions"]}, "status": {"value": "unloaded"}},
            {"id": "qwen", "architecture": {"output_modalities": ["text"]}, "status": {"value": "loaded"}},
        ]
        models_loaded = [
            {"id": "laya", "architecture": {"output_modalities": ["decisions"]}, "status": {"value": "loaded"}},
        ]
        cfg_1 = {"llama_service_args": ["--models-max", "1"]}
        cfg_2 = {"llama_service_args": ["--models-max", "2"]}

        # auto skips unloaded Laya when models_max == 1, uses it when loaded or models_max == 2
        self.assertEqual(local_ai_kb.should_use_laya_for_context("auto", models_unloaded, cfg=cfg_1)[0], False)
        self.assertEqual(local_ai_kb.should_use_laya_for_context("auto", models_loaded, cfg=cfg_1)[0], True)
        self.assertEqual(local_ai_kb.should_use_laya_for_context("auto", models_unloaded, cfg=cfg_2)[0], True)
        # explicit laya mode always uses Laya when present
        self.assertEqual(local_ai_kb.should_use_laya_for_context("laya", models_unloaded, cfg=cfg_1)[0], True)
        # missing decision model -> False
        self.assertEqual(local_ai_kb.should_use_laya_for_context("laya", [{"id": "qwen"}], cfg=cfg_1)[0], False)

    def test_heuristic_and_laya_context_routing(self) -> None:
        self.assertEqual(local_ai_kb.route_context_tools_heuristic("what is the tallest mountain"), [])
        self.assertEqual(local_ai_kb.route_context_tools_heuristic("what is the day today?"), [])
        self.assertEqual(local_ai_kb.route_context_tools_heuristic("what git branch am I on?"), ["workspace"])
        self.assertEqual(local_ai_kb.route_context_tools_heuristic("how much RAM and disk space left?"), ["system"])
        self.assertEqual(local_ai_kb.route_context_tools_heuristic("where do I live?"), ["person"])
        self.assertEqual(local_ai_kb.route_context_tools_heuristic("where do I live?", allow_person=False), [])

        fake_resp = {
            "answers": {
                "ctx__workspace": {"noul": 0.88},
                "ctx__system": {"noul": 0.12},
                "ctx__person": {"noul": 0.61},
            }
        }
        with mock.patch.object(local_ai_kb, "call_systemone", return_value=fake_resp) as mock_call:
            hits = local_ai_kb.route_context_tools_laya(
                "http://127.0.0.1:9931",
                "laya",
                "where is my project repo?",
            )
            mock_call.assert_called_once()
            _, _, state, questions = mock_call.call_args[0]
            self.assertIn("where is my project repo?", state)
            self.assertEqual(set(questions.keys()), {"ctx__workspace", "ctx__system", "ctx__person"})
        self.assertEqual(hits, [("workspace", 0.88), ("person", 0.61)])


if __name__ == "__main__":
    unittest.main()
