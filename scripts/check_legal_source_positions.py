#!/usr/bin/env python3
"""Read-only static audit of ``@[legal_source]`` positions against CnLawNational/S.

The Lean conformance gate only receives source structures for the registered
NormVerify groups.  This script is an independent, dependency-free inventory:
it parses the generated Layer-1 skeletons under ``CnLawNational/S`` and the
hand-written ``@[legal_source]`` declarations under ``CnLaw/Semantics``.

Classification policy (conservative):

* A registered source whose law id starts with ``cn_`` is treated as a
  national-law identifier: a malformed ``cn_…`` id, a valid-format id absent
  from the skeleton, or an absent article/suffix is an ``article_mismatch``
  hard failure.  Absent non-``cn_`` identifiers (for example the numeric MOJ
  LawIDs 1586/1680) remain explicit ``non_national`` skips.
* Paragraph paths are inventoried, not treated as hard failures.  The
  inventory distinguishes clean canonical paths, non-existent paragraphs/items,
  ambiguous item paths, printed-item parent paths, ``body`` placeholders,
  ranges, Chinese labels and other non-canonical strings.
* A printed item marker is only treated as a path mismatch when the skeleton
  actually records a matching ``[paragraph, item]`` child path for that ordinal.
  Candidate child paths are first narrowed by the declared numeric parent
  paragraph.  If that still leaves multiple candidates, the declaration is
  reported as ``ambiguous_item_path`` (advisory, with ``candidate_paths``)
  instead of clean.  With no recorded matching child path, a canonical
  paragraph remains clean, which keeps body-only laws whose items are recorded
  as independent paragraphs (for example the SoldierRank decision) clean.
* ``.pending``, ``fromFamily``/``family.source`` constructions and registered
  non-national law identifiers are skipped explicitly and counted.  They are
  never silently dropped.

Exit codes:
  0  ``--inventory`` (the default) completed, or ``--check`` found no hard
     article-level failure.
  1  ``--check`` found at least one hard article-level failure.
  2  invalid CLI input or an internal skeleton/audit error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable


DEFAULT_ROOT = Path(__file__).resolve().parents[1]
NATIONAL_LAW_ID_RE = re.compile(r"^cn_\d{2}_\d{3}$")
CANONICAL_PATH_RE = re.compile(r"^(?:0|[1-9]\d*(?:\.[1-9]\d*)*)$")
RANGE_PATH_RE = re.compile(r"^[1-9]\d*\s*[-~—–]\s*[1-9]\d*$")

CLEAN_CLASSES = ("canonical_paragraph", "exact_child_path", "whole_article")
PARAGRAPH_CLASSES = (
    "canonical_paragraph",
    "exact_child_path",
    "whole_article",
    "coarse_item_path",
    "item_path_mismatch",
    "ambiguous_item_path",
    "missing_paragraph",
    "missing_child_path",
    "body_placeholder",
    "range_path",
    "chinese_label",
    "noncanonical_other",
)


class AuditError(RuntimeError):
    """Raised when the generated skeleton or an audited declaration is unusable."""


# ---------------------------------------------------------------------------
# Small Lean lexical helpers (positions are kept aligned with the source)
# ---------------------------------------------------------------------------


def _mask(text: str, *, keep_strings: bool) -> str:
    """Mask comments and (optionally) string literals with spaces.

    Newlines are preserved, so offsets and line numbers remain valid in the
    returned string.  String scanning understands backslash escapes; block
    comments may nest, as in Lean.
    """

    out = list(text)
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            start = i
            i += 1
            while i < n:
                if text[i] == "\\":
                    if not keep_strings:
                        out[i] = " "
                        if i + 1 < n and text[i + 1] != "\n":
                            out[i + 1] = " "
                    i += 2
                    continue
                if text[i] == '"':
                    if not keep_strings:
                        out[start] = " "
                        out[i] = " "
                    i += 1
                    break
                if not keep_strings and text[i] != "\n":
                    out[i] = " "
                i += 1
            continue
        if ch == "-" and i + 1 < n and text[i + 1] == "-":
            while i < n and text[i] != "\n":
                out[i] = " "
                i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "-":
            depth = 1
            out[i] = " "
            out[i + 1] = " "
            i += 2
            while i < n and depth:
                if text.startswith("/-", i):
                    depth += 1
                    out[i] = " "
                    out[i + 1] = " "
                    i += 2
                elif text.startswith("-/", i):
                    depth -= 1
                    out[i] = " "
                    out[i + 1] = " "
                    i += 2
                else:
                    if text[i] != "\n":
                        out[i] = " "
                    i += 1
            continue
        i += 1
    return "".join(out)


def code_view(text: str) -> str:
    """Return a same-length view with comments and string literals blanked."""

    return _mask(text, keep_strings=False)


def comments_removed(text: str) -> str:
    """Return a same-length view with comments blanked, strings preserved."""

    return _mask(text, keep_strings=True)


def _read_string(text: str, start: int) -> tuple[str, int] | None:
    """Read a Lean string literal beginning at ``text[start] == '"'``."""

    if start >= len(text) or text[start] != '"':
        return None
    out: list[str] = []
    i = start + 1
    simple = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}
    while i < len(text):
        ch = text[i]
        if ch == '"':
            return "".join(out), i + 1
        if ch == "\\":
            i += 1
            if i >= len(text):
                return None
            esc = text[i]
            if esc in simple:
                out.append(simple[esc])
                i += 1
            elif esc == "u" and i + 1 < len(text) and text[i + 1] == "{":
                end = text.find("}", i + 2)
                if end < 0:
                    return None
                try:
                    out.append(chr(int(text[i + 2 : end], 16)))
                except ValueError:
                    return None
                i = end + 1
            elif esc == "x" and i + 2 < len(text):
                try:
                    out.append(chr(int(text[i + 1 : i + 3], 16)))
                except ValueError:
                    out.append(esc)
                    i += 1
                    continue
                i += 3
            else:
                out.append(esc)
                i += 1
            continue
        out.append(ch)
        i += 1
    return None


def _parse_string(expr: str) -> str | None:
    expr = expr.strip()
    if not expr.startswith('"'):
        return None
    parsed = _read_string(expr, 0)
    if parsed is None:
        return None
    value, end = parsed
    if expr[end:].strip():
        return None
    return value


def _first_string_after(expr: str) -> str | None:
    pos = expr.find('"')
    if pos < 0:
        return None
    parsed = _read_string(expr, pos)
    return parsed[0] if parsed else None


def _skip_space(text: str, pos: int) -> int:
    while pos < len(text) and text[pos].isspace():
        pos += 1
    return pos


def _read_balanced_with_code(code: str, open_pos: int) -> int:
    """Return the matching bracket index using a precomputed ``code_view``."""

    pairs = {"⟨": "⟩", "(": ")", "{": "}", "[": "]"}
    closes = {v: k for k, v in pairs.items()}
    if open_pos >= len(code) or code[open_pos] not in pairs:
        raise AuditError(f"expected opening bracket at offset {open_pos}")
    stack = [code[open_pos]]
    i = open_pos + 1
    while i < len(code):
        ch = code[i]
        if ch in pairs:
            stack.append(ch)
        elif ch in closes:
            if not stack or stack[-1] != closes[ch]:
                raise AuditError(f"mismatched bracket at offset {i}")
            stack.pop()
            if not stack:
                return i
        i += 1
    raise AuditError(f"unbalanced bracket starting at offset {open_pos}")


def _read_balanced(text: str, open_pos: int) -> int:
    """Return the index of the bracket matching ``text[open_pos]``."""

    return _read_balanced_with_code(code_view(text), open_pos)


def _split_top_level(original: str) -> list[str]:
    """Split at top-level commas, respecting strings and nested brackets."""

    code = code_view(original)
    parts: list[str] = []
    depth = 0
    start = 0
    for i, ch in enumerate(code):
        if ch in "([{⟨":
            depth += 1
        elif ch in ")]}⟩":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(original[start:i].strip())
            start = i + 1
    tail = original[start:].strip()
    if tail:
        parts.append(tail)
    return parts


def _declaration_end(text: str, start: int) -> int:
    """Find the end of a top-level declaration beginning at ``start``."""

    i = start
    n = len(text)
    in_string = False
    escaped = False
    block_depth = 0
    line_comment = False

    def next_line_is_top_level(pos: int) -> bool:
        if pos >= n:
            return True
        return text[pos] not in " \t\r\n"

    while i < n:
        ch = text[i]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            i += 1
            continue
        if block_depth:
            if text.startswith("/-", i):
                block_depth += 1
                i += 2
            elif text.startswith("-/", i):
                block_depth -= 1
                i += 2
            else:
                i += 1
            continue
        if line_comment:
            if ch == "\n":
                line_comment = False
                if next_line_is_top_level(i + 1):
                    return i
            i += 1
            continue
        if ch == '"':
            in_string = True
            i += 1
            continue
        if text.startswith("--", i):
            line_comment = True
            i += 2
            continue
        if text.startswith("/-", i):
            block_depth = 1
            i += 2
            continue
        if ch == "\n":
            if next_line_is_top_level(i + 1):
                return i
        i += 1
    return n


@dataclass(frozen=True)
class Declaration:
    path: str
    line: int
    name: str
    block: str


ATTRIBUTE_RE = re.compile(r"@\[[^\]]*\blegal_source\b[^\]]*\]")
DEF_RE = re.compile(r"\bdef\s+([^\s:({\[]+)")


def iter_legal_source_declarations(text: str, rel_path: str) -> Iterable[Declaration]:
    """Yield every real ``@[legal_source]`` declaration in one Lean file."""

    code = code_view(text)
    for match in ATTRIBUTE_RE.finditer(code):
        line = text.count("\n", 0, match.start()) + 1
        # The attribute may be on a line of its own.  Find the following
        # declaration first, then scan for its end from the ``def`` keyword
        # (scanning from the attribute would stop at the attribute's newline).
        def_match = DEF_RE.search(code[match.end() : match.end() + 2000])
        def_start = match.end() + def_match.start() if def_match else match.start()
        end = _declaration_end(text, def_start)
        block = text[match.start() : end]
        name = def_match.group(1) if def_match else "<unknown>"
        yield Declaration(rel_path, line, name, block)


# ---------------------------------------------------------------------------
# Skeleton model
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Section:
    article: int
    suffix: int
    subs: tuple[str, ...]
    child_paths: frozenset[tuple[int, ...]]
    section_id: str = ""

    def has_path(self, path: tuple[int, ...]) -> bool:
        """Mirror CnLaw.Kernel.Basic.Sec.hasPath for recorded paths."""

        if not path:
            return True
        if any(part <= 0 for part in path):
            return False
        if not self.subs:
            return False
        if str(path[0]) not in self.subs:
            return False
        for length in range(2, len(path) + 1):
            if tuple(path[:length]) not in self.child_paths:
                return False
        return True


@dataclass
class LawSkeleton:
    law_id: str
    file: str
    title: str = ""
    effective: str = ""
    sections: dict[tuple[int, int], Section] = field(default_factory=dict)


def _parse_sec_fields(fields: list[str]) -> Section | None:
    if len(fields) < 5:
        return None
    section_id = _parse_string(fields[0])
    law_id = _parse_string(fields[1])
    try:
        article = int(fields[2])
    except ValueError:
        return None
    if section_id is None or law_id is None:
        return None
    subs = tuple(re.findall(r'\("([^"]+)",', fields[4]))
    suffix = 0
    if len(fields) > 8:
        try:
            suffix = int(fields[8])
        except ValueError:
            suffix = 0
    child_paths: set[tuple[int, ...]] = set()
    if len(fields) > 9:
        for raw in re.findall(r"\[([\d,\s]+)\]", fields[9]):
            nums = [int(x) for x in raw.split(",") if x.strip()]
            if nums:
                child_paths.add(tuple(nums))
    return Section(article, suffix, subs, frozenset(child_paths), section_id)


def _parse_skeleton_file(path: Path, root: Path, laws: dict[str, LawSkeleton]) -> int:
    text = path.read_text(encoding="utf-8")
    code = code_view(text)
    rel = path.relative_to(root).as_posix()
    section_count = 0
    for match in re.finditer(r"(?m)^\s*def\s+s_\w+\s*:\s*Sec\s*:=\s*", code):
        open_pos = _skip_space(code, match.end())
        if open_pos >= len(code) or code[open_pos] != "⟨":
            raise AuditError(f"{rel}: malformed Sec definition near line {text.count(chr(10), 0, match.start()) + 1}")
        close = _read_balanced_with_code(code, open_pos)
        fields = _split_top_level(text[open_pos + 1 : close])
        section = _parse_sec_fields(fields)
        if section is None:
            raise AuditError(f"{rel}: cannot parse Sec definition near line {text.count(chr(10), 0, match.start()) + 1}")
        law_id = _parse_string(fields[1])
        assert law_id is not None
        law = laws.setdefault(
            law_id,
            LawSkeleton(law_id=law_id, file=rel),
        )
        key = (section.article, section.suffix)
        if key in law.sections:
            raise AuditError(f"{rel}: duplicate Sec {law_id} article={key[0]} suffix={key[1]}")
        law.sections[key] = section
        section_count += 1

    if re.fullmatch(r"S\d+\.lean", path.name):
        for statute_match in re.finditer(r"(?m)^\s*def\s+statute\b", text):
            chunk = text[statute_match.start() : statute_match.start() + 4000]
            id_match = re.search(r'\bid\s*:=\s*"([^"]+)"', chunk)
            if not id_match:
                continue
            law_id = id_match.group(1)
            law = laws.setdefault(law_id, LawSkeleton(law_id=law_id, file=rel))
            title_match = re.search(r'\btitleZh\s*:=\s*"([^"]*)"', chunk)
            effective_match = re.search(r'\beffectiveDate\s*:=\s*"([^"]*)"', chunk)
            if title_match:
                law.title = title_match.group(1)
            if effective_match:
                law.effective = effective_match.group(1)
    return section_count


def parse_skeleton(root: Path) -> tuple[dict[str, LawSkeleton], int, int]:
    """Return ``(laws, files_scanned, section_count)``."""

    skeleton_root = root / "CnLawNational" / "S"
    if not skeleton_root.is_dir():
        raise AuditError(f"missing skeleton directory: {skeleton_root}")
    laws: dict[str, LawSkeleton] = {}
    files = sorted(skeleton_root.rglob("*.lean"))
    sections = 0
    for path in files:
        sections += _parse_skeleton_file(path, root, laws)
    if not laws or not sections:
        raise AuditError(f"no skeleton sections found under {skeleton_root}")
    return laws, len(files), sections


# ---------------------------------------------------------------------------
# Legal-source declaration parser
# ---------------------------------------------------------------------------


def _parse_registered_law(expr: str) -> str | None:
    expr = expr.strip()
    match = re.match(r"^(?:LawIdentity\.)?\.?registered\b", expr)
    if not match:
        return None
    return _first_string_after(expr[match.end() :])


def _parse_article_expr(expr: str) -> tuple[int, int, str] | None:
    """Return ``(article, suffix, kind)`` for supported ArticleId literals."""

    value = expr.strip()
    match = re.fullmatch(r"\(\s*(\d+)\s*:\s*ArticleId\s*\)", value)
    if match:
        return int(match.group(1)), 0, "ordinary"
    if re.fullmatch(r"\d+", value):
        return int(value), 0, "ordinary"
    match = re.fullmatch(r"(?:ArticleId\.)?\.?ordinary\s+(\d+)", value)
    if match:
        return int(match.group(1)), 0, "ordinary"
    if value in ("ArticleId.body", ".body"):
        return 0, 0, "body"
    match = re.fullmatch(r"⟨\s*(\d+)\s*,\s*(\d+)\s*⟩", value)
    if match:
        return int(match.group(1)), int(match.group(2)), "ordinary"
    return None


def _parse_provision_tuple(expr: str) -> dict[str, Any] | None:
    expr = expr.strip()
    if not expr.startswith("⟨"):
        return None
    try:
        close = _read_balanced(expr, 0)
    except AuditError:
        return None
    if expr[close + 1 :].strip():
        return None
    args = _split_top_level(expr[1:close])
    if len(args) != 4:
        return None
    law = _parse_registered_law(args[0])
    edition = _parse_string(args[1])
    article = _parse_article_expr(args[2])
    paragraph = _parse_string(args[3])
    if law is None or edition is None or article is None or paragraph is None:
        return None
    return {
        "law": law,
        "edition": edition,
        "article": article[0],
        "suffix": article[1],
        "article_kind": article[2],
        "paragraph": paragraph,
    }


def _parse_record_provision(inner_original: str) -> dict[str, Any] | None:
    inner_code = code_view(inner_original)
    matches = list(re.finditer(r"\b(law|edition|article|paragraph)\s*:=", inner_code))
    values: dict[str, str] = {}
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(inner_original)
        raw = inner_original[match.end() : end].strip().rstrip(",").strip()
        values[match.group(1)] = raw
    if set(values) != {"law", "edition", "article", "paragraph"}:
        return None
    law = _parse_registered_law(values["law"])
    edition = _parse_string(values["edition"])
    article = _parse_article_expr(values["article"])
    paragraph = _parse_string(values["paragraph"])
    if law is None or edition is None or article is None or paragraph is None:
        return None
    return {
        "law": law,
        "edition": edition,
        "article": article[0],
        "suffix": article[1],
        "article_kind": article[2],
        "paragraph": paragraph,
    }


def classify_source_declaration(block: str) -> dict[str, Any]:
    """Classify one declaration, returning either parsed fields or a skip reason."""

    code = code_view(block)

    if re.search(r"\.fromFamily\b", code) or re.search(
        r"(?<![A-Za-z0-9_])[A-Za-z_][\w.]*\.source\b", code
    ):
        subkind = "fromFamily" if ".fromFamily" in code else "family_source"
        return {"kind": "family", "subkind": subkind}

    if ".registered" in code:
        try:
            provision_match = re.search(r"\bprovision\s*:=", code)
            provision: dict[str, Any] | None = None
            quotation: str | None = None
            if provision_match:
                pos = _skip_space(code, provision_match.end())
                if pos < len(code) and code[pos] == "⟨":
                    close = _read_balanced(block, pos)
                    provision = _parse_provision_tuple(block[pos : close + 1])
                elif pos < len(code) and code[pos] == "{":
                    close = _read_balanced(block, pos)
                    provision = _parse_record_provision(block[pos + 1 : close])
                if provision is not None:
                    quotation_match = re.search(r"\bquotation\s*:=", code)
                    if quotation_match:
                        # String contents are blanked in ``code``; skip layout
                        # whitespace on the original block so the opening quote
                        # itself is not skipped.
                        qpos = _skip_space(block, quotation_match.end())
                        if qpos < len(block) and block[qpos] == '"':
                            parsed = _read_string(block, qpos)
                            quotation = parsed[0] if parsed else None
            else:
                assign = re.search(r":=", code)
                if assign:
                    pos = _skip_space(code, assign.end())
                    if pos < len(code) and code[pos] == "⟨":
                        close = _read_balanced(block, pos)
                        outer = _split_top_level(block[pos + 1 : close])
                        if len(outer) == 2:
                            provision = _parse_provision_tuple(outer[0])
                            quotation = _parse_string(outer[1])
            if provision is None or quotation is None:
                return {
                    "kind": "unparsed",
                    "reason": "could not parse registered provision/quotation",
                }
            provision.update(kind="registered", quotation=quotation)
            return provision
        except AuditError as exc:
            return {"kind": "unparsed", "reason": str(exc)}

    if ".pending" in code:
        return {"kind": "pending"}

    # A few legacy declarations reuse the law identity of another SourceText
    # (for example ``article4Source.provision.law``) instead of spelling out a
    # fresh ``.registered`` or ``.pending`` value.  Do not guess that identity;
    # count it as an explicit indirect skip.
    if ".provision.law" in code:
        return {"kind": "derived", "reason": "law identity references another SourceText"}

    return {"kind": "unparsed", "reason": "no recognized source construction"}


# ---------------------------------------------------------------------------
# Paragraph classification
# ---------------------------------------------------------------------------


def _chinese_numeral(n: int) -> str:
    digits = ["", "一", "二", "三", "四", "五", "六", "七", "八", "九"]
    if n < 10:
        return digits[n]
    tens = "" if n // 10 == 1 else digits[n // 10]
    return tens + "十" + digits[n % 10]


ITEM_MARKERS: tuple[tuple[str, ...], ...] = tuple(
    (f"（{_chinese_numeral(n)}）", f"({_chinese_numeral(n)})") for n in range(1, 100)
)


def single_printed_item_ordinal(quotation: str) -> int | None:
    """Mirror NormSemanticsPilot.singlePrintedItem? for a leading item marker."""

    for ordinal, markers in enumerate(ITEM_MARKERS, 1):
        for marker in markers:
            if quotation.startswith(marker):
                rest = quotation[len(marker) :]
                if not any(m in rest for group in ITEM_MARKERS for m in group):
                    return ordinal
    return None


def _declared_parent_paragraph(paragraph: str) -> int | None:
    """Return the first numeric component for a canonical non-whole path."""

    if paragraph == "0" or not CANONICAL_PATH_RE.fullmatch(paragraph):
        return None
    return int(paragraph.split(".", 1)[0])


def item_path_candidates(
    quotation: str, section: Section, declared_paragraph: str
) -> tuple[str | None, list[str]]:
    """Resolve a single printed item against recorded skeleton child paths.

    Returns ``(expected_path, candidate_paths)``.  ``expected_path`` is set
    only when exactly one candidate remains after narrowing by the declared
    parent paragraph.  Multiple remaining candidates are returned in sorted
    order so the caller can emit an advisory ambiguity instead of a clean
    result.
    """

    ordinal = single_printed_item_ordinal(quotation)
    if ordinal is None:
        return None, []
    matches = sorted(
        path
        for path in section.child_paths
        if len(path) == 2 and path[1] == ordinal and section.has_path(path)
    )
    parent = _declared_parent_paragraph(declared_paragraph)
    if parent is not None:
        narrowed = [path for path in matches if path[0] == parent]
        if narrowed:
            matches = narrowed
    candidates = [f"{path[0]}.{path[1]}" for path in matches]
    return (candidates[0] if len(candidates) == 1 else None), candidates


def classify_paragraph(
    paragraph: str, quotation: str, section: Section
) -> tuple[str, str | None, list[str], str]:
    """Return ``(classification, expected_path, candidate_paths, detail)``."""

    expected, candidates = item_path_candidates(quotation, section, paragraph)
    candidate_detail = f" (recorded candidates: {', '.join(candidates)})" if candidates else ""
    if paragraph == "0":
        if len(candidates) > 1:
            return (
                "ambiguous_item_path",
                None,
                candidates,
                "single printed item maps to multiple recorded child paths; "
                f"whole-article anchor {paragraph!r} does not select one{candidate_detail}",
            )
        if expected is not None:
            return (
                "item_path_mismatch",
                expected,
                candidates,
                f"single printed item quoted at whole-article path '0'; expected {expected!r}",
            )
        return "whole_article", None, [], "whole article anchor"
    if paragraph == "body":
        return (
            "body_placeholder",
            None,
            candidates,
            "literal 'body' placeholder; skeleton uses numeric paragraph paths",
        )
    if RANGE_PATH_RE.fullmatch(paragraph):
        return (
            "range_path",
            expected,
            candidates,
            "range-like paragraph string; reviewer must decide whole-article split or multiple sources",
        )
    if re.search(r"[\u4e00-\u9fff０-９（）]", paragraph):
        detail = "non-numeric Chinese/combined label"
        if expected is not None and paragraph != expected:
            detail += f"; single printed item suggests canonical path {expected}"
        elif len(candidates) > 1:
            detail += "; single printed item is ambiguous among multiple recorded child paths"
        return "chinese_label", expected, candidates, detail

    if not CANONICAL_PATH_RE.fullmatch(paragraph):
        return "noncanonical_other", expected, candidates, "not a canonical 0/dot-positive-integer path"

    parts = tuple(int(part) for part in paragraph.split("."))
    if not section.has_path(parts):
        if len(parts) == 1:
            return (
                "missing_paragraph",
                expected,
                candidates,
                f"paragraph {paragraph!r} is not in skeleton subs",
            )
        return (
            "missing_child_path",
            expected,
            candidates,
            f"structural path {paragraph!r} is not recorded in skeleton subs/childPaths",
        )

    if expected is not None and paragraph != expected:
        if expected.startswith(paragraph + "."):
            return (
                "coarse_item_path",
                expected,
                candidates,
                f"single printed item quoted with parent path {paragraph!r}; expected {expected!r}",
            )
        return (
            "item_path_mismatch",
            expected,
            candidates,
            f"single printed item quoted at {paragraph!r}; expected {expected!r}",
        )
    if expected is None and len(candidates) > 1:
        return (
            "ambiguous_item_path",
            None,
            candidates,
            "single printed item remains ambiguous after declared-parent filtering; "
            f"declared path {paragraph!r} does not select one{candidate_detail}",
        )
    if len(parts) == 1:
        return "canonical_paragraph", expected, candidates, "canonical paragraph path exists"
    return "exact_child_path", expected, candidates, "canonical child path exists"


# ---------------------------------------------------------------------------
# Audit driver
# ---------------------------------------------------------------------------


def _quote_preview(text: str, limit: int = 60) -> str:
    compact = re.sub(r"\s+", " ", text).strip()
    return compact if len(compact) <= limit else compact[:limit] + "…"


def build_report(root: Path) -> dict[str, Any]:
    root = root.resolve()
    laws, skeleton_files, skeleton_sections = parse_skeleton(root)
    semantics_root = root / "CnLaw" / "Semantics"
    if not semantics_root.is_dir():
        raise AuditError(f"missing semantics directory: {semantics_root}")

    counts: Counter[str] = Counter()
    skipped: Counter[str] = Counter()
    skipped_non_national: list[dict[str, Any]] = []
    skipped_unparsed: list[dict[str, Any]] = []
    article_failures: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    all_records: list[dict[str, Any]] = []

    for path in sorted(semantics_root.rglob("*.lean")):
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(root).as_posix()
        for declaration in iter_legal_source_declarations(text, rel):
            counts["total"] += 1
            parsed = classify_source_declaration(declaration.block)
            kind = parsed["kind"]

            if kind == "pending":
                skipped["pending"] += 1
                continue
            if kind == "family":
                skipped["family"] += 1
                skipped["family_" + parsed["subkind"]] += 1
                continue
            if kind == "derived":
                skipped["derived"] += 1
                skipped["derived_reason:" + parsed["reason"]] += 1
                continue
            if kind == "unparsed":
                skipped["unparsed"] += 1
                skipped_unparsed.append(
                    {
                        "path": declaration.path,
                        "line": declaration.line,
                        "name": declaration.name,
                        "reason": parsed.get("reason", "unparsed"),
                    }
                )
                continue

            law_id = parsed["law"]
            base = {
                "path": declaration.path,
                "line": declaration.line,
                "name": declaration.name,
                "law": law_id,
                "edition": parsed["edition"],
                "article": parsed["article"],
                "suffix": parsed["suffix"],
                "declared_paragraph": parsed["paragraph"],
                "quote": parsed["quotation"],
            }

            if law_id.startswith("cn_") and not NATIONAL_LAW_ID_RE.fullmatch(law_id):
                counts["article_failures"] += 1
                article_failures.append(
                    {
                        **base,
                        "failure": "malformed_national_law_id",
                        "detail": (
                            f"law id {law_id!r} starts with 'cn_' and is therefore treated "
                            "as a national-law id, but its format does not match cn_XX_XXX"
                        ),
                    }
                )
                continue

            if law_id not in laws:
                if law_id.startswith("cn_"):
                    counts["article_failures"] += 1
                    failure = "national_law_missing_from_skeleton"
                    detail = f"national law id {law_id!r} is absent from CnLawNational/S"
                    article_failures.append(
                        {
                            **base,
                            "failure": failure,
                            "detail": detail,
                        }
                    )
                else:
                    skipped["non_national"] += 1
                    skipped_non_national.append(base)
                continue

            law = laws[law_id]
            key = (parsed["article"], parsed["suffix"])
            section = law.sections.get(key)
            if section is None:
                counts["article_failures"] += 1
                article_failures.append(
                    {
                        **base,
                        "failure": "article_missing_from_skeleton",
                        "detail": (
                            f"{law_id} has no Sec with article={parsed['article']} "
                            f"suffix={parsed['suffix']}"
                        ),
                    }
                )
                continue

            classification, expected, candidates, detail = classify_paragraph(
                parsed["paragraph"], parsed["quotation"], section
            )
            counts["audited_registered"] += 1
            counts["class:" + classification] += 1
            record = {
                **base,
                "classification": classification,
                "expected_path": expected,
                "candidate_paths": candidates,
                "detail": detail,
            }
            all_records.append(record)
            if classification not in CLEAN_CLASSES:
                record = {**record, "quote_preview": _quote_preview(parsed["quotation"])}
                record.pop("quote", None)
                findings.append(record)

    findings.sort(key=lambda row: (row["path"], row["line"], row["name"]))
    article_failures.sort(key=lambda row: (row["path"], row["line"], row["name"]))
    skipped_non_national.sort(key=lambda row: (row["path"], row["line"], row["name"]))
    skipped_unparsed.sort(key=lambda row: (row["path"], row["line"], row["name"]))

    paragraph_counts = {name: counts["class:" + name] for name in PARAGRAPH_CLASSES}
    skipped_counts = {
        "pending": skipped["pending"],
        "family": skipped["family"],
        "family_fromFamily": skipped["family_fromFamily"],
        "family_family_source": skipped["family_family_source"],
        "derived": skipped["derived"],
        "non_national": skipped["non_national"],
        "unparsed": skipped["unparsed"],
    }
    report = {
        "root": str(root),
        "skeleton": {
            "files": skeleton_files,
            "laws": len(laws),
            "sections": skeleton_sections,
        },
        "declarations": {
            "total": counts["total"],
            "audited_registered": counts["audited_registered"],
            "article_failure_count": len(article_failures),
            "skipped": skipped_counts,
        },
        "paragraph_counts": paragraph_counts,
        "paragraph_findings": findings,
        "article_failures": article_failures,
        "skipped_details": {
            "non_national": [
                {k: v for k, v in row.items() if k != "quote"} for row in skipped_non_national
            ],
            "unparsed": skipped_unparsed,
        },
    }
    return report


def render_inventory(report: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append(f"Legal source position inventory — {report['root']}")
    skeleton = report["skeleton"]
    lines.append(
        f"Skeleton: {skeleton['laws']} laws / {skeleton['sections']} article-sections "
        f"({skeleton['files']} Lean files)"
    )
    declarations = report["declarations"]
    skipped = declarations["skipped"]
    lines.append(
        "Declarations: "
        f"total={declarations['total']} audited_registered={declarations['audited_registered']} "
        f"skipped_pending={skipped['pending']} skipped_family={skipped['family']} "
        f"(fromFamily={skipped['family_fromFamily']}, family_source={skipped['family_family_source']}) "
        f"skipped_derived={skipped['derived']} "
        f"skipped_non_national={skipped['non_national']} skipped_unparsed={skipped['unparsed']} "
        f"article_failures={declarations['article_failure_count']}"
    )
    lines.append("")
    lines.append("Paragraph inventory (audited registered declarations):")
    for name, value in report["paragraph_counts"].items():
        if value:
            lines.append(f"  {name}: {value}")
    clean_total = sum(report["paragraph_counts"][name] for name in CLEAN_CLASSES)
    lines.append(f"  clean_total: {clean_total}")
    lines.append("")
    if report["article_failures"]:
        lines.append("HARD FAILURES — article-level mismatches:")
        for row in report["article_failures"]:
            lines.append(
                f"  [{row['failure']}] {row['path']}:{row['line']} {row['name']} | "
                f"law={row['law']} edition={row['edition']} article={row['article']} "
                f"suffix={row['suffix']} | {row['detail']}"
            )
        lines.append("")
    if report["paragraph_findings"]:
        lines.append("Paragraph findings (advisory inventory; review before editing):")
        for row in report["paragraph_findings"]:
            extra = f" expected={row['expected_path']}" if row["expected_path"] else ""
            if len(row.get("candidate_paths", [])) > 1:
                extra += " candidates=" + ",".join(row["candidate_paths"])
            lines.append(
                f"  [{row['classification']}] {row['path']}:{row['line']} {row['name']} | "
                f"law={row['law']} article={row['article']} suffix={row['suffix']} "
                f"declared={row['declared_paragraph']!r}{extra} | {row['detail']} | "
                f"{row['quote_preview']}"
            )
        lines.append("")
    if report["skipped_details"]["non_national"]:
        lines.append("Explicitly skipped registered non-national law ids:")
        for row in report["skipped_details"]["non_national"]:
            lines.append(
                f"  [non_national] {row['path']}:{row['line']} {row['name']} | "
                f"law={row['law']} article={row['article']} declared={row['declared_paragraph']!r}"
            )
        lines.append("")
    if report["skipped_details"]["unparsed"]:
        lines.append("Unparsed legal_source declarations (need parser attention):")
        for row in report["skipped_details"]["unparsed"]:
            lines.append(
                f"  [unparsed] {row['path']}:{row['line']} {row['name']} | {row['reason']}"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_check(report: dict[str, Any]) -> str:
    declarations = report["declarations"]
    lines = [
        "Legal source position check: "
        f"laws={report['skeleton']['laws']} sections={report['skeleton']['sections']} "
        f"total={declarations['total']} audited_registered={declarations['audited_registered']} "
        f"article_failures={declarations['article_failure_count']}"
    ]
    if report["article_failures"]:
        lines.append("FAIL: article-level mismatches found:")
        for row in report["article_failures"]:
            lines.append(
                f"  [{row['failure']}] {row['path']}:{row['line']} {row['name']} | "
                f"law={row['law']} article={row['article']} suffix={row['suffix']} | {row['detail']}"
            )
    else:
        lines.append("PASS: no hard article-level mismatches.")
    lines.append(
        "Paragraph findings are advisory here; run --inventory (or --json) to review "
        f"{len(report['paragraph_findings'])} non-clean classification(s)."
    )
    lines.append(
        "Skipped explicitly: "
        f"pending={declarations['skipped']['pending']} "
        f"family={declarations['skipped']['family']} "
        f"derived={declarations['skipped']['derived']} "
        f"non_national={declarations['skipped']['non_national']} "
        f"unparsed={declarations['skipped']['unparsed']}"
    )
    if report["skipped_details"]["unparsed"]:
        lines.append("FAIL: unparsed legal_source declarations must not be silently skipped:")
        for row in report["skipped_details"]["unparsed"]:
            lines.append(
                f"  [unparsed] {row['path']}:{row['line']} {row['name']} | {row['reason']}"
            )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Offline read-only audit of @[legal_source] article/paragraph/item paths "
            "against CnLawNational/S. --inventory is advisory; --check fails only on "
            "hard article-level mismatches or unparsed legal_source declarations."
        )
    )
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="repository root")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--inventory",
        action="store_const",
        const="inventory",
        dest="mode",
        help="print the full classification inventory (default)",
    )
    mode.add_argument(
        "--check",
        action="store_const",
        const="check",
        dest="mode",
        help="strict article-level check; exit 1 on hard failures",
    )
    parser.add_argument("--json", action="store_true", help="emit the report as JSON")
    args = parser.parse_args(argv)
    mode_name = args.mode or "inventory"
    try:
        report = build_report(args.root)
    except (AuditError, OSError, UnicodeError) as exc:
        print(f"legal-source-position-audit: error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=False))
    else:
        sys.stdout.write(render_check(report) if mode_name == "check" else render_inventory(report))
    if mode_name == "check":
        hard = bool(report["article_failures"]) or bool(report["skipped_details"]["unparsed"])
        return 1 if hard else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
