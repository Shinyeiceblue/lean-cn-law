#!/usr/bin/env python3
"""Guardrail against internal workflow or prompt residue in public mapping docs.

Scans `docs/mapping/**/*.md` and `docs/en/mapping/**/*.md` for wording that
belongs to internal task orchestration or prompt provenance rather than public
legal documentation: Chinese role/task phrases ("协调者", "主协调流程",
"任务提供", "任务给定", "所给…文本/条文", "提示词"), standalone "MCP" tooling
references, and English task/coordination phrases ("the coordinator",
"coordinating task/workflow", "this task", "the task's", "the task supplies",
"supplied … text", "supplied with the task").

Fenced code blocks, inline code spans, and HTML comments are masked before
matching so theorem/definition identifiers and code examples do not trigger
false positives. Findings report original 1-based line numbers.

Project-board links, legal uses of "task"/"supply" (for example task
authority or supply obligations), and legacy task-ID headings such as
`Task: JG9` / `任务：JG9` are outside this narrow residue check.

Usage:
  python3 scripts/check_mapping_docs.py --check-topic --base origin/main
  python3 scripts/check_mapping_docs.py --inventory
  python3 scripts/check_mapping_docs.py --files docs/mapping/civil-commercial/broker-report.md
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MAPPING_DIRS = ("docs/mapping", "docs/en/mapping")

FENCE_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})(.*)$")
INLINE_CODE_RE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)

# One finding per rule per prose line. Patterns target internal roles and
# task wording, not ordinary legal vocabulary or code identifiers.
RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("协调者", re.compile(r"协调者")),
    ("主协调流程/对话", re.compile(r"主协调(?:流程|对话|任务|者)")),
    ("任务提供/给定", re.compile(r"任务(?:仅|所)?(?:提供|给定)")),
    ("所给…文本/条文", re.compile(r"所给(?:的)?[^。\n；;]{0,24}(?:文本|条文)")),
    ("提示词", re.compile(r"提示词")),
    ("内部工作流", re.compile(r"内部工作流")),
    ("MCP", re.compile(r"(?<![A-Za-z0-9_])MCP(?![A-Za-z0-9_])")),
    ("the coordinator", re.compile(r"\bthe\s+coordinator\b", re.IGNORECASE)),
    ("coordinating task/workflow", re.compile(r"\bcoordinating\s+(?:task|workflow)\b", re.IGNORECASE)),
    ("this task", re.compile(r"\bthis task\b", re.IGNORECASE)),
    ("the task's", re.compile(r"\bthe task['’]s\b", re.IGNORECASE)),
    (
        "the task supplies/provides",
        re.compile(r"\bthe task\s+(?:supplies|provides|gives|specifies)\b", re.IGNORECASE),
    ),
    ("supplied with the task", re.compile(r"\bsupplied\s+with\s+the\s+task\b", re.IGNORECASE)),
    (
        "supplied … text",
        re.compile(
            r"\bsupplied\s+(?:(?:statutory|statute|official|current|amended|\d{4}-\d{2}-\d{2})\s+){0,2}text\b",
            re.IGNORECASE,
        ),
    ),
)


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    rule: str
    snippet: str


def _blank(text: str) -> str:
    """Replace non-newline characters with spaces to preserve line numbers."""
    return "".join("\n" if char == "\n" else " " for char in text)


def _mask_inline_code(line: str) -> str:
    return INLINE_CODE_RE.sub(lambda match: " " * len(match.group(0)), line)


def mask_non_prose(source: str) -> str:
    """Mask Markdown code blocks, inline code spans, and HTML comments."""
    masked_lines: list[str] = []
    fence: tuple[str, int] | None = None
    for raw_line in source.splitlines(keepends=True):
        ending = "\r\n" if raw_line.endswith("\r\n") else "\n" if raw_line.endswith("\n") else ""
        line = raw_line[: len(raw_line) - len(ending)] if ending else raw_line
        fence_match = FENCE_RE.match(line)
        if fence is None:
            if fence_match:
                marker = fence_match.group(1)
                fence = (marker[0], len(marker))
                masked_lines.append(ending or "\n")
                continue
            masked_lines.append(_mask_inline_code(line) + ending)
        else:
            if (
                fence_match
                and fence_match.group(1)[0] == fence[0]
                and len(fence_match.group(1)) >= fence[1]
                and not fence_match.group(2).strip()
            ):
                fence = None
            masked_lines.append("\n" if ending else "")
    masked = "".join(masked_lines)
    return HTML_COMMENT_RE.sub(lambda match: _blank(match.group(0)), masked)


def scan_markdown(rel_path: str, source: str, target_lines: set[int] | None = None) -> list[Finding]:
    """Scan one Markdown mapping document for internal workflow residue."""
    masked = mask_non_prose(source)
    original_lines = source.splitlines()
    findings: list[Finding] = []
    for lineno, line in enumerate(masked.splitlines(), start=1):
        if target_lines is not None and lineno not in target_lines:
            continue
        if not line.strip():
            continue
        original = original_lines[lineno - 1] if lineno <= len(original_lines) else line
        snippet = " ".join(original.split())[:120]
        for rule, pattern in RULES:
            if pattern.search(line):
                findings.append(Finding(rel_path, lineno, rule, snippet))
    return findings


def mapping_files(root: Path | None = None) -> list[Path]:
    """Return Markdown mapping documents in deterministic order."""
    base = ROOT if root is None else root
    paths: list[Path] = []
    for rel_dir in MAPPING_DIRS:
        directory = base / rel_dir
        if directory.is_dir():
            paths.extend(sorted(path for path in directory.rglob("*.md") if path.is_file()))
    return sorted(paths, key=lambda path: path.relative_to(base).as_posix())


def added_lines_by_file(base: str) -> dict[str, set[int]]:
    """Collect newly added/modified line numbers under mapping docs vs base."""
    diff = subprocess.check_output(
        [
            "git",
            "diff",
            "--unified=0",
            "--no-renames",
            "--diff-filter=ACMR",
            base,
            "HEAD",
            "--",
            *MAPPING_DIRS,
        ],
        cwd=ROOT,
        text=True,
        encoding="utf-8",
    )
    changed: dict[str, set[int]] = {}
    current_file: str | None = None
    hunk_re = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            candidate = line[6:]
            current_file = candidate if candidate.endswith(".md") else None
            if current_file is not None:
                changed.setdefault(current_file, set())
        elif current_file is not None:
            match = hunk_re.match(line)
            if match:
                start = int(match.group(1))
                count = int(match.group(2)) if match.group(2) is not None else 1
                for lineno in range(start, start + count):
                    changed[current_file].add(lineno)
    return {path: lines for path, lines in changed.items() if lines}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--check-topic",
        action="store_true",
        help="fail on newly added/modified residue lines in mapping docs vs --base (no-op without --base)",
    )
    mode.add_argument(
        "--inventory",
        action="store_true",
        help="advisory scan of all existing docs/mapping/**/*.md and docs/en/mapping/**/*.md files",
    )
    mode.add_argument(
        "--files",
        nargs="+",
        help="check specific Markdown files (fails on any residue finding)",
    )
    parser.add_argument("--base", help="Git base commit/ref for --check-topic")
    args = parser.parse_args(argv)

    findings: list[Finding] = []
    scanned_files = 0

    if args.check_topic:
        if not args.base:
            print("Mapping-docs residue check skipped (no --base provided; push/main mode).")
            return 0
        changed = added_lines_by_file(args.base)
        if not changed:
            print("Mapping-docs residue check passed (no modified mapping documentation lines).")
            return 0
        for rel_path, lines in sorted(changed.items()):
            full_path = ROOT / rel_path
            if not full_path.is_file():
                continue
            scanned_files += 1
            findings.extend(scan_markdown(rel_path, full_path.read_text(encoding="utf-8"), lines))
    elif args.inventory:
        for full_path in mapping_files():
            rel_path = full_path.relative_to(ROOT).as_posix()
            scanned_files += 1
            findings.extend(scan_markdown(rel_path, full_path.read_text(encoding="utf-8")))
    else:
        for raw_path in args.files:
            full_path = Path(raw_path)
            if not full_path.is_absolute():
                full_path = ROOT / full_path
            if not full_path.is_file():
                raise FileNotFoundError(f"File not found: {raw_path}")
            try:
                rel_path = full_path.resolve().relative_to(ROOT.resolve()).as_posix()
            except ValueError:
                rel_path = full_path.resolve().as_posix()
            scanned_files += 1
            findings.extend(scan_markdown(rel_path, full_path.read_text(encoding="utf-8")))

    for finding in findings:
        tag = "DEBT" if args.inventory else "ERROR"
        print(
            f"{tag} {finding.path}:{finding.line}: internal-workflow residue "
            f"{finding.rule!r} -> {finding.snippet}"
        )

    if findings and not args.inventory:
        print(
            f"\nMapping-docs residue check FAILED: {len(findings)} internal-workflow "
            f"residue item(s) across {scanned_files} file(s).\n"
            "Fix: replace internal role/task wording with public wording (cite the officially "
            "published text and the public collaboration board)."
        )
        return 1

    print(
        f"Mapping-docs residue check passed ({scanned_files} file(s) scanned, "
        f"{len(findings)} {'legacy debt item(s)' if args.inventory else 'blocking issue(s)'})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
