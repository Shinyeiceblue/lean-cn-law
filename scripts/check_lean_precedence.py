#!/usr/bin/env python3
"""Guard against Lean 4 ``↔`` / ``∧`` / ``∨`` precedence traps in CnLaw.

Lean 4 declares ``↔`` at precedence 20 (non-associative), ``∨`` at precedence
30, and ``∧`` at precedence 35.  Consequently::

    A ↔ B ∧ (C ↔ D)

is parsed as::

    A ↔ (B ∧ (C ↔ D))

That parse is easy to mistake for the conjunction ``(A ↔ B) ∧ (C ↔ D)``.
This checker therefore reports a *grouping candidate* when, in one logical
segment, a direct ``↔`` has a right-hand side that combines a direct
``∧``/``∨`` with a parenthesized nested ``↔``.  It deliberately accepts the
ordinary forms ``P ↔ (Q ∧ R)`` and ``P ↔ Q ∧ R`` and the explicitly grouped
forms ``(P ↔ Q) ∧ (R ↔ S)`` and ``P ↔ (Q ∧ (R ↔ S))``.

A finding is not proof of a semantic bug: ``A ↔ (B ∧ (C ↔ D))`` is itself
well-formed.  The required fix is to make the intended grouping explicit:
parenthesize the whole RHS to preserve the current parse, or parenthesize the
equivalences separately if a conjunction/disjunction was intended.

Comments (including nested block comments), strings (including raw strings),
character literals, and quoted identifiers are masked before scanning while
preserving character offsets and line breaks.

Default repository scope is canonical Lean source under ``CnLaw`` plus
``CnLaw.lean``.  Generated/draft preflight files under ``results`` are excluded
from the default inventory; use ``--scope all`` or ``--files`` for an explicit
whole-repository audit.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

IFF = "↔"
CONJ = "∧"
DISJ = "∨"
AND_OR = frozenset((CONJ, DISJ))

OPEN_TO_CLOSE = {"(": ")", "[": "]", "{": "}", "⟨": "⟩", "‹": "›"}
CLOSE_CHARS = frozenset(OPEN_TO_CLOSE.values())
RAW_STRING_RE = re.compile(r'r(#*)"')
HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")

INLINE_BOUNDARY_WORDS = frozenset(
    {
        "by",
        "then",
        "else",
        "do",
        "where",
        "with",
        "fun",
        "from",
        "if",
        "have",
        "show",
        "match",
    }
)

LINE_BOUNDARY_WORDS = INLINE_BOUNDARY_WORDS | frozenset(
    {
        "theorem",
        "lemma",
        "def",
        "abbrev",
        "example",
        "instance",
        "structure",
        "inductive",
        "class",
        "axiom",
        "opaque",
        "namespace",
        "section",
        "end",
        "open",
        "variable",
        "universe",
        "set_option",
        "attribute",
        "private",
        "protected",
        "noncomputable",
        "partial",
        "unsafe",
        "scoped",
        "local",
        "mutual",
        "elab",
        "macro",
        "syntax",
        "notation",
        "infix",
        "infixl",
        "infixr",
        "prefix",
        "postfix",
        "macro_rules",
        "initialize",
        "builtin_initialize",
        "deriving",
        "change",
        "suffices",
        "exact",
        "refine",
        "apply",
        "rw",
        "simp",
        "omega",
        "decide",
        "cases",
        "constructor",
        "intro",
        "unfold",
        "let",
        "calc",
        "first",
        "all_goals",
        "try",
        "repeat",
        "clear",
        "rename",
        "induction",
        "rfl",
        "sorry",
        "admit",
    }
)


@dataclass(frozen=True)
class Finding:
    """One high-precision mixed-precedence grouping candidate."""

    path: str
    start_line: int
    end_line: int
    direct_ops: str
    snippet: str

    @property
    def line(self) -> int:
        return self.start_line


class _Group:
    __slots__ = (
        "open_char",
        "open_pos",
        "close_pos",
        "parent",
        "children",
        "ops",
        "boundaries",
        "contains_iff",
    )

    def __init__(
        self,
        open_char: str | None,
        open_pos: int,
        close_pos: int | None,
        parent: _Group | None,
    ) -> None:
        self.open_char = open_char
        self.open_pos = open_pos
        self.close_pos = close_pos
        self.parent = parent
        self.children: list[_Group] = []
        self.ops: list[tuple[str, int]] = []
        self.boundaries: list[int] = []
        self.contains_iff = False


def _identifier_char(char: str) -> bool:
    return char.isalnum() or char in "_'"


def _char_literal_end(source: str, start: int) -> int | None:
    """Return the end offset of a Lean character literal at ``start``."""
    n = len(source)
    i = start + 1
    if i >= n or source[i] in "'\r\n":
        return None
    if source[i] == "\\":
        i += 2
        # Covers common escapes and unicode escapes such as '\u{1F600}'.
        while i < n and i - start <= 20 and source[i] not in "'\r\n":
            i += 1
    else:
        i += 1
    if i < n and source[i] == "'":
        return i + 1
    return None


def mask_lean_source(source: str) -> str:
    """Mask comments, strings, chars, and quoted identifiers, preserving offsets."""
    chars = list(source)
    n = len(source)

    def blank(start: int, end: int) -> None:
        end = min(end, n)
        for index in range(start, end):
            if chars[index] not in "\r\n":
                chars[index] = " "

    i = 0
    while i < n:
        char = source[i]
        nxt = source[i + 1] if i + 1 < n else ""

        if char == "-" and nxt == "-":
            end = i + 2
            while end < n and source[end] not in "\r\n":
                end += 1
            blank(i, end)
            i = end
            continue

        if char == "/" and nxt == "-":
            depth = 1
            end = i + 2
            while end < n and depth:
                if source.startswith("/-", end):
                    depth += 1
                    end += 2
                elif source.startswith("-/", end):
                    depth -= 1
                    end += 2
                else:
                    end += 1
            blank(i, end)
            i = end
            continue

        if char == '"':
            end = i + 1
            while end < n:
                if source[end] == "\\":
                    end += 2
                elif source[end] == '"':
                    end += 1
                    break
                else:
                    end += 1
            blank(i, end)
            i = end
            continue

        if char == "r" and (i == 0 or not _identifier_char(source[i - 1])):
            raw_match = RAW_STRING_RE.match(source, i)
            if raw_match:
                end_delimiter = '"' + raw_match.group(1)
                end = source.find(end_delimiter, raw_match.end())
                end = n if end < 0 else end + len(end_delimiter)
                blank(i, end)
                i = end
                continue

        if char == "«":
            end = source.find("»", i + 1)
            end = n if end < 0 else end + 1
            blank(i, end)
            i = end
            continue

        if char == "'" and (i == 0 or not _identifier_char(source[i - 1])):
            end = _char_literal_end(source, i)
            if end is not None:
                blank(i, end)
                i = end
                continue

        i += 1

    return "".join(chars)


def _is_first_nonspace(text: str, position: int) -> bool:
    line_start = text.rfind("\n", 0, position) + 1
    return not text[line_start:position].strip()


def _parse_groups(masked: str) -> _Group:
    root = _Group(None, 0, len(masked), None)
    stack = [root]
    n = len(masked)
    i = 0

    while i < n:
        char = masked[i]

        if char in OPEN_TO_CLOSE:
            child = _Group(char, i, None, stack[-1])
            stack[-1].children.append(child)
            stack.append(child)
            i += 1
            continue

        if char in CLOSE_CHARS:
            if len(stack) > 1 and OPEN_TO_CLOSE[stack[-1].open_char] == char:
                stack[-1].close_pos = i
                stack.pop()
            i += 1
            continue

        if masked.startswith(":=", i) or masked.startswith("=>", i):
            stack[-1].boundaries.append(i + 2)
            i += 2
            continue

        if (
            char == ":"
            and not masked.startswith("::", i)
            and not (i > 0 and masked[i - 1] == ":")
            and not masked.startswith(":>", i)
        ):
            stack[-1].boundaries.append(i + 1)
            i += 1
            continue

        if masked.startswith("<->", i):
            stack[-1].ops.append((IFF, i))
            i += 3
            continue

        if masked.startswith("/\\", i):
            stack[-1].ops.append((CONJ, i))
            i += 2
            continue

        if masked.startswith("\\/", i):
            stack[-1].ops.append((DISJ, i))
            i += 2
            continue

        if char == IFF or char in AND_OR:
            stack[-1].ops.append((char, i))
            i += 1
            continue

        if char in ",;|·":
            stack[-1].boundaries.append(i + 1)
            i += 1
            continue

        if char == "#" and _is_first_nonspace(masked, i):
            stack[-1].boundaries.append(i)
            i += 1
            continue

        if char.isalpha() or char == "_":
            end = i + 1
            while end < n and (masked[end].isalnum() or masked[end] in "_'"):
                end += 1
            word = masked[i:end]
            previous = masked[i - 1] if i > 0 else ""
            if previous not in ".'" and not _identifier_char(previous):
                if word in INLINE_BOUNDARY_WORDS or (
                    word in LINE_BOUNDARY_WORDS and _is_first_nonspace(masked, i)
                ):
                    stack[-1].boundaries.append(i)
            i = end
            continue

        i += 1

    for group in stack[1:]:
        if group.close_pos is None:
            group.close_pos = n
    return root


def _mark_contains_iff(group: _Group) -> bool:
    found = any(operator == IFF for operator, _ in group.ops)
    for child in group.children:
        if _mark_contains_iff(child):
            found = True
    group.contains_iff = found
    return found


def _line_starts(source: str) -> list[int]:
    starts = [0]
    for index, char in enumerate(source):
        if char == "\n":
            starts.append(index + 1)
    return starts


def _line_number(starts: list[int], position: int) -> int:
    return bisect_right(starts, position)


def _collapse(text: str, limit: int = 300) -> str:
    collapsed = re.sub(r"\s+", " ", text).strip()
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 1].rstrip() + "…"


def _trim_segment_end(masked: str, start: int, end: int) -> int:
    """Trim whitespace and the separator owned by the start cut of the next segment."""
    while end > start and masked[end - 1].isspace():
        end -= 1
    if end - start >= 2 and masked[end - 2 : end] in (":=", "=>"):
        end -= 2
    elif end > start and masked[end - 1] in ",;:|·":
        end -= 1
    elif (
        end > start
        and masked[end - 1] == ":"
        and not (end >= 2 and masked[end - 2] == ":")
    ):
        end -= 1
    while end > start and masked[end - 1].isspace():
        end -= 1
    return end


def scan_source(
    rel_path: str,
    source: str,
    target_lines: set[int] | None = None,
) -> list[Finding]:
    """Scan one Lean source string for strict precedence grouping candidates."""
    if IFF not in source and "<->" not in source:
        return []
    masked = mask_lean_source(source)
    root = _parse_groups(masked)
    _mark_contains_iff(root)
    starts = _line_starts(source)
    findings: list[Finding] = []
    seen: set[tuple[int, int, str, str]] = set()
    stack = [root]

    while stack:
        group = stack.pop()
        stack.extend(reversed(group.children))
        close_pos = group.close_pos if group.close_pos is not None else len(masked)
        boundaries = sorted(
            {
                position
                for position in (*group.boundaries, group.open_pos, close_pos)
                if group.open_pos <= position <= close_pos
            }
        )

        for segment_start, segment_end in zip(boundaries, boundaries[1:]):
            if segment_end <= segment_start:
                continue
            segment_ops = [
                (operator, position)
                for operator, position in group.ops
                if segment_start <= position < segment_end
            ]
            iff_positions = [
                position for operator, position in segment_ops if operator == IFF
            ]
            if not iff_positions:
                continue

            qualifying_iff: int | None = None
            for iff_pos in iff_positions:
                has_andor_rhs = any(
                    operator in AND_OR and position > iff_pos
                    for operator, position in segment_ops
                )
                has_nested_iff_rhs = any(
                    iff_pos < child.open_pos < segment_end and child.contains_iff
                    for child in group.children
                )
                if has_andor_rhs and has_nested_iff_rhs:
                    qualifying_iff = iff_pos
                    break
            if qualifying_iff is None:
                continue

            content_start = segment_start
            while content_start < segment_end and masked[content_start].isspace():
                content_start += 1
            content_end = _trim_segment_end(masked, content_start, segment_end)
            if content_end <= content_start:
                continue

            start_line = _line_number(starts, content_start)
            end_line = _line_number(starts, content_end - 1)
            if target_lines is not None and not any(
                start_line <= line <= end_line for line in target_lines
            ):
                continue

            direct_ops = "".join(operator for operator, _ in segment_ops)
            snippet = _collapse(masked[content_start:content_end])
            key = (start_line, end_line, direct_ops, snippet)
            if key in seen:
                continue
            seen.add(key)
            findings.append(
                Finding(
                    path=rel_path,
                    start_line=start_line,
                    end_line=end_line,
                    direct_ops=direct_ops,
                    snippet=snippet,
                )
            )

    findings.sort(
        key=lambda finding: (
            finding.path,
            finding.start_line,
            finding.end_line,
            finding.direct_ops,
            finding.snippet,
        )
    )
    return findings


def default_lean_files(root: Path | None = None) -> list[Path]:
    """Return the canonical CnLaw Lean files covered by the default scope."""
    root = ROOT if root is None else root
    files: list[Path] = []
    cnlaw_dir = root / "CnLaw"
    if cnlaw_dir.is_dir():
        files.extend(path for path in cnlaw_dir.rglob("*.lean") if path.is_file())
    root_module = root / "CnLaw.lean"
    if root_module.is_file():
        files.append(root_module)
    return sorted(set(files))


def all_repository_lean_files(root: Path | None = None) -> list[Path]:
    """Return all Lean files outside hidden/build directories, including results."""
    root = ROOT if root is None else root
    files: list[Path] = []
    for path in root.rglob("*.lean"):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if any(part.startswith(".") for part in relative.parts[:-1]):
            continue
        files.append(path)
    return sorted(set(files))


def scan_repository(
    scope: str = "cnlaw",
    root: Path | None = None,
) -> tuple[int, list[Finding]]:
    """Scan the default inventory or every repository Lean file."""
    root = ROOT if root is None else root
    files = default_lean_files(root) if scope == "cnlaw" else all_repository_lean_files(root)
    findings: list[Finding] = []
    for path in files:
        rel_path = path.relative_to(root).as_posix()
        findings.extend(scan_source(rel_path, path.read_text(encoding="utf-8")))
    return len(files), findings


def added_lines_by_file(
    base: str,
    root: Path | None = None,
    scope: str = "cnlaw",
) -> dict[str, set[int]]:
    """Collect changed Lean lines vs ``base``, including one line of hunk context.

    The context also covers deletion-only hunks, where an unchanged operator
    line can become ambiguous after a closing parenthesis is deleted.
    """
    root = ROOT if root is None else root
    command = ["git", "diff", "--unified=0", "--diff-filter=ACMR", base]
    if scope == "cnlaw":
        command.extend(["--", "CnLaw", "CnLaw.lean"])
    diff = subprocess.check_output(
        command,
        cwd=root,
        text=True,
        encoding="utf-8",
    )
    changed: dict[str, set[int]] = {}
    current_file: str | None = None
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            candidate = line[6:]
            current_file = candidate if candidate.endswith(".lean") else None
            if current_file is not None:
                changed.setdefault(current_file, set())
            continue
        if current_file is None or not line.startswith("@@ "):
            continue
        match = HUNK_RE.match(line)
        if not match:
            continue
        start = int(match.group(1))
        count = int(match.group(2)) if match.group(2) is not None else 1
        if count > 0:
            low = max(1, start - 1)
            high = start + count
        else:
            low = max(1, start - 1)
            high = start + 1
        changed[current_file].update(range(low, high + 1))
    return {path: lines for path, lines in changed.items() if lines}


def _print_finding(finding: Finding) -> None:
    location = f"{finding.path}:{finding.start_line}"
    if finding.end_line != finding.start_line:
        location += f"-{finding.end_line}"
    print(f"ERROR {location} [iff-precedence {finding.direct_ops}]: {finding.snippet}")


def _finish(
    findings: list[Finding],
    scanned_files: int,
    description: str,
) -> int:
    findings.sort(
        key=lambda finding: (
            finding.path,
            finding.start_line,
            finding.end_line,
            finding.direct_ops,
            finding.snippet,
        )
    )
    for finding in findings:
        _print_finding(finding)
    if findings:
        print(
            f"\nLean precedence check FAILED: {len(findings)} finding(s) "
            f"across {scanned_files} file(s) ({description})."
        )
        print(
            "Fix: add explicit parentheses around the whole RHS of ↔ to preserve the "
            "current parse, or around each intended equivalence if ∧/∨ was meant to "
            "conjoin or disjoin separate ↔ formulas."
        )
        return 1
    print(
        f"Lean precedence check passed: 0 findings across {scanned_files} "
        f"file(s) ({description})."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--inventory",
        action="store_true",
        help="check every Lean file in the selected scope and fail on findings",
    )
    mode.add_argument(
        "--check-topic",
        action="store_true",
        help="check changed CnLaw Lean lines vs --base (no-op without --base)",
    )
    mode.add_argument(
        "--files",
        nargs="+",
        metavar="PATH",
        help="check specific Lean files and fail on findings",
    )
    parser.add_argument(
        "--scope",
        choices=("cnlaw", "all"),
        default="cnlaw",
        help="inventory/diff scope: canonical CnLaw (default) or every repository Lean file",
    )
    parser.add_argument("--base", help="Git base commit/ref for --check-topic")
    args = parser.parse_args(argv)

    if args.files:
        findings: list[Finding] = []
        scanned = 0
        for raw_path in args.files:
            full_path = Path(raw_path)
            if not full_path.is_absolute():
                full_path = ROOT / full_path
            if not full_path.is_file():
                raise FileNotFoundError(f"File not found: {raw_path}")
            try:
                rel_path = full_path.resolve().relative_to(ROOT.resolve()).as_posix()
            except ValueError as error:
                raise ValueError(f"File is outside repository root: {raw_path}") from error
            scanned += 1
            findings.extend(
                scan_source(rel_path, full_path.read_text(encoding="utf-8"))
            )
        return _finish(findings, scanned, "explicit files")

    if args.inventory:
        scanned, findings = scan_repository(args.scope, ROOT)
        description = (
            "scope=CnLaw/** + CnLaw.lean"
            if args.scope == "cnlaw"
            else "scope=all repository *.lean"
        )
        return _finish(findings, scanned, description)

    if not args.base:
        print("Lean precedence check skipped (no --base provided; push/main mode).")
        return 0

    changed = added_lines_by_file(args.base, ROOT, args.scope)
    if not changed:
        print("Lean precedence check passed: no changed Lean lines in selected scope.")
        return 0
    findings = []
    scanned = 0
    for rel_path, target_lines in sorted(changed.items()):
        full_path = ROOT / rel_path
        if not full_path.is_file():
            continue
        scanned += 1
        findings.extend(
            scan_source(
                rel_path,
                full_path.read_text(encoding="utf-8"),
                target_lines,
            )
        )
    description = f"changed lines vs {args.base}, scope={args.scope}"
    return _finish(findings, scanned, description)


if __name__ == "__main__":
    raise SystemExit(main())
