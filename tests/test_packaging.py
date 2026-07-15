#!/usr/bin/env python3
"""Tests for packaging/build_plugin.py and packaging/build_native_app.py.

unittest-style (collected by `python3 -m unittest tests.test_packaging` and
by discover) and plain python3-runnable:
    python3 tests/test_packaging.py

stdlib + tempfile only. The builders are exercised via subprocess because
their flags and exit codes are part of the contract. Everything is
build-only: no deploys, no SQL, no network.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_BUILDER = ROOT / "packaging" / "build_plugin.py"
APP_BUILDER = ROOT / "packaging" / "build_native_app.py"


def run_builder(script, *args):
    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True, text=True, timeout=120,
    )


def file_set(root: Path):
    return {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()}


class PluginBuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls._tmp.name) / "plugin"
        cls.result = run_builder(PLUGIN_BUILDER, "--source", str(ROOT),
                                 "--out", str(cls.out))
        cls.plugin = cls.out / "geppetto"

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_build_succeeds(self):
        self.assertEqual(self.result.returncode, 0, self.result.stderr)

    def test_default_name_derived_from_identity(self):
        # IDENTITY.md alias "Geppetto" -> geppetto
        self.assertTrue(self.plugin.is_dir(),
                        f"expected {self.plugin}, got {list(self.out.iterdir())}")

    def test_manifest_parses_and_name_is_kebab_case(self):
        manifest = json.loads(
            (self.plugin / ".cortex-plugin" / "plugin.json").read_text())
        self.assertRegex(manifest["name"], r"^[a-z][a-z0-9-]*$")
        self.assertEqual(manifest["version"], "0.1.0")
        self.assertTrue(manifest["description"].strip())

    def test_skills_copied_completely(self):
        src_skills = sorted(d.name for d in (ROOT / ".cortex" / "skills").iterdir()
                            if d.is_dir() and (d / "SKILL.md").is_file())
        dst_skills = sorted(d.name for d in (self.plugin / "skills").iterdir()
                            if d.is_dir())
        self.assertEqual(src_skills, dst_skills)
        for skill in dst_skills:
            self.assertTrue((self.plugin / "skills" / skill / "SKILL.md").is_file(),
                            f"missing SKILL.md for {skill}")

    def test_activation_md_written(self):
        self.assertTrue((self.plugin / ".cortex-plugin" / "activation.md").is_file())

    def test_provenance_valid(self):
        prov = json.loads((self.plugin / "PLUGIN_BUILD.json").read_text())
        for key in ("name", "version", "source", "built_at",
                    "included_components", "file_count", "total_bytes"):
            self.assertIn(key, prov)
        self.assertIn("skills", prov["included_components"])
        self.assertGreater(prov["file_count"], 0)

    def test_default_build_excludes_extras(self):
        self.assertFalse((self.plugin / "agents").exists())
        self.assertFalse((self.plugin / "hooks").exists())
        self.assertFalse((self.plugin / ".mcp.json").exists())

    def test_no_state_or_log_files_shipped(self):
        shipped = file_set(self.plugin)
        for f in shipped:
            self.assertFalse(f.endswith((".log", ".sqlite", ".pyc")), f)
            self.assertNotIn("__pycache__", f)

    def test_bad_name_rejected(self):
        r = run_builder(PLUGIN_BUILDER, "--source", str(ROOT),
                        "--out", str(self.out), "--name", "Bad Name")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("kebab-case", r.stderr)

    def test_unknown_include_rejected(self):
        r = run_builder(PLUGIN_BUILDER, "--source", str(ROOT),
                        "--out", str(self.out), "--include", "warez")
        self.assertNotEqual(r.returncode, 0)

    def test_idempotent_rebuild_same_file_set(self):
        before = file_set(self.plugin)
        r = run_builder(PLUGIN_BUILDER, "--source", str(ROOT),
                        "--out", str(self.out))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(before, file_set(self.plugin))


class PluginExtrasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls._tmp.name) / "plugin"
        cls.result = run_builder(PLUGIN_BUILDER, "--source", str(ROOT),
                                 "--out", str(cls.out),
                                 "--include", "agents,hooks,mcp")
        cls.plugin = cls.out / "geppetto"

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_build_succeeds(self):
        self.assertEqual(self.result.returncode, 0, self.result.stderr)

    def test_agents_included_patterns_excluded(self):
        agents = sorted(p.name for p in (self.plugin / "agents").iterdir())
        self.assertEqual(agents, ["builder.md", "explorer.md",
                                  "orchestrator.md", "reviewer.md"])
        # _patterns/ files are docs without front matter, not agent defs.
        self.assertNotIn("_patterns", agents)

    def test_agent_front_matter_flattened(self):
        # cortex plugin validate rejects folded scalars; the plugin copy
        # must carry a single-line description.
        text = (self.plugin / "agents" / "builder.md").read_text()
        self.assertNotIn("description: >", text)
        self.assertIn('description: "', text)

    def test_hooks_transformed_to_plugin_schema(self):
        hooks = json.loads((self.plugin / "hooks" / "hooks.json").read_text())
        for event, entries in hooks["hooks"].items():
            for entry in entries:
                self.assertIn("hooks", entry, f"{event} entry missing hooks array")
                for h in entry["hooks"]:
                    self.assertEqual(h["type"], "command")
                    self.assertNotIn(".cortex/hooks/scripts/", h["command"])
        self.assertTrue((self.plugin / "hooks" / "scripts").is_dir())

    def test_mcp_servers_carry_type(self):
        mcp = json.loads((self.plugin / ".mcp.json").read_text())
        for server in mcp["mcpServers"].values():
            self.assertIn(server["type"], ("stdio", "http", "sse"))

    def test_security_note_in_description(self):
        manifest = json.loads(
            (self.plugin / ".cortex-plugin" / "plugin.json").read_text())
        self.assertIn("SECURITY", manifest["description"])
        self.assertIn("G2", manifest["description"])


class NativeAppBuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls._tmp.name) / "native_app"
        cls.result = run_builder(APP_BUILDER, "--source", str(ROOT),
                                 "--out", str(cls.out))
        cls.app = cls.out / "geppetto"

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_build_succeeds(self):
        self.assertEqual(self.result.returncode, 0, self.result.stderr)

    def test_expected_files_exist(self):
        for rel in ("snowflake.yml", "snowflake.local.yml.example", ".gitignore",
                    "app/manifest.yml", "app/setup.sql", "app/README.md",
                    "NATIVE_APP_BUILD.json"):
            self.assertTrue((self.app / rel).is_file(), f"missing {rel}")

    def test_snowflake_yml_shape(self):
        text = (self.app / "snowflake.yml").read_text()
        self.assertIn("definition_version: 2", text)
        self.assertIn("type: application package", text)
        self.assertIn("type: application", text)
        self.assertIn("manifest: app/manifest.yml", text)
        self.assertIn("identifier: GEPPETTO_PKG", text)

    def test_manifest_yml_shape(self):
        text = (self.app / "app" / "manifest.yml").read_text()
        self.assertIn("manifest_version: 1", text)
        self.assertIn("setup_script: setup.sql", text)
        self.assertIn("readme: README.md", text)

    def test_setup_sql_contains_expected_ddl(self):
        sql = (self.app / "app" / "setup.sql").read_text()
        self.assertIn("CREATE APPLICATION ROLE IF NOT EXISTS app_user", sql)
        self.assertIn("CREATE OR ALTER VERSIONED SCHEMA core", sql)
        self.assertIn("CREATE APPLICATION ROLE IF NOT EXISTS geppetto_ro", sql)
        self.assertIn("CREATE APPLICATION ROLE IF NOT EXISTS geppetto_rw", sql)
        self.assertIn("CREATE TABLE IF NOT EXISTS core.run_traces", sql)
        self.assertIn("CREATE TABLE IF NOT EXISTS core.gate_events", sql)
        self.assertIn("CREATE TABLE IF NOT EXISTS core.tool_traces", sql)
        self.assertIn("SNOWFLAKE.CORTEX.EMBED_TEXT_1024", sql)

    def test_local_yml_stays_untracked(self):
        self.assertIn("snowflake.local.yml",
                      (self.app / ".gitignore").read_text())

    def test_no_deploy_commands_executed(self):
        # The builder prints the would-be next steps behind a gate banner;
        # it must never claim to have run them.
        self.assertIn("BUILD ONLY", self.result.stdout)
        self.assertIn("G2/G3", self.result.stdout)

    def test_bad_name_rejected(self):
        r = run_builder(APP_BUILDER, "--source", str(ROOT),
                        "--out", str(self.out), "--name", "Bad Name")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("kebab-case", r.stderr)

    def test_idempotent_rebuild_same_file_set(self):
        before = file_set(self.app)
        r = run_builder(APP_BUILDER, "--source", str(ROOT), "--out", str(self.out))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(before, file_set(self.app))


if __name__ == "__main__":
    unittest.main(verbosity=2)
