"""Unit tests for scripts/check_mapping_docs.py."""
from __future__ import annotations

import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_mapping_docs as mapping_docs  # noqa: E402


class MappingDocsScanTests(unittest.TestCase):
    def test_flags_chinese_role_and_task_residue(self) -> None:
        source = (
            "相关复核交由本专题协调者处理：\n"
            "建模边界：本任务提供的条文依据仅含《禁毒法》。\n"
        )
        findings = mapping_docs.scan_markdown("docs/mapping/demo.md", source)
        self.assertEqual(
            [(finding.line, finding.rule) for finding in findings],
            [(1, "协调者"), (2, "任务提供/给定")],
        )
        self.assertEqual(findings[0].path, "docs/mapping/demo.md")
        self.assertIn("相关复核交由本专题协调者处理", findings[0].snippet)

    def test_flags_additional_chinese_coordination_and_task_source_phrases(self) -> None:
        source = (
            "全局登记与复核由主协调流程完成。\n"
            "规则接入内核后由主协调对话办理。\n"
            "条文引文采用任务给定的 2026-12-15 文本核对口径。\n"
            "（任务仅提供第15–24条，未另行引用。）\n"
            "所有引文和模型均只使用所给 2018-10-26 文本。\n"
            "提示词与内部工作流不应出现在公开映射文档中。\n"
        )
        findings = mapping_docs.scan_markdown("docs/mapping/demo.md", source)
        self.assertEqual(
            [(finding.line, finding.rule) for finding in findings],
            [
                (1, "主协调流程/对话"),
                (2, "主协调流程/对话"),
                (3, "任务提供/给定"),
                (4, "任务提供/给定"),
                (5, "所给…文本/条文"),
                (6, "提示词"),
                (6, "内部工作流"),
            ],
        )

    def test_flags_mcp_and_english_coordinator_role_phrase(self) -> None:
        source = (
            "Use MCP tools for follow-up.\n"
            "MCP协议仅用于内部处理。\n"
            "Subsequent review registration is reserved for the coordinator.\n"
            "The coordinator runs the gates serially.\n"
            "The rule requires registration by the coordinating task.\n"
            "Review remains the job of the coordinating workflow.\n"
            "and the public search performed for this task.\n"
            "Quotations follow the task's 2026-12-15 verification baseline.\n"
            "Only Arts. 15–24 are covered because the task supplies only those articles.\n"
            "The model relies on the supplied statutory text.\n"
            "All quotations use only the supplied 2018-10-26 text.\n"
            "Articles 58–64 come from the current text supplied with the task.\n"
        )
        findings = mapping_docs.scan_markdown("docs/en/mapping/demo.md", source)
        self.assertEqual(
            [(finding.line, finding.rule) for finding in findings],
            [
                (1, "MCP"),
                (2, "MCP"),
                (3, "the coordinator"),
                (4, "the coordinator"),
                (5, "coordinating task/workflow"),
                (6, "coordinating task/workflow"),
                (7, "this task"),
                (8, "the task's"),
                (9, "the task supplies/provides"),
                (10, "supplied … text"),
                (11, "supplied … text"),
                (12, "supplied with the task"),
            ],
        )

    def test_ignores_identifiers_and_ordinary_words(self) -> None:
        source = (
            "The theorem `deputy_art46_township_lacks_standing_committee_coordinator` proves the gap.\n"
            "The committee coordinator and MCPServer and mcp are ordinary words here.\n"
            "A task and a coordinating role are not residue wording.\n"
            "The task authority, supplied contractual facts, and the task of legal interpretation remain.\n"
            "The model does not infer that coordinating inspections supplies legal authority.\n"
            "Review coordination and Review task: remain neutral labels.\n"
            "- Task: JG9.\n"
            "任务性质、任务：JG9、给定货值、所给序列非空、供给义务与协调机制均是合法表述。\n"
        )
        self.assertEqual(mapping_docs.scan_markdown("docs/mapping/demo.md", source), [])

    def test_ignores_fenced_inline_code_and_html_comments(self) -> None:
        source = (
            "前言\n"
            "```markdown\n"
            "协调者 MCP 任务提供\n"
            "```\n"
            "~~~text\n"
            "the coordinator\n"
            "~~~\n"
            "正文使用 `协调者`、`` `MCP` `` 与 `the coordinator` 作为占位说明。\n"
            "<!-- 协调者\n"
            "MCP 任务提供 -->\n"
            "正文含任务提供。\n"
        )
        findings = mapping_docs.scan_markdown("docs/mapping/demo.md", source)
        self.assertEqual([(finding.line, finding.rule) for finding in findings], [(11, "任务提供/给定")])

    def test_reports_multiple_rules_on_the_same_line(self) -> None:
        source = "本任务提供；协调者办理；MCP 工具。\n"
        findings = mapping_docs.scan_markdown("docs/mapping/demo.md", source)
        self.assertEqual(
            [(finding.line, finding.rule) for finding in findings],
            [(1, "协调者"), (1, "任务提供/给定"), (1, "MCP")],
        )

    def test_masks_inside_unclosed_fence_through_end_of_file(self) -> None:
        source = "正文\n```\n协调者\n任务提供\n"
        self.assertEqual(mapping_docs.scan_markdown("docs/mapping/demo.md", source), [])

    def test_repository_mapping_docs_have_no_internal_residue(self) -> None:
        root = Path(__file__).resolve().parents[2]
        paths = mapping_docs.mapping_files(root)
        self.assertGreater(len(paths), 1000)
        findings = []
        for full_path in paths:
            rel_path = full_path.relative_to(root).as_posix()
            findings.extend(mapping_docs.scan_markdown(rel_path, full_path.read_text(encoding="utf-8")))
        self.assertEqual(findings, [])


class MappingDocsCliTests(unittest.TestCase):
    def run_cli(self, root: Path, argv: list[str]) -> tuple[int, str]:
        output = io.StringIO()
        with patch.object(mapping_docs, "ROOT", root), contextlib.redirect_stdout(output):
            status = mapping_docs.main(argv)
        return status, output.getvalue()

    def test_inventory_and_files_modes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            zh = root / "docs/mapping/civil-commercial/demo.md"
            en = root / "docs/en/mapping/administrative/demo.md"
            zh.parent.mkdir(parents=True)
            en.parent.mkdir(parents=True)
            zh.write_text("正文含协调者。\n", encoding="utf-8")
            en.write_text("Use MCP tools.\n", encoding="utf-8")

            status, output = self.run_cli(root, ["--inventory"])
            self.assertEqual(status, 0)
            self.assertIn("DEBT docs/mapping/civil-commercial/demo.md:1", output)
            self.assertIn("DEBT docs/en/mapping/administrative/demo.md:1", output)
            self.assertIn("2 file(s) scanned, 2 legacy debt item(s)", output)

            status, output = self.run_cli(root, ["--files", "docs/mapping/civil-commercial/demo.md"])
            self.assertEqual(status, 1)
            self.assertIn("ERROR docs/mapping/civil-commercial/demo.md:1", output)
            self.assertIn("FAILED: 1 internal-workflow residue item(s)", output)

            zh.write_text("正文不含残留。\n", encoding="utf-8")
            en.write_text("Clean prose.\n", encoding="utf-8")
            status, output = self.run_cli(root, ["--inventory"])
            self.assertEqual(status, 0)
            self.assertIn("0 legacy debt item(s)", output)
            status, output = self.run_cli(root, ["--files", str(zh), str(en)])
            self.assertEqual(status, 0)
            self.assertIn("0 blocking issue(s)", output)
            with self.assertRaises(FileNotFoundError):
                self.run_cli(root, ["--files", "docs/mapping/missing.md"])

    def test_inventory_uses_only_markdown_under_both_mapping_trees(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for rel in (
                "docs/mapping/zh/a.md",
                "docs/en/mapping/en/b.md",
                "docs/mapping/ignore.txt",
                "docs/other/ignore.md",
            ):
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("协调者\n", encoding="utf-8")
            status, output = self.run_cli(root, ["--inventory"])
            self.assertEqual(status, 0)
            self.assertIn("2 file(s) scanned", output)
            self.assertIn("docs/mapping/zh/a.md:1", output)
            self.assertIn("docs/en/mapping/en/b.md:1", output)
            self.assertNotIn("ignore", output)

    def test_check_topic_without_base_is_noop(self) -> None:
        status, output = self.run_cli(mapping_docs.ROOT, ["--check-topic"])
        self.assertEqual(status, 0)
        self.assertIn("skipped", output)


class MappingDocsIncrementalCliTests(unittest.TestCase):
    def run_git(self, cwd: Path, *args: str) -> str:
        return subprocess.check_output(
            ["git", *args], cwd=cwd, text=True, encoding="utf-8"
        ).strip()

    def write_and_commit(self, repo: Path, rel: str, text: str, message: str) -> None:
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        self.run_git(repo, "add", "--", rel)
        self.run_git(repo, "commit", "-m", message)

    def test_check_topic_flags_only_newly_added_or_modified_residue_lines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            self.run_git(repo, "init")
            self.run_git(repo, "config", "user.email", "test@example.invalid")
            self.run_git(repo, "config", "user.name", "Test")
            rel = "docs/mapping/civil-commercial/demo.md"
            self.write_and_commit(
                repo,
                rel,
                "Legal prose line.\n相关复核交由协调者处理。\nAnother legal prose line.\n",
                "base",
            )
            base = self.run_git(repo, "rev-parse", "HEAD")

            # Editing an unrelated line in a file with legacy residue must not fail.
            self.write_and_commit(
                repo,
                rel,
                "Updated legal prose line.\n相关复核交由协调者处理。\nAnother legal prose line.\n",
                "edit unrelated line",
            )
            output = io.StringIO()
            with patch.object(mapping_docs, "ROOT", repo), contextlib.redirect_stdout(output):
                self.assertEqual(mapping_docs.main(["--check-topic", "--base", base]), 0)

            # Adding a new residue line must fail with the exact line number.
            self.write_and_commit(
                repo,
                rel,
                "Updated legal prose line.\n相关复核交由协调者处理。\nAnother legal prose line.\nUse MCP tools.\n",
                "add residue line",
            )
            output = io.StringIO()
            with patch.object(mapping_docs, "ROOT", repo), contextlib.redirect_stdout(output):
                self.assertEqual(mapping_docs.main(["--check-topic", "--base", base]), 1)
            self.assertIn(f"ERROR {rel}:4", output.getvalue())
            self.assertIn("'MCP'", output.getvalue())

            # A new English mapping document with residue is caught too.
            self.write_and_commit(
                repo,
                "docs/en/mapping/demo.md",
                "Clean line.\nThe coordinator runs the gates.\n",
                "add English residue",
            )
            output = io.StringIO()
            with patch.object(mapping_docs, "ROOT", repo), contextlib.redirect_stdout(output):
                self.assertEqual(mapping_docs.main(["--check-topic", "--base", base]), 1)
            self.assertIn("ERROR docs/en/mapping/demo.md:2", output.getvalue())

            # Fixing the residue lines passes; code spans and comments stay exempt.
            self.write_and_commit(
                repo,
                rel,
                "Updated legal prose line.\n相关复核登记见公开协作看板。\nAnother legal prose line.\n"
                "Use `MCP` only as an example identifier.\n",
                "fix residue",
            )
            self.write_and_commit(
                repo,
                "docs/en/mapping/demo.md",
                "Clean line.\nThe review runs serially. `the coordinator` is a quoted example.\n",
                "fix English residue",
            )
            output = io.StringIO()
            with patch.object(mapping_docs, "ROOT", repo), contextlib.redirect_stdout(output):
                self.assertEqual(mapping_docs.main(["--check-topic", "--base", base]), 0)
            self.assertIn("0 blocking issue(s)", output.getvalue())

    def test_check_topic_ignores_files_outside_mapping_trees(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            self.run_git(repo, "init")
            self.run_git(repo, "config", "user.email", "test@example.invalid")
            self.run_git(repo, "config", "user.name", "Test")
            self.write_and_commit(repo, "docs/mapping/demo.md", "Clean base.\n", "base")
            base = self.run_git(repo, "rev-parse", "HEAD")
            self.write_and_commit(repo, "docs/other.md", "协调者 MCP 任务提供\n", "outside scope")
            output = io.StringIO()
            with patch.object(mapping_docs, "ROOT", repo), contextlib.redirect_stdout(output):
                self.assertEqual(mapping_docs.main(["--check-topic", "--base", base]), 0)
            self.assertIn("passed", output.getvalue())

    def test_check_topic_with_changed_clean_mapping_file_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            self.run_git(repo, "init")
            self.run_git(repo, "config", "user.email", "test@example.invalid")
            self.run_git(repo, "config", "user.name", "Test")
            self.write_and_commit(repo, "docs/mapping/demo.md", "Clean base.\n", "base")
            base = self.run_git(repo, "rev-parse", "HEAD")
            self.write_and_commit(repo, "docs/mapping/demo.md", "Clean updated prose.\n", "clean edit")
            output = io.StringIO()
            with patch.object(mapping_docs, "ROOT", repo), contextlib.redirect_stdout(output):
                self.assertEqual(mapping_docs.main(["--check-topic", "--base", base]), 0)
            self.assertIn("1 file(s) scanned", output.getvalue())


if __name__ == "__main__":
    unittest.main()
