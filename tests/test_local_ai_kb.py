"""Unit tests for lib/local_ai_kb.py."""

import json
import os
import sys
import tempfile
import unittest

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


if __name__ == "__main__":
    unittest.main()
