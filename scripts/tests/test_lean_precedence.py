"""Tests for scripts/check_lean_precedence.py."""
from __future__ import annotations

import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import check_lean_precedence as precedence  # noqa: E402


def theorem(expression: str) -> str:
    return f"theorem demo :\n    {expression} := by\n  sorry\n"


class MaskingTests(unittest.TestCase):
    def test_masks_comments_strings_raw_chars_and_quoted_identifiers(self) -> None:
        source = (
            "/- top A ↔ B ∧ (R ↔ S) -/\n"
            "/-! outer /- nested A ↔ B ∧ (R ↔ S) -/ still -/\n"
            "-- A ↔ B ∧ (R ↔ S)\n"
            'def text : String := "A ↔ B ∧ (R ↔ S) \\" quote"\n'
            'def raw1 : String := r#"A ↔ B ∧ (R ↔ S) " inner"#\n'
            'def raw2 : String := r##"A ↔ B ∧ (R ↔ S)"##\n'
            "def char1 : Char := '↔'\n"
            "def char2 : Char := '\\n'\n"
            "def «A↔B∧(C↔D)» : Nat := 1\n"
            "theorem real : P ↔ Q ∧ (R ↔ S) := by\n"
            "  sorry\n"
        )
        masked = precedence.mask_lean_source(source)
        self.assertEqual(len(masked), len(source))
        self.assertEqual(masked.count("\n"), source.count("\n"))
        self.assertEqual(masked.count("↔"), 2)
        findings = precedence.scan_source("CnLaw/Demo.lean", source)
        self.assertEqual(
            [(f.start_line, f.end_line, f.direct_ops) for f in findings],
            [(10, 10, "↔∧")],
        )

    def test_unicode_escape_char_literal_is_masked(self) -> None:
        source = (
            "def smile : Char := '\\u{1F600}'\n"
            "def after : Prop := P ↔ Q ∧ (R ↔ S)\n"
        )
        findings = precedence.scan_source("CnLaw/Demo.lean", source)
        self.assertEqual([f.start_line for f in findings], [2])


class StrictRuleTests(unittest.TestCase):
    def test_flags_exact_and_variant_templates(self) -> None:
        cases = (
            ("P ↔ Q ∧ (R ↔ S)", "↔∧"),
            ("P ↔ Q ∨ (R ↔ S)", "↔∨"),
            ("P ↔ (Q ↔ R) ∧ S", "↔∧"),
            ("P ↔ Q ∧ ((R ↔ S) ∧ T)", "↔∧"),
            ("P <-> Q /\\ (R <-> S)", "↔∧"),
            ("P <-> Q \\/ (R <-> S)", "↔∨"),
        )
        for expression, expected_ops in cases:
            with self.subTest(expression=expression):
                findings = precedence.scan_source(
                    "CnLaw/Semantics/Demo.lean", theorem(expression)
                )
                self.assertEqual(
                    [
                        (f.start_line, f.end_line, f.direct_ops)
                        for f in findings
                    ],
                    [(2, 2, expected_ops)],
                )

    def test_flags_nested_parenthesized_formula_and_reports_multiline_range(self) -> None:
        source = """theorem wrapped : (P ↔ Q ∧ (R ↔ S)) := by
  sorry

theorem multiline :
    P ↔
      Q ∧
        (R ↔ S) := by
  sorry
"""
        findings = precedence.scan_source("CnLaw/Semantics/Demo.lean", source)
        self.assertEqual(
            [(f.start_line, f.end_line, f.direct_ops) for f in findings],
            [(1, 1, "↔∧"), (5, 7, "↔∧")],
        )

    def test_accepts_explicit_grouping_and_ordinary_mixed_connectives(self) -> None:
        allowed = (
            "(P ↔ Q) ∧ (R ↔ S)",
            "(P ↔ Q) ∨ (R ↔ S)",
            "P ↔ (Q ∧ (R ↔ S))",
            "P ↔ (Q ∨ (R ↔ S))",
            "P ↔ Q ∧ R",
            "P ↔ Q ∨ R",
            "P ↔ (Q ∧ R)",
            "P ↔ (Q ∨ R)",
            "(P ∧ Q) ↔ R",
            "(P ∨ Q) ↔ R",
            "(P ↔ Q) ↔ (R ∧ S)",
            "((P ↔ Q) ∧ R)",
            "(P ↔ Q) ↔ R ∧ S",
            "¬ (P ↔ Q) ↔ R ∧ S",
        )
        for expression in allowed:
            with self.subTest(expression=expression):
                findings = precedence.scan_source(
                    "CnLaw/Semantics/Demo.lean", theorem(expression)
                )
                self.assertEqual(findings, [])

    def test_binder_parentheses_are_not_part_of_result_expression(self) -> None:
        source = """theorem with_binder (h : P ↔ Q) : R ↔ S ∧ T := by
  sorry

theorem with_forall : ∀ (h : P ↔ Q), R ↔ S ∧ T := by
  sorry

example (h : P ↔ Q) : R ↔ S ∧ T := by
  sorry
"""
        self.assertEqual(
            precedence.scan_source("CnLaw/Semantics/Demo.lean", source), []
        )

    def test_target_lines_filters_by_whole_finding_range(self) -> None:
        source = """theorem demo :
    P ↔
      Q ∧
        (R ↔ S) := by
  sorry
"""
        self.assertEqual(
            [
                (f.start_line, f.end_line)
                for f in precedence.scan_source(
                    "CnLaw/Semantics/Demo.lean", source, {4}
                )
            ],
            [(2, 4)],
        )
        self.assertEqual(
            precedence.scan_source("CnLaw/Semantics/Demo.lean", source, {5}), []
        )

    def test_declaration_and_tactic_boundaries_do_not_mix_separate_segments(self) -> None:
        source = """theorem first : P ↔ Q ∧ R := by
  have h : A ↔ B ∧ (C ↔ D) := by
    simp
  exact h

def next : Nat :=
  let x := A ↔ B
  if x then 1 else 2
"""
        findings = precedence.scan_source("CnLaw/Semantics/Demo.lean", source)
        self.assertEqual(
            [(f.start_line, f.end_line, f.direct_ops) for f in findings],
            [(2, 2, "↔∧")],
        )


class RepositoryTests(unittest.TestCase):
    def test_cnlaw_inventory_is_clean(self) -> None:
        scanned, findings = precedence.scan_repository("cnlaw")
        self.assertGreater(scanned, 1000)
        self.assertEqual(findings, [])

    def test_inventory_scope_excludes_results_by_default_and_all_includes_them(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "CnLaw").mkdir()
            (root / "CnLaw" / "Clean.lean").write_text(
                theorem("P ↔ Q ∧ R"), encoding="utf-8"
            )
            (root / "results").mkdir()
            (root / "results" / "Replay.lean").write_text(
                theorem("P ↔ Q ∧ (R ↔ S)"), encoding="utf-8"
            )
            with patch.object(precedence, "ROOT", root):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    self.assertEqual(precedence.main(["--inventory"]), 0)
                self.assertIn("0 findings across 1 file(s)", output.getvalue())

                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    self.assertEqual(
                        precedence.main(["--inventory", "--scope", "all"]), 1
                    )
                self.assertIn("results/Replay.lean:2", output.getvalue())

                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    self.assertEqual(
                        precedence.main(["--files", "results/Replay.lean"]), 1
                    )
                self.assertIn("results/Replay.lean:2", output.getvalue())

    def test_incremental_diff_tracks_added_hunk_context(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            target = root / "CnLaw" / "Demo.lean"
            target.parent.mkdir()
            target.write_text(theorem("P ↔ Q ∧ R"), encoding="utf-8")
            subprocess.run(["git", "add", "CnLaw/Demo.lean"], cwd=root, check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Precedence Test",
                    "-c",
                    "user.email=precedence@example.invalid",
                    "-c",
                    "commit.gpgsign=false",
                    "commit",
                    "-qm",
                    "base",
                ],
                cwd=root,
                check=True,
            )
            target.write_text(theorem("P ↔ Q ∧ (R ↔ S)"), encoding="utf-8")
            with patch.object(precedence, "ROOT", root):
                changed = precedence.added_lines_by_file("HEAD", root)
                self.assertIn("CnLaw/Demo.lean", changed)
                self.assertIn(2, changed["CnLaw/Demo.lean"])
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    rc = precedence.main(
                        ["--check-topic", "--base", "HEAD", "--scope", "cnlaw"]
                    )
                self.assertEqual(rc, 1)
                self.assertIn("CnLaw/Demo.lean:2", output.getvalue())

                target.write_text(theorem("P ↔ Q ∧ R") + "\n", encoding="utf-8")
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    rc = precedence.main(
                        ["--check-topic", "--base", "HEAD", "--scope", "cnlaw"]
                    )
                self.assertEqual(rc, 0)
                self.assertIn("0 findings across 1 file(s)", output.getvalue())

    def test_check_topic_without_base_is_a_noop(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(precedence.main(["--check-topic"]), 0)
        self.assertIn("skipped", output.getvalue())


if __name__ == "__main__":
    unittest.main()
