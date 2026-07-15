#!/usr/bin/env python3
"""Tests for the start wizard, its template derivation, and the session hook.

Everything runs inside tempfile.TemporaryDirectory; repo state is never
mutated. stdlib unittest only:  python3 -m unittest tests.test_start_wizard -v
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
WIZARD = REPO_ROOT / "tools" / "start_wizard.py"
MAKE_TEMPLATE = REPO_ROOT / "tools" / "make_template.py"
FIXTURE = REPO_ROOT / "docs" / "index.html"  # the marked-up page IS the source
TEMPLATE = REPO_ROOT / "templates" / "dashboard.template.html"
TOKENS = REPO_ROOT / "templates" / "tokens.json"
PARTIAL_HTML = REPO_ROOT / "templates" / "partials" / "lineage_planned.html"
PARTIAL_JS = REPO_ROOT / "templates" / "partials" / "lineage_planned_data.js"

HAPPY_FLAGS = [
    "--name", "THE_SCHOLAR", "--alias", "Newton",
    "--persona-name", "Ada",
    "--persona-desc", "A methodical analyst archetype who documents everything.",
    "--task", "survey embedding papers weekly",
    "--palette", "glacier", "--theme-song", "search", "--yes",
]

BRANDING_RE = re.compile(r"Geppetto|Pinocchio|THE_COCO_CREATOR|THE_CREATOR|THE_MASTER|ohallaatme",
                         re.IGNORECASE)


def run_wizard(target, flags, timeout=120):
    return subprocess.run(
        [sys.executable, str(WIZARD), str(target)] + flags,
        stdin=subprocess.DEVNULL, capture_output=True, text=True,
        timeout=timeout)


def run_hook(target):
    return subprocess.run(
        [sys.executable, str(Path(".cortex") / "hooks" / "scripts" / "session_start.py")],
        cwd=str(target), stdin=subprocess.DEVNULL, capture_output=True,
        text=True, timeout=60)


class TestHappyPath(unittest.TestCase):
    def test_non_interactive_scaffold(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "inst"
            res = run_wizard(target, HAPPY_FLAGS)
            self.assertEqual(res.returncode, 0, res.stderr)

            self.assertTrue((target / "AGENTS.md").is_file(),
                            "scaffold did not run")

            identity = (target / "IDENTITY.md").read_text(encoding="utf-8")
            self.assertIn("THE_SCHOLAR", identity)
            self.assertIn('"Newton"', identity)

            persona = (target / "persona" / "PERSONA.md").read_text(encoding="utf-8")
            self.assertTrue(persona.startswith("# Ada\n"), persona[:60])
            self.assertIn("THEME_SONG:PENDING_SEARCH", persona)
            self.assertIn("## Theme Song", persona)

            page = (target / "docs" / "index.html").read_text(encoding="utf-8")
            self.assertIn("THE_SCHOLAR", page)
            self.assertIn("#9CCBF0", page)  # glacier accent (dark)
            self.assertIn("survey embedding papers weekly", page)
            self.assertIn('class="node pend"', page)
            self.assertIn('id="lineage"', page,
                          'planned-lineage section lost id="lineage"; '
                          'wire("lineage", ...) drill-in finds no root')
            self.assertIn("var D = {", page)
            self.assertNotIn("{{", page, "unfilled template token leaked")
            leak = BRANDING_RE.search(page)
            self.assertIsNone(leak, f"instance branding leaked: {leak}")
            # planned DAG: every node key has an inspector entry
            node_keys = set(re.findall(r'data-k="([^"]+)"', page))
            d_keys = set(re.findall(r'^\s*"([A-Za-z0-9_-]+)":\[', page, re.M))
            self.assertEqual(node_keys, d_keys)


class TestHookSurfacing(unittest.TestCase):
    def test_pending_theme_song_surfaces_then_clears(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "inst"
            res = run_wizard(target, HAPPY_FLAGS)
            self.assertEqual(res.returncode, 0, res.stderr)

            hook = run_hook(target)
            self.assertEqual(hook.returncode, 0, hook.stderr)
            self.assertIn("theme song pending", hook.stdout)
            self.assertIn("Ada", hook.stdout)

            # rerun with a literal theme song: marker gone, hook goes quiet
            flags = [f for f in HAPPY_FLAGS]
            i = flags.index("search")
            flags[i] = "Daft Punk — Harder, Better, Faster, Stronger"
            res2 = run_wizard(target, flags + ["--force"])
            self.assertEqual(res2.returncode, 0, res2.stderr)

            persona = (target / "persona" / "PERSONA.md").read_text(encoding="utf-8")
            self.assertIn(
                "Theme song: Daft Punk — Harder, Better, Faster, Stronger",
                persona)
            self.assertNotIn("THEME_SONG:PENDING_SEARCH", persona)

            hook2 = run_hook(target)
            self.assertEqual(hook2.returncode, 0, hook2.stderr)
            self.assertNotIn("theme song", hook2.stdout)
            self.assertIn("Ada", hook2.stdout)

    def test_omitted_theme_song_skips_section_and_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "inst"
            flags = list(HAPPY_FLAGS)
            i = flags.index("--theme-song")
            del flags[i:i + 2]  # theme song is strictly opt-in
            res = run_wizard(target, flags)
            self.assertEqual(res.returncode, 0, res.stderr)

            persona = (target / "persona" / "PERSONA.md").read_text(encoding="utf-8")
            self.assertTrue(persona.startswith("# Ada\n"), persona[:60])
            self.assertNotIn("## Theme Song", persona)
            self.assertNotIn("THEME_SONG:PENDING_SEARCH", persona)
            self.assertNotIn("Theme song:", persona)

            hook = run_hook(target)
            self.assertEqual(hook.returncode, 0, hook.stderr)
            self.assertIn("Ada", hook.stdout)
            self.assertNotIn("theme song", hook.stdout)

    def test_hyphen_theme_song_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "inst"
            flags = [f for f in HAPPY_FLAGS]
            flags[flags.index("search")] = "Kraftwerk - The Robots"
            res = run_wizard(target, flags)
            self.assertEqual(res.returncode, 0, res.stderr)
            persona = (target / "persona" / "PERSONA.md").read_text(encoding="utf-8")
            self.assertIn("Theme song: Kraftwerk - The Robots", persona)


class TestKickoff(unittest.TestCase):
    TOKEN_RE = re.compile(r"\{\{[A-Z_]+\}\}")
    DEFAULT_FIRST_TASK = ("Phase 0 bring-up: verify evals, wire Snowflake "
                          "SQL tools, exercise the HITL gate flow, tune "
                          "gate policy")

    def _kickoff(self, target):
        found = sorted(p for p in Path(target).rglob("KICKOFF_PROMPT.md"))
        self.assertEqual(len(found), 1,
                         f"expected exactly one KICKOFF_PROMPT.md, got {found}")
        self.assertEqual(found[0], Path(target) / "KICKOFF_PROMPT.md")
        return found[0].read_text(encoding="utf-8")

    def test_kickoff_generated_with_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "inst"
            res = run_wizard(target, HAPPY_FLAGS)
            self.assertEqual(res.returncode, 0, res.stderr)

            text = self._kickoff(target)
            self.assertIn("THE_SCHOLAR", text)
            self.assertIn('"Newton"', text)
            self.assertIn("Ada", text)
            self.assertIn("survey embedding papers weekly", text)
            # --first-task omitted -> the Phase 0 default in /pattern-select
            self.assertIn(f'/pattern-select "{self.DEFAULT_FIRST_TASK}"', text)
            self.assertIsNone(self.TOKEN_RE.search(text),
                              "unfilled kickoff token leaked")
            # OS quickstart names both platforms' entry points
            self.assertIn("start.sh", text)
            self.assertIn("start.ps1", text)
            # pre-flight: structured team brief gated on explicit approval
            self.assertIn("TEAM BRIEF", text)
            self.assertIn("Reply 'approved' (or amend)", text)
            # model guidance is present and class-based, not pinned IDs
            self.assertIn("MODEL GUIDANCE", text)
            self.assertIn("the most capable tier of your assistant's model family", text)
            self.assertIn("a mid tier of the family", text)
            self.assertIn("a small fast tier of the family", text)
            self.assertIn("EMBED_TEXT_1024", text)
            leak = BRANDING_RE.search(text)
            self.assertIsNone(leak, f"instance branding leaked: {leak}")
            self.assertIn("KICKOFF_PROMPT.md", res.stdout,
                          "wizard summary does not mention the kickoff")

    def test_scope_file_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            scope_file = Path(tmp) / "scope.md"
            scope_file.write_text(
                "architecture derived from the existing painter repo; "
                "first migrate it into this framework", encoding="utf-8")
            target = Path(tmp) / "inst"
            res = run_wizard(target,
                             HAPPY_FLAGS + ["--scope-file", str(scope_file)])
            self.assertEqual(res.returncode, 0, res.stderr)
            text = self._kickoff(target)
            self.assertIn("architecture derived from the existing painter "
                          "repo; first migrate it into this framework", text)

    def test_scope_and_scope_file_together_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            scope_file = Path(tmp) / "scope.md"
            scope_file.write_text("some scope", encoding="utf-8")
            res = run_wizard(Path(tmp) / "inst",
                             HAPPY_FLAGS + ["--scope", "inline scope",
                                            "--scope-file", str(scope_file)],
                             timeout=30)
            self.assertEqual(res.returncode, 2, res.stderr)
            self.assertFalse((Path(tmp) / "inst").exists(),
                             "target created despite conflicting flags")

    def test_missing_scope_file_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = run_wizard(Path(tmp) / "inst",
                             HAPPY_FLAGS + ["--scope-file",
                                            str(Path(tmp) / "nope.md")],
                             timeout=30)
            self.assertEqual(res.returncode, 2, res.stderr)
            self.assertIn("--scope-file", res.stderr)
            self.assertFalse((Path(tmp) / "inst").exists())

    def test_instance_agent_md_asserts_own_identity(self):
        # AGENT.md is the entry point every runtime loads first; a stale
        # framework copy made a new instance believe it was its parent
        # (2026-07-13).
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "inst"
            res = run_wizard(target, HAPPY_FLAGS)
            self.assertEqual(res.returncode, 0, res.stderr)
            entry = (target / "AGENT.md").read_text(encoding="utf-8")
            self.assertTrue(
                entry.startswith('# THE_SCHOLAR ("Newton")'), entry[:80])
            self.assertIn("YOU are THE_SCHOLAR", entry)
            self.assertIn("never adopt another project's name", entry)
            # the planning standard must bind every planning surface,
            # including a runtime's native plan mode (side chat, 2026-07-14)
            self.assertIn("PLANNING STANDARD", entry)
            self.assertIn("EXECUTION_PLAN.md", entry)
            # identity-bearing intro files carry zero framework branding
            for rel in ("AGENT.md", "docs/BUILD_PLAN.md"):
                text = (target / rel).read_text(encoding="utf-8")
                leak = BRANDING_RE.search(text)
                self.assertIsNone(leak, f"{rel}: branding leaked: {leak}")
            self.assertIn("AGENT.md", res.stdout,
                          "wizard summary does not mention AGENT.md")

    def test_no_runtime_branded_files_generated(self):
        # The open-source edition never ships or generates a file named
        # CLAUDE.md or a .claude/ directory — runtime adapters are
        # user-created per docs/RUNTIMES.md (owner rule, 2026-07-14).
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "inst"
            res = run_wizard(target, HAPPY_FLAGS)
            self.assertEqual(res.returncode, 0, res.stderr)
            offenders = [p for p in target.rglob("*")
                         if p.name in ("CLAUDE.md", ".claude")]
            self.assertEqual(offenders, [],
                             f"runtime-branded files generated: {offenders}")

    def test_project_type_defaults_to_coding_single_terminal(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "inst"
            res = run_wizard(target, HAPPY_FLAGS)  # --project-type omitted
            self.assertEqual(res.returncode, 0, res.stderr)
            text = self._kickoff(target)
            self.assertIn("## LAUNCH", text)
            self.assertIn("One terminal is the framework default", text)
            self.assertIn("open your AI coding assistant", text)
            self.assertNotIn("Two terminals", text)
            self.assertIn("your AI coding assistant", res.stdout,
                          "final output does not say what to launch")
            # a coding instance keeps the coding-runtime adapter files
            self.assertTrue((target / ".cursorrules").is_file(),
                            "coding instance is missing .cursorrules")

    def test_project_type_coco_launches_coco_only(self):
        for flag_value in ("coco", "snowflake"):  # snowflake = legacy alias
            with tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp) / "inst"
                res = run_wizard(target,
                                 HAPPY_FLAGS + ["--project-type", flag_value])
                self.assertEqual(res.returncode, 0, res.stderr)
                text = self._kickoff(target)
                self.assertIn('Cortex Code (`cortex`) — "Coco" is the primary '
                              "agent", text)
                self.assertNotIn("Two terminals", text)
                self.assertIn("cortex", res.stdout)
                # relevant-files-only: no coding assistant in the loop, so
                # the coding-runtime adapters are pruned
                self.assertFalse((target / ".cursorrules").exists(),
                                 f"--project-type {flag_value}: .cursorrules "
                                 "should be pruned from a coco-only instance")

    def test_project_type_combined_names_both_terminals(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "inst"
            res = run_wizard(target,
                             HAPPY_FLAGS + ["--project-type", "combined"])
            self.assertEqual(res.returncode, 0, res.stderr)
            text = self._kickoff(target)
            self.assertIn("Two terminals", text)
            self.assertIn("your AI coding assistant (`cursor`, `claude`, ...)",
                          text)
            self.assertIn("`cortex`", text)
            self.assertIn("A2A envelopes", text)
            self.assertIn("TWO terminals", res.stdout)
            self.assertTrue((target / ".cursorrules").is_file(),
                            "combined instance is missing .cursorrules")

    def test_project_type_invalid_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = run_wizard(Path(tmp) / "inst",
                             HAPPY_FLAGS + ["--project-type", "banana"],
                             timeout=30)
            self.assertEqual(res.returncode, 2, res.stderr)
            self.assertFalse((Path(tmp) / "inst").exists())

    def test_custom_first_task_in_pattern_select(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "inst"
            custom = "migrate the existing painter repo into this framework"
            res = run_wizard(target, HAPPY_FLAGS + ["--first-task", custom])
            self.assertEqual(res.returncode, 0, res.stderr)
            text = self._kickoff(target)
            self.assertIn(f'/pattern-select "{custom}"', text)
            self.assertNotIn(self.DEFAULT_FIRST_TASK, text)

    def test_repo_ships_exactly_one_kickoff(self):
        self.assertFalse(
            (REPO_ROOT / "boilerplate" / "KICKOFF_PROMPT.md").exists(),
            "boilerplate/KICKOFF_PROMPT.md must not exist - the wizard "
            "generates the kickoff into the target")
        root = (REPO_ROOT / "KICKOFF_PROMPT.md").read_text(encoding="utf-8")
        self.assertIsNone(self.TOKEN_RE.search(root),
                          "root KICKOFF_PROMPT.md contains unfilled tokens")
        self.assertTrue(
            (REPO_ROOT / "templates" / "KICKOFF_PROMPT.template.md").is_file(),
            "kickoff template missing")


class TestValidation(unittest.TestCase):
    def _flags(self, **overrides):
        flags = list(HAPPY_FLAGS)
        for flag, value in overrides.items():
            key = "--" + flag.replace("_", "-")
            i = flags.index(key)
            flags[i + 1] = value
        return flags

    def _assert_rejected(self, flags, expect_flag):
        with tempfile.TemporaryDirectory() as tmp:
            res = run_wizard(Path(tmp) / "inst", flags, timeout=30)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn(expect_flag, res.stderr)
            self.assertFalse((Path(tmp) / "inst").exists(),
                             "target created despite invalid input")

    def test_lowercase_name_rejected(self):
        self._assert_rejected(self._flags(name="the_scholar"), "--name")

    def test_name_without_the_prefix_rejected(self):
        self._assert_rejected(self._flags(name="CREATOR"), "--name")

    def test_multiword_alias_rejected(self):
        self._assert_rejected(self._flags(alias="two words"), "--alias")

    def test_bad_accent_rejected(self):
        flags = [f for f in HAPPY_FLAGS if f not in ("--palette", "glacier")]
        self._assert_rejected(flags + ["--accent", "zzz"], "--accent")

    def test_missing_required_flag_exits_2_without_hanging(self):
        flags = list(HAPPY_FLAGS)
        i = flags.index("--task")
        del flags[i:i + 2]
        with tempfile.TemporaryDirectory() as tmp:
            res = run_wizard(Path(tmp) / "inst", flags, timeout=30)
            self.assertEqual(res.returncode, 2, res.stderr)
            self.assertIn("--task", res.stderr)

    def test_palette_and_accent_mutually_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = run_wizard(Path(tmp) / "inst",
                             HAPPY_FLAGS + ["--accent", "#FFA05C"], timeout=30)
            self.assertNotEqual(res.returncode, 0)


class TestClobberGuard(unittest.TestCase):
    def test_second_run_requires_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "inst"
            first = run_wizard(target, HAPPY_FLAGS)
            self.assertEqual(first.returncode, 0, first.stderr)

            second = run_wizard(target, HAPPY_FLAGS)
            self.assertNotEqual(second.returncode, 0,
                                "clobber guard did not propagate")

            third = run_wizard(target, HAPPY_FLAGS + ["--force"])
            self.assertEqual(third.returncode, 0, third.stderr)


class TestTemplateDerivation(unittest.TestCase):
    TOKEN_RE = re.compile(r"\{\{(BLOCK:[a-z0-9-]+|[A-Z_]+)\}\}")

    def test_make_template_idempotent_and_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_t = Path(tmp) / "dashboard.template.html"
            out_j = Path(tmp) / "tokens.json"
            res = subprocess.run(
                [sys.executable, str(MAKE_TEMPLATE),
                 "--source", str(FIXTURE),
                 "--out-template", str(out_t), "--out-tokens", str(out_j)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
                timeout=60)
            self.assertEqual(res.returncode, 0, res.stderr)

            # idempotence: regeneration is byte-identical to the committed files
            self.assertEqual(out_t.read_bytes(), TEMPLATE.read_bytes(),
                             "committed template is stale - rerun "
                             "tools/make_template.py --source docs/index.html")
            self.assertEqual(out_j.read_bytes(), TOKENS.read_bytes(),
                             "committed tokens.json is stale")

            template = out_t.read_text(encoding="utf-8")
            leak = BRANDING_RE.search(template)
            self.assertIsNone(leak, f"instance string left in template: {leak}")

            # tokens.json must match the template's actual token set
            meta = json.loads(out_j.read_text(encoding="utf-8"))
            found = set(self.TOKEN_RE.findall(template))
            declared = (set(meta["tokens"])
                        | {"BLOCK:" + b for b in meta["blocks"]})
            self.assertEqual(found, declared)

    def test_partial_keys_agree(self):
        html = PARTIAL_HTML.read_text(encoding="utf-8")
        js = PARTIAL_JS.read_text(encoding="utf-8")
        node_keys = set(re.findall(r'data-k="([^"]+)"', html))
        d_keys = set(re.findall(r'^\s*"([A-Za-z0-9_-]+)":\[', js, re.M))
        self.assertTrue(node_keys, "no data-k keys found in lineage partial")
        self.assertEqual(node_keys, d_keys,
                         "lineage partial data-k keys != data.js D keys")

    def test_missing_marker_fails_loud(self):
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp) / "broken.html"
            src = FIXTURE.read_text(encoding="utf-8")
            broken.write_text(src.replace("<!-- tpl:block readout -->", "", 1),
                              encoding="utf-8")
            res = subprocess.run(
                [sys.executable, str(MAKE_TEMPLATE), "--source", str(broken),
                 "--out-template", str(Path(tmp) / "t.html"),
                 "--out-tokens", str(Path(tmp) / "t.json")],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
                timeout=60)
            self.assertEqual(res.returncode, 1)
            self.assertIn("readout", res.stderr)


if __name__ == "__main__":
    unittest.main()
