#!/usr/bin/env python3
"""Tests for .cortex/skills/knowledge-representation/score.py.
Runnable via `python3 -m unittest discover tests -v` or directly:
    python3 tests/test_kr_score.py
"""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / ".cortex" / "skills" / "knowledge-representation"
SCORE_PY = SKILL_DIR / "score.py"
EXAMPLE = SKILL_DIR / "example.json"

spec = importlib.util.spec_from_file_location("kr_score", SCORE_PY)
kr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kr)


def run_cli(*args):
    p = subprocess.run([sys.executable, str(SCORE_PY), *args],
                       cwd=ROOT, text=True, capture_output=True, timeout=30)
    return p.returncode, p.stdout + p.stderr


class TestParsing(unittest.TestCase):
    def test_dim_with_alias_and_why(self):
        d = kr.parse_dim("traversal_depth=0.8:kg:4-level BOM recursion")
        self.assertEqual(d["name"], "traversal_depth")
        self.assertAlmostEqual(d["score"], 0.8)
        self.assertEqual(d["tier"], "knowledge-graph")
        self.assertEqual(d["why"], "4-level BOM recursion")

    def test_why_optional_and_all_aliases_canonical(self):
        self.assertEqual(kr.parse_dim("q=1.0:sv")["why"], "")
        for alias, tier in kr.ALIASES.items():
            self.assertEqual(kr.parse_dim(f"x=0.5:{alias}")["tier"], tier)

    def test_rejects_unknown_tier(self):
        with self.assertRaises(kr.SpecError):
            kr.parse_dim("x=0.5:hypergraph")

    def test_rejects_score_out_of_range(self):
        with self.assertRaises(kr.SpecError):
            kr.parse_dim("x=1.5:sv")
        with self.assertRaises(kr.SpecError):
            kr.parse_dim("x=-0.1:sv")

    def test_rejects_malformed_spec(self):
        for bad in ("x0.5:sv", "=0.5:sv", "x=0.5", "x=abc:sv"):
            with self.assertRaises(kr.SpecError):
                kr.parse_dim(bad)


def dims(*specs):
    return [kr.parse_dim(s) for s in specs]


class TestRollup(unittest.TestCase):
    def test_clear_winner(self):
        r = kr.roll_up(dims("a=1.0:sv", "b=1.0:sv", "c=0.5:kg"))
        self.assertEqual(r["winner"], "semantic-view")
        self.assertFalse(r["amber"])
        self.assertAlmostEqual(r["margin"], 1.5)
        self.assertAlmostEqual(r["share"], 0.8)

    def test_amber_on_close_margin(self):
        r = kr.roll_up(dims("a=1.0:sv", "b=1.0:sv", "c=1.0:kg", "d=0.5:kg"))
        self.assertTrue(r["amber"])  # margin 0.5 < 1.0
        self.assertTrue(any("margin" in x for x in r["reasons"]))

    def test_amber_on_low_winner_share(self):
        # margin exactly 1.0 (passes) but winner share 3.0/6.5 = 46% < 50%
        r = kr.roll_up(dims("a=1.0:sv", "b=1.0:sv", "c=1.0:sv",
                            "d=1.0:kg", "e=1.0:kg",
                            "f=1.0:onto", "g=0.5:onto"))
        self.assertTrue(r["amber"])
        self.assertTrue(any("share" in x for x in r["reasons"]))
        self.assertFalse(any("margin" in x for x in r["reasons"]))

    def test_amber_on_zero_weight(self):
        self.assertTrue(kr.roll_up(dims("a=0.0:sv"))["amber"])


class TestCli(unittest.TestCase):
    def test_decided_exit_0(self):
        code, out = run_cli("--dim", "a=1.0:sv", "--dim", "b=1.0:sv",
                            "--dim", "c=0.5:kg")
        self.assertEqual(code, 0)
        self.assertIn("Recommendation: semantic-view", out)

    def test_unknown_tier_exit_2(self):
        code, out = run_cli("--dim", "traversal_depth=0.8:hypergraph")
        self.assertEqual(code, 2)
        self.assertIn("unknown tier", out)

    def test_no_dims_exit_2(self):
        code, out = run_cli()
        self.assertEqual(code, 2)
        self.assertIn("no dimensions", out)

    def test_bad_modifier_exit_2(self):
        code, out = run_cli("--dim", "a=1.0:sv", "--modifier", "sv")
        self.assertEqual(code, 2)

    def test_worked_example_matches_skill_md(self):
        """SKILL.md worked example: sv 2.6, kg 1.7, onto 0.2 -> amber, exit 4."""
        code, out = run_cli("--json", str(EXAMPLE),
                            "--modifier", "sv:single source of truth for net_revenue")
        self.assertEqual(code, 4)
        self.assertIn("ESCALATE", out)
        self.assertIn("margin 0.9", out)
        self.assertIn("Modifier (governance, not scored)", out)
        r = kr.roll_up([kr.validate_dim(d["name"], d["score"], d["tier"],
                                        d.get("why", ""))
                        for d in json.loads(EXAMPLE.read_text())])
        self.assertAlmostEqual(r["totals"]["semantic-view"], 2.6)
        self.assertAlmostEqual(r["totals"]["knowledge-graph"], 1.7)
        self.assertAlmostEqual(r["totals"]["ontology"], 0.2)


if __name__ == "__main__":
    unittest.main()
