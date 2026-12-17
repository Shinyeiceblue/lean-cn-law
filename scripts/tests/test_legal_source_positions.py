"""Fixture regression tests for scripts/check_legal_source_positions.py.

The auditor is intentionally independent of Lean/Lake.  These tests build a
tiny synthetic skeleton and declaration tree in a temporary directory, then
exercise both the classification inventory and the strict ``--check`` exit
semantics through the real CLI.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_legal_source_positions.py"

SKELETON_900 = """\
def s_1 : Sec := ⟨"cn_99_900#art1", "cn_99_900", 1, .inForce, [("1", .inForce), ("2", .inForce)], [], "fixture/1.md", 1, 0, [[1, 1], [1, 2], [2, 1]]⟩
def s_3 : Sec := ⟨"cn_99_900#art3", "cn_99_900", 3, .inForce, [("1", .inForce)], [], "fixture/3.md", 1, 0, []⟩
def s_4 : Sec := ⟨"cn_99_900#art4", "cn_99_900", 4, .inForce, [("1", .inForce), ("2", .inForce)], [], "fixture/4.md", 1, 0, [[1, 1], [2, 1]]⟩

def statute : Statute :=
  { id := "cn_99_900"
    titleZh := "Fixture Law"
    titleEn := "Fixture Law"
    level := NormLevel.nationalLaw
    enactedDate := ""
    effectiveDate := "2020-01-01"
    chinaLawPath := ""
    sections := sections }
"""

SKELETON_901 = """\
def s_0 : Sec := ⟨"cn_99_901#body", "cn_99_901", 0, .inForce, [("1", .inForce), ("2", .inForce), ("6", .inForce), ("7", .inForce), ("8", .inForce)], [], "fixture/body.md", 1, 0, []⟩

def statute : Statute :=
  { id := "cn_99_901"
    titleZh := "Fixture Body Decision"
    titleEn := "Fixture Body Decision"
    level := NormLevel.nationalLaw
    enactedDate := ""
    effectiveDate := "2020-01-02"
    chinaLawPath := ""
    sections := sections }
"""


def where_source(
    name: str,
    law: str,
    article: str,
    paragraph: str,
    quotation: str,
    edition: str = "2020-01-01",
) -> str:
    """Build a where-style registered source declaration."""

    q = json.dumps(quotation, ensure_ascii=False)
    return (
        f"@[legal_source] def {name} : LawSource.SourceText where\n"
        f'  provision := ⟨.registered "{law}", "{edition}", {article}, "{paragraph}"⟩\n'
        f"  quotation := {q}\n"
    )


PENDING = """\
@[legal_source] def pendingRule : LawSource.SourceText where
  provision := ⟨.pending "rule-fixture" "Fixture Rule", "2020-01-01", 3, "1"⟩
  quotation := "待登记规则。"
"""

FAMILY_FROM = """\
@[legal_source] def familyFrom : LawSource.SourceText where
  provision := .fromFamily fixtureFamily .v2020 5 "1"
  quotation := "家族来源示例。"
"""

FAMILY_SOURCE = """\
@[legal_source] def familySource : LawSource.SourceText :=
  fixtureFamily.source .v2020 4 "1" "直接家族来源示例。"
"""

NON_NATIONAL = """\
@[legal_source] def externalRule : LawSource.SourceText where
  provision := ⟨.registered "1680", "2023-07-20", ⟨31, 0⟩, "2"⟩
  quotation := "（一）非全国法规则示例。"
"""

DERIVED = """\
@[legal_source] def derivedRule : LawSource.SourceText :=
  ⟨⟨externalRule.provision.law, "2023-07-20", .ordinary 1, "1"⟩, "间接引用规则示例。"⟩
"""


class LegalSourcePositionAuditTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        skeleton_root = self.root / "CnLawNational" / "S" / "TestFixture"
        skeleton_root.mkdir(parents=True)
        (skeleton_root / "S900.lean").write_text(SKELETON_900, encoding="utf-8")
        (skeleton_root / "S901.lean").write_text(SKELETON_901, encoding="utf-8")
        self.semantics_root = self.root / "CnLaw" / "Semantics" / "TestFixture"
        self.semantics_root.mkdir(parents=True)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write_sources(self, *snippets: str) -> None:
        text = "\n".join(snippets)
        (self.semantics_root / "Sources.lean").write_text(text, encoding="utf-8")

    def run_audit(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root), *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )

    def json_audit(self, *args: str) -> tuple[subprocess.CompletedProcess[str], dict]:
        result = self.run_audit("--json", *args)
        self.assertNotIn("Traceback", result.stderr, f"unexpected crash: {result.stderr}")
        return result, json.loads(result.stdout)

    def default_snippets(self) -> list[str]:
        return [
            where_source("exactParagraph", "cn_99_900", "1", "1", "第一款正文。"),
            where_source("exactDeepItem", "cn_99_900", "1", "1.2", "（二）第二项正文；"),
            where_source("coarseItem", "cn_99_900", "1", "1", "（二）第二项正文；"),
            where_source("missingParagraph", "cn_99_900", "1", "9", "不存在的款。"),
            where_source("missingChild", "cn_99_900", "1", "1.3", "不存在的深层项。"),
            where_source("chineseLabel", "cn_99_900", "1", "1（二）", "（二）第二项正文；"),
            where_source("rangePath", "cn_99_900", "1", "1-2", "第一款正文。第二款正文。"),
            where_source("noncanonicalOther", "cn_99_900", "1", "01", "前导零不是规范路径。"),
            where_source(
                "bodyPlaceholder",
                "cn_99_901",
                "ArticleId.body",
                "body",
                "第七届全国人民代表大会常务委员会第二次会议决定：批准示例规定。",
            ),
            where_source(
                "independentItemParagraph",
                "cn_99_901",
                "ArticleId.body",
                "6",
                "（一）高级军士示例；",
            ),
            (
                "@[legal_source] def directTupleSource : LawSource.SourceText := "
                '⟨⟨.registered "cn_99_900", "2020-01-01", 3, "1"⟩, "直接元组构造示例。"⟩\n'
            ),
            (
                "@[legal_source]\n"
                "def recordSource : LawSource.SourceText where\n"
                "  provision := {\n"
                '    law := .registered "cn_99_900"\n'
                '    edition := "2020-01-01"\n'
                "    article := .ordinary 1\n"
                '    paragraph := "2"\n'
                "  }\n"
                '  quotation := "第二款正文。"\n'
            ),
            PENDING,
            FAMILY_FROM,
            FAMILY_SOURCE,
            NON_NATIONAL,
            DERIVED,
        ]

    def test_inventory_classifies_paths_and_explicit_skips(self) -> None:
        self.write_sources(*self.default_snippets())
        result, report = self.json_audit()
        self.assertEqual(result.returncode, 0, result.stderr)

        self.assertEqual(report["skeleton"]["laws"], 2)
        self.assertEqual(report["skeleton"]["sections"], 4)
        self.assertEqual(report["declarations"]["total"], 17)
        self.assertEqual(report["declarations"]["audited_registered"], 12)
        self.assertEqual(report["declarations"]["article_failure_count"], 0)
        self.assertEqual(
            report["declarations"]["skipped"],
            {
                "pending": 1,
                "family": 2,
                "family_fromFamily": 1,
                "family_family_source": 1,
                "derived": 1,
                "non_national": 1,
                "unparsed": 0,
            },
        )

        expected_counts = {
            "canonical_paragraph": 4,  # exactParagraph + independentItemParagraph + directTupleSource + recordSource
            "exact_child_path": 1,
            "whole_article": 0,
            "coarse_item_path": 1,
            "item_path_mismatch": 0,
            "ambiguous_item_path": 0,
            "missing_paragraph": 1,
            "missing_child_path": 1,
            "body_placeholder": 1,
            "range_path": 1,
            "chinese_label": 1,
            "noncanonical_other": 1,
        }
        self.assertEqual(report["paragraph_counts"], expected_counts)

        by_name = {row["name"]: row for row in report["paragraph_findings"]}
        self.assertEqual(set(by_name), {
            "coarseItem",
            "missingParagraph",
            "missingChild",
            "chineseLabel",
            "rangePath",
            "noncanonicalOther",
            "bodyPlaceholder",
        })
        self.assertEqual(by_name["coarseItem"]["classification"], "coarse_item_path")
        self.assertEqual(by_name["coarseItem"]["expected_path"], "1.2")
        self.assertEqual(by_name["chineseLabel"]["classification"], "chinese_label")
        self.assertEqual(by_name["chineseLabel"]["expected_path"], "1.2")
        self.assertEqual(by_name["missingParagraph"]["classification"], "missing_paragraph")
        self.assertEqual(by_name["missingChild"]["classification"], "missing_child_path")
        self.assertEqual(by_name["bodyPlaceholder"]["classification"], "body_placeholder")
        self.assertEqual(by_name["rangePath"]["classification"], "range_path")
        self.assertEqual(by_name["noncanonicalOther"]["classification"], "noncanonical_other")
        # The SoldierRank-shaped （一） quote is an independent paragraph here,
        # so it is clean rather than a coarse child-path finding.
        self.assertNotIn("independentItemParagraph", by_name)
        self.assertEqual(
            {
                row["name"]
                for row in report["skipped_details"]["non_national"]
            },
            {"externalRule"},
        )

    def test_check_fails_only_on_article_level_mismatches(self) -> None:
        # Wrong article in an existing law + a national-looking law absent from
        # the skeleton are hard failures.
        wrong_article = where_source(
            "wrongArticle", "cn_99_900", "2", "1", "不存在于骨架的条文。"
        )
        missing_law = where_source(
            "missingNationalLaw", "cn_99_999", "1", "1", "骨架中不存在的全国法。"
        )
        self.write_sources(
            where_source("exactParagraph", "cn_99_900", "1", "1", "第一款正文。"),
            wrong_article,
            missing_law,
        )
        inventory, report = self.json_audit("--inventory")
        self.assertEqual(inventory.returncode, 0, inventory.stderr)
        self.assertEqual(report["declarations"]["article_failure_count"], 2)
        failures = {row["name"]: row for row in report["article_failures"]}
        self.assertEqual(failures["wrongArticle"]["failure"], "article_missing_from_skeleton")
        self.assertEqual(failures["missingNationalLaw"]["failure"], "national_law_missing_from_skeleton")
        self.assertEqual(report["declarations"]["audited_registered"], 1)

        checked, report_check = self.json_audit("--check")
        self.assertEqual(checked.returncode, 1)
        self.assertEqual(report_check["declarations"]["article_failure_count"], 2)

        # Paragraph-level findings (coarse item, missing paragraph, body
        # placeholder, SoldierRank-shaped independent paragraph) and explicit
        # skips are advisory, so --check must still pass without hard failures.
        self.write_sources(
            where_source("exactParagraph", "cn_99_900", "1", "1", "第一款正文。"),
            where_source("coarseItem", "cn_99_900", "1", "1", "（二）第二项正文；"),
            where_source("missingParagraph", "cn_99_900", "1", "9", "不存在的款。"),
            where_source("missingChild", "cn_99_900", "1", "1.3", "不存在的深层项。"),
            where_source("bodyPlaceholder", "cn_99_901", "ArticleId.body", "body", "正文占位。"),
            where_source(
                "independentItemParagraph",
                "cn_99_901",
                "ArticleId.body",
                "6",
                "（一）高级军士示例；",
            ),
            NON_NATIONAL,
            PENDING,
            FAMILY_FROM,
        )
        clean_check, clean_report = self.json_audit("--check")
        self.assertEqual(clean_check.returncode, 0, clean_check.stdout + clean_check.stderr)
        self.assertEqual(clean_report["declarations"]["article_failure_count"], 0)
        self.assertEqual(
            clean_report["paragraph_counts"]["coarse_item_path"], 1
        )
        self.assertEqual(
            clean_report["paragraph_counts"]["canonical_paragraph"], 2
        )
        self.assertNotIn("Traceback", clean_check.stderr)

    def test_inventory_is_advisory_and_unparsed_is_never_silent(self) -> None:
        invalid = (
            "@[legal_source] def brokenSource : LawSource.SourceText := 42\n"
        )
        self.write_sources(
            where_source("exactParagraph", "cn_99_900", "1", "1", "第一款正文。"),
            invalid,
        )
        inventory, report = self.json_audit()
        self.assertEqual(inventory.returncode, 0, inventory.stderr)
        self.assertEqual(report["declarations"]["skipped"]["unparsed"], 1)
        self.assertEqual(
            report["declarations"]["skipped"]["unparsed"],
            len(report["skipped_details"]["unparsed"]),
        )
        self.assertEqual(report["skipped_details"]["unparsed"][0]["name"], "brokenSource")
        checked, _ = self.json_audit("--check")
        self.assertEqual(checked.returncode, 1)

    def test_text_modes_are_readable_and_deterministic(self) -> None:
        self.write_sources(*self.default_snippets())
        first = self.run_audit("--inventory")
        second = self.run_audit("--inventory")
        self.assertEqual(first.returncode, 0)
        self.assertEqual(first.stdout, second.stdout)
        self.assertIn("Paragraph inventory", first.stdout)
        self.assertIn("[coarse_item_path]", first.stdout)
        self.assertIn("Explicitly skipped registered non-national law ids", first.stdout)
        checked = self.run_audit("--check")
        self.assertEqual(checked.returncode, 0)
        self.assertIn("PASS: no hard article-level mismatches.", checked.stdout)
        self.assertIn("Skipped explicitly:", checked.stdout)

    def test_malformed_or_missing_cn_law_ids_are_hard_failures(self) -> None:
        malformed_short = where_source(
            "malformedShort", "cn_99", "1", "1", "畸形的全国法编号。"
        )
        malformed_text = where_source(
            "malformedText", "cn_bad_id", "1", "1", "另一畸形全国法编号。"
        )
        missing_valid = where_source(
            "missingValid", "cn_99_999", "1", "1", "合法格式但骨架缺失的全国法编号。"
        )
        # Even if a malformed ``cn_`` id happens to be present in a skeleton,
        # it is still a hard national-law failure; there is no allowlist.
        malformed_present_skeleton = """\
def s_1 : Sec := ⟨"cn_bad_skeleton#art1", "cn_bad_skeleton", 1, .inForce, [("1", .inForce)], [], "fixture/bad.md", 1, 0, []⟩
def statute : Statute :=
  { id := "cn_bad_skeleton"
    titleZh := "Malformed Id Fixture"
    titleEn := "Malformed Id Fixture"
    level := NormLevel.nationalLaw
    enactedDate := ""
    effectiveDate := "2020-01-03"
    chinaLawPath := ""
    sections := sections }
"""
        (
            self.root / "CnLawNational" / "S" / "TestFixture" / "S899.lean"
        ).write_text(malformed_present_skeleton, encoding="utf-8")
        malformed_present = where_source(
            "malformedPresentInSkeleton", "cn_bad_skeleton", "1", "1", "骨架中存在的畸形编号。"
        )
        numeric_1586 = where_source(
            "numeric1586", "1586", "23", "1", "（一）非全国法数字编号。", edition="2011-01-08"
        )
        self.write_sources(
            malformed_short,
            malformed_text,
            missing_valid,
            malformed_present,
            numeric_1586,
            NON_NATIONAL,
        )

        inventory, report = self.json_audit("--inventory")
        self.assertEqual(inventory.returncode, 0, inventory.stderr)
        self.assertEqual(report["skeleton"]["laws"], 3)
        self.assertEqual(report["declarations"]["article_failure_count"], 4)
        self.assertEqual(report["declarations"]["audited_registered"], 0)
        failures = {row["name"]: row for row in report["article_failures"]}
        self.assertEqual(
            set(failures),
            {"malformedShort", "malformedText", "missingValid", "malformedPresentInSkeleton"},
        )
        self.assertEqual(failures["malformedShort"]["failure"], "malformed_national_law_id")
        self.assertEqual(failures["malformedText"]["failure"], "malformed_national_law_id")
        self.assertEqual(
            failures["malformedPresentInSkeleton"]["failure"],
            "malformed_national_law_id",
        )
        self.assertEqual(
            failures["missingValid"]["failure"], "national_law_missing_from_skeleton"
        )
        self.assertEqual(report["declarations"]["skipped"]["non_national"], 2)
        self.assertEqual(
            {row["name"] for row in report["skipped_details"]["non_national"]},
            {"numeric1586", "externalRule"},
        )
        self.assertEqual(
            {
                row["law"]
                for row in report["skipped_details"]["non_national"]
            },
            {"1586", "1680"},
        )

        checked, check_report = self.json_audit("--check")
        self.assertEqual(checked.returncode, 1)
        self.assertEqual(check_report["declarations"]["article_failure_count"], 4)

    def test_duplicate_item_ordinals_use_declared_parent_then_ambiguity(self) -> None:
        # Article 4 records both [1, 1] and [2, 1].  Both paragraphs have an
        # item (一); the declared numeric parent must be preferred.
        quote = "（一）同一条内重复项号示例；"
        self.write_sources(
            where_source("parentOne", "cn_99_900", "4", "1", quote),
            where_source("parentTwo", "cn_99_900", "4", "2", quote),
            where_source("exactUnderParentOne", "cn_99_900", "4", "1.1", quote),
            where_source("wholeArticleAmbiguous", "cn_99_900", "4", "0", quote),
        )
        inventory, report = self.json_audit("--inventory")
        self.assertEqual(inventory.returncode, 0, inventory.stderr)
        self.assertEqual(report["paragraph_counts"]["coarse_item_path"], 2)
        self.assertEqual(report["paragraph_counts"]["exact_child_path"], 1)
        self.assertEqual(report["paragraph_counts"]["ambiguous_item_path"], 1)
        self.assertEqual(report["paragraph_counts"]["whole_article"], 0)
        self.assertEqual(report["paragraph_counts"]["canonical_paragraph"], 0)

        by_name = {row["name"]: row for row in report["paragraph_findings"]}
        self.assertEqual(set(by_name), {"parentOne", "parentTwo", "wholeArticleAmbiguous"})
        self.assertNotIn("exactUnderParentOne", by_name)
        self.assertEqual(by_name["parentOne"]["classification"], "coarse_item_path")
        self.assertEqual(by_name["parentOne"]["expected_path"], "1.1")
        self.assertEqual(by_name["parentOne"]["candidate_paths"], ["1.1"])
        self.assertEqual(by_name["parentTwo"]["classification"], "coarse_item_path")
        self.assertEqual(by_name["parentTwo"]["expected_path"], "2.1")
        self.assertEqual(by_name["parentTwo"]["candidate_paths"], ["2.1"])
        self.assertEqual(
            by_name["wholeArticleAmbiguous"]["classification"], "ambiguous_item_path"
        )
        self.assertIsNone(by_name["wholeArticleAmbiguous"]["expected_path"])
        self.assertEqual(
            by_name["wholeArticleAmbiguous"]["candidate_paths"], ["1.1", "2.1"]
        )
        self.assertIn("1.1, 2.1", by_name["wholeArticleAmbiguous"]["detail"])

        # All of these are advisory paragraph classifications, not hard
        # article-level failures.
        checked = self.run_audit("--check")
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        self.assertIn("PASS: no hard article-level mismatches.", checked.stdout)

        text_inventory = self.run_audit("--inventory")
        self.assertEqual(text_inventory.returncode, 0)
        self.assertIn("[ambiguous_item_path]", text_inventory.stdout)
        self.assertIn("candidates=1.1,2.1", text_inventory.stdout)


if __name__ == "__main__":
    unittest.main()
