#!/usr/bin/env python3
"""Unit tests for humanizer-pro deterministic scripts (zero external deps)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from diff_viewer import build_html  # noqa: E402
from fact_guard import check_fact_guard  # noqa: E402
from score import sanitize_text, score_text  # noqa: E402


class TestHumanizerPro(unittest.TestCase):
    def test_demo_raw_vs_humanized(self) -> None:
        raw = (ROOT / "demo" / "raw-ai-essay.md").read_text(encoding="utf-8")
        clean = (ROOT / "demo" / "humanized-essay.md").read_text(encoding="utf-8")

        raw_res = score_text(raw, style="founder-direct")
        clean_res = score_text(clean, style="founder-direct")

        self.assertGreaterEqual(raw_res["slop_score"], 70)
        self.assertEqual(raw_res["verdict"], "HEAVY_SLOP")
        self.assertGreater(raw_res["tier_1_count"], 5)

        self.assertLessEqual(clean_res["slop_score"], 10)
        self.assertEqual(clean_res["verdict"], "CLEAN")
        self.assertEqual(clean_res["tier_1_count"], 0)

        fg = check_fact_guard(raw, clean, mode="rewrite")
        self.assertTrue(fg["passed"], f"Fact guard failed: {fg['violations']}")
        self.assertEqual(fg["facts_preserved"], fg["facts_tracked"])

    def test_fact_guard_catches_dropped_and_invented_numbers(self) -> None:
        orig = "Northstar Labs saved $42,000 across 14 repos. See https://example.com/report."
        dropped = "Northstar Labs saved money across their repos. See https://example.com/report."
        fg1 = check_fact_guard(orig, dropped, mode="rewrite")
        self.assertFalse(fg1["passed"])
        self.assertIn("42000", fg1["dropped_numbers"])
        self.assertIn("14", fg1["dropped_numbers"])

        invented = "Northstar Labs saved $42,000 across 14 repos, hitting 99% uptime. See https://example.com/report."
        fg2 = check_fact_guard(orig, invented, mode="rewrite")
        self.assertFalse(fg2["passed"])
        self.assertIn("99%", fg2["invented_numbers"])

    def test_fact_guard_catches_dropped_url(self) -> None:
        orig = "Read the benchmark at https://northstarlabs.dev/benchmarks before deploying."
        rewritten = "Read the benchmark before deploying."
        fg = check_fact_guard(orig, rewritten, mode="rewrite")
        self.assertFalse(fg["passed"])
        self.assertIn("https://northstarlabs.dev/benchmarks", fg["dropped_urls"])

    def test_technical_docs_context_allowlist(self) -> None:
        tech_prose = (
            "The plugin ecosystem provides a robust, scalable queue with seamless failover "
            "and comprehensive schema checks."
        )
        founder_res = score_text(tech_prose, style="founder-direct")
        tech_res = score_text(tech_prose, style="technical-docs")
        self.assertGreater(founder_res["slop_score"], tech_res["slop_score"])
        self.assertEqual(tech_res["slop_score"], 0)

    def test_unicode_lookalike_detection_and_sanitization(self) -> None:
        dirty = "Edit CLAUDE\u2024md and remove zero\u200bwidth junk."
        clean, count = sanitize_text(dirty)
        self.assertEqual(count, 2)
        self.assertEqual(clean, "Edit CLAUDE.md and remove zerowidth junk.")
        res = score_text(dirty, style="founder-direct")
        ids = [v["id"] for v in res["violations"]]
        self.assertIn("fmt-unicode-junk", ids)

    def test_diff_viewer_builds_valid_html(self) -> None:
        raw = (ROOT / "demo" / "raw-ai-essay.md").read_text(encoding="utf-8")
        clean = (ROOT / "demo" / "humanized-essay.md").read_text(encoding="utf-8")
        html_doc = build_html(raw, clean, style="founder-direct", mode="rewrite")
        self.assertIn("<!DOCTYPE html>", html_doc)
        self.assertIn("humanizer-pro", html_doc)
        self.assertIn("Facts Preserved", html_doc)


if __name__ == "__main__":
    unittest.main()
