#!/usr/bin/env python3
"""Deterministic verifier, synchronizer and context-pack builder for companions."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


TS_MARKER_RE = re.compile(r"^(?P<indent>[ \t]*)// md:(?P<name>.+?)[ \t]*$")
SHELL_MARKER_RE = re.compile(r"^(?P<indent>[ \t]*)# md:(?P<name>.+?)[ \t]*$")
SHELL_SHEBANG_RE = re.compile(r"^#![^\r\n]*(?:[/\s])(?:ba|da|k|z)?sh(?:\s|$)")
CLOSE_FENCE_RE = re.compile(r"^```[ \t]*(?=\r?$)", re.MULTILINE)
CONTRACT_ID_RE = re.compile(
    r"^`(?P<id>[a-z0-9]+(?:[._:/-][a-z0-9]+)*)`(?:\s+(?:—|-)\s+.+)?$"
)
TS_IDENT_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_$")
TS_REGEX_PUNCTUATORS = set("(,=:[!&|?{};+-*%~^<>")
TS_REGEX_KEYWORDS = frozenset(
    {"return", "typeof", "instanceof", "in", "of", "case", "do", "else", "yield", "await", "new", "delete", "void", "throw"}
)
TS_SEMICOLON_KINDS = frozenset({"import", "export", "const", "let", "var", "type"})
TS_CONTAINER_RE = re.compile(
    r"(?:export\s+)?(?:default\s+)?(?:declare\s+)?(?:abstract\s+)?"
    r"(?:class|interface|namespace|module)\b|(?:describe|suite)\s*(?:\.\w+)?\s*\("
)
TS_LEAF_DECLARATION_RE = re.compile(
    r"(?:export\s+)?(?:default\s+)?(?:declare\s+)?(?:type|enum|function|const|let|var|import)\b"
)
RISK_RULES = (
    (
        "security",
        ("auth", "password", "secret", "token", "credential", "encrypt", "crypto", "permission", "cors", "sanitiz", "xss"),
    ),
    ("protocol", ("protocol", "wire", "websocket", "sync", "collab", "change-feed", "stream", "envelope")),
    ("persistence", ("storage", "cache", "localstorage", "indexeddb", "persist", "offline")),
    ("migration", ("migration", "schema_version", "format_version", "migrate")),
)
CONTRACT_TERMS = ("contract", "must", "expects", "wire", "protocol", "format", "compatib", "security")
IGNORED_DIRS = {".git", "node_modules", "dist", "coverage", "graphify-out", "__pycache__"}
CONTRACT_REGISTRY = "docs/cross-repo-contracts.txt"
SCHEMA_VERSION = 2


class CompanionError(Exception):
    pass


@dataclass(frozen=True)
class SourceBlock:
    name: str
    marker_line: str
    start_line: int
    code: str | None

    @property
    def is_container(self) -> bool:
        return self.code is None


@dataclass(frozen=True)
class Fence:
    start: int
    content_start: int
    content_end: int
    end: int
    content: str
    marker_name: str | None
    newline: str


def _read(path: Path) -> tuple[str, str]:
    raw = path.read_bytes().decode("utf-8")
    newline = "\r\n" if raw.count("\r\n") > raw.count("\n") / 2 else "\n"
    return raw.replace("\r\n", "\n"), newline


def _write(path: Path, text: str, newline: str = "\n") -> None:
    path.write_bytes(text.replace("\n", newline).encode("utf-8"))


def source_kind(path: Path) -> str | None:
    """Return the fidelity grammar for a supported source, or None."""
    if path.suffix in {".ts", ".tsx"}:
        return "typescript"
    if path.suffix == ".sh":
        return "shell"
    if not path.suffix and path.is_file():
        try:
            first = path.read_bytes().splitlines()[0].decode("utf-8")
        except (IndexError, OSError, UnicodeError):
            return None
        if SHELL_SHEBANG_RE.match(first):
            return "shell"
    return None


def fence_language(path: Path) -> str:
    kind = source_kind(path)
    if kind == "typescript":
        return "tsx" if path.suffix == ".tsx" else "ts"
    if kind == "shell":
        return "bash"
    raise CompanionError(f"unsupported companion source: {path}")


def companion_for_source(path: Path) -> Path:
    if source_kind(path) is None:
        raise CompanionError(f"unsupported companion source: {path}")
    return Path(str(path) + ".md")


def iter_sources(root: Path) -> list[Path]:
    return sorted(
        (
            p
            for p in root.rglob("*")
            if p.is_file()
            and not any(part in IGNORED_DIRS for part in p.relative_to(root).parts)
            and source_kind(p) is not None
        ),
        key=lambda p: p.relative_to(root).as_posix(),
    )


def _blank(out: list[str], start: int, end: int) -> None:
    for index in range(start, min(end, len(out))):
        if out[index] != "\n":
            out[index] = " "


def _mask_ts(text: str) -> str:
    """Mask comments, strings, template literals and regex literals in place.

    Byte positions and newlines are preserved so a masked offset still maps to the
    same source line. Only the masked text drives brace balancing, so a brace, a
    quote or a semicolon inside a string can never end a block early.
    """
    out = list(text)
    i = 0
    n = len(text)
    previous = ""
    word = ""
    while i < n:
        char = text[i]
        if text.startswith("//", i):
            end = text.find("\n", i)
            end = n if end < 0 else end
            _blank(out, i, end)
            i = end
            previous = ""
            word = ""
            continue
        if text.startswith("/*", i):
            close = text.find("*/", i + 2)
            end = n if close < 0 else close + 2
            _blank(out, i, end)
            i = end
            previous = ""
            word = ""
            continue
        if char in "\"'":
            j = i + 1
            while j < n:
                current = text[j]
                if current == "\\":
                    j += 2
                    continue
                j += 1
                if current == char or current == "\n":
                    break
            _blank(out, i, j)
            i = j
            previous = "x"
            word = ""
            continue
        if char == "`":
            j = i + 1
            depth = 0
            while j < n:
                current = text[j]
                if current == "\\":
                    j += 2
                    continue
                if depth == 0 and current == "`":
                    j += 1
                    break
                if depth == 0 and text.startswith("${", j):
                    depth = 1
                    j += 2
                    continue
                if depth:
                    if current == "{":
                        depth += 1
                    elif current == "}":
                        depth -= 1
                j += 1
            _blank(out, i, j)
            i = j
            previous = "x"
            word = ""
            continue
        if char == "/" and _regex_allowed(previous, word):
            end = _regex_end(text, i)
            if end is not None:
                _blank(out, i, end)
                i = end
                previous = "x"
                word = ""
                continue
        if char in TS_IDENT_CHARS:
            word += char
            previous = char
        elif not char.isspace():
            word = ""
            previous = char
        i += 1
    return "".join(out)


def _regex_allowed(previous: str, word: str) -> bool:
    """A `/` starts a regex only where a value cannot already have ended."""
    if previous == "":
        return True
    if previous in TS_IDENT_CHARS:
        return word in TS_REGEX_KEYWORDS
    return previous in TS_REGEX_PUNCTUATORS


def _regex_end(text: str, start: int) -> int | None:
    """Return the offset just past a regex literal opened at `start`, or None."""
    i = start + 1
    n = len(text)
    in_class = False
    while i < n:
        char = text[i]
        if char == "\n":
            return None
        if char == "\\":
            i += 2
            continue
        if char == "[":
            in_class = True
        elif char == "]":
            in_class = False
        elif char == "/" and not in_class:
            i += 1
            while i < n and text[i] in TS_IDENT_CHARS:
                i += 1
            return i
        i += 1
    return None


def _item_kind(masked: str) -> str:
    lines = masked.splitlines()
    head = ""
    depth = 0
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("@") or depth:
            depth += stripped.count("(") - stripped.count(")")
            depth = max(depth, 0)
            continue
        head = stripped
        break
    if not head:
        return "unknown"
    head = re.sub(r"^(?:export\s+)?(?:default\s+)?", "", head)
    head = re.sub(r"^(?:declare\s+)?(?:abstract\s+)?(?:async\s+)?", "", head)
    match = re.match(
        r"(import|export|const|let|var|type|interface|class|function|enum|namespace|module)\b",
        head,
    )
    return match.group(1) if match else "unknown"


def _extract_item(lines: list[str], marker_index: int, source: Path) -> str:
    body = "\n".join(lines[marker_index + 1 :])
    masked = _mask_ts(body)
    semicolon_item = _item_kind(masked) in TS_SEMICOLON_KINDS
    curly = square = paren = 0
    saw_curly = False
    line = 0
    for char in masked:
        if char == "\n":
            line += 1
            continue
        if char == "{":
            curly += 1
            saw_curly = True
        elif char == "}":
            curly -= 1
            if curly < 0:
                raise CompanionError(
                    f"unbalanced closing brace after marker at {source}:{marker_index + 1}"
                )
            if saw_curly and curly == square == paren == 0 and not semicolon_item:
                return "\n".join(lines[marker_index : marker_index + 2 + line])
        elif char == "[":
            square += 1
        elif char == "]":
            square -= 1
        elif char == "(":
            paren += 1
        elif char == ")":
            paren -= 1
        elif char == ";" and curly == square == paren == 0:
            return "\n".join(lines[marker_index : marker_index + 2 + line])
    raise CompanionError(
        f"cannot find the end of block '{lines[marker_index].strip()}' at "
        f"{source}:{marker_index + 1}"
    )


def _container_preamble_error(
    lines: list[str], marker_index: int, next_index: int, name: str, source: Path
) -> str | None:
    """Reject real code hidden between a container marker and its first child."""
    preamble = "\n".join(lines[marker_index + 1 : next_index])
    masked = _mask_ts(preamble)
    length = len(masked)

    def skip_space(position: int) -> int:
        while position < length and masked[position].isspace():
            position += 1
        return position

    def skip_decorator(position: int) -> int | None:
        if position >= length or masked[position] != "@":
            return None
        cursor = position + 1
        while cursor < length and (masked[cursor] in TS_IDENT_CHARS or masked[cursor] == "."):
            cursor += 1
        cursor = skip_space(cursor)
        if cursor < length and masked[cursor] == "(":
            depth = 0
            for scan in range(cursor, length):
                if masked[scan] == "(":
                    depth += 1
                elif masked[scan] == ")":
                    depth -= 1
                    if depth == 0:
                        return scan + 1
            return None
        return cursor

    position = skip_space(0)
    declaration_start = position
    while True:
        decorator_end = skip_decorator(position)
        if decorator_end is None:
            break
        position = skip_space(decorator_end)

    if TS_CONTAINER_RE.match(masked[position:]):
        body_open = masked.find("{", position)
        position = declaration_start if body_open < 0 else body_open + 1
    else:
        leaf = TS_LEAF_DECLARATION_RE.match(masked[position:])
        if leaf:
            line_number = marker_index + 2 + masked[:position].count("\n")
            return (
                f"CONTAINER '// md:{name}' must be a class, interface, namespace, module "
                f"or describe block (RULE 6); {source}:{line_number} declares a leaf item "
                f"(RULE 5)"
            )
        position = declaration_start

    while True:
        position = skip_space(position)
        if position >= length:
            return None
        decorator_end = skip_decorator(position)
        if decorator_end is not None:
            position = decorator_end
            continue
        if masked[position] in "{}();,":
            position += 1
            continue
        if masked[position] == "=" and masked.startswith("=>", position):
            position += 2
            continue
        line_number = marker_index + 2 + masked[:position].count("\n")
        snippet = lines[line_number - 1].strip()
        return (
            f"UNCOVERED code between container '// md:{name}' and its first child marker "
            f"at {source}:{line_number}: {snippet}"
        )


def _leading_ts_scaffolding_error(
    lines: list[str], first_marker: int, source: Path
) -> str | None:
    """A TypeScript module has no file-level scaffolding: only a BOM and blanks."""
    for index, line in enumerate(lines[:first_marker]):
        candidate = line.lstrip("﻿") if index == 0 else line
        if candidate.strip():
            return (
                f"UNCOVERED code before first '// md:' marker at "
                f"{source}:{index + 1}: {line.strip()}"
            )
    return None


def _find_markers(
    lines: list[str], marker_re: re.Pattern[str]
) -> list[tuple[int, str, str]]:
    found = []
    for index, line in enumerate(lines):
        match = marker_re.match(line)
        if match:
            found.append((index, match.group("name").strip(), line))
    return found


def _reject_duplicates(found: list[tuple[int, str, str]], path: Path) -> None:
    names = [name for _, name, _ in found]
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        raise CompanionError(
            f"duplicate source marker(s) in {path}: {', '.join(duplicates)}"
        )


def _parse_ts_source(path: Path) -> list[SourceBlock]:
    text, _ = _read(path)
    lines = text.splitlines()
    found = _find_markers(lines, TS_MARKER_RE)
    first_marker = found[0][0] if found else len(lines)
    uncovered = _leading_ts_scaffolding_error(lines, first_marker, path)
    if uncovered:
        raise CompanionError(uncovered)
    _reject_duplicates(found, path)
    blocks: list[SourceBlock] = []
    for ordinal, (index, name, marker_line) in enumerate(found):
        next_index = found[ordinal + 1][0] if ordinal + 1 < len(found) else len(lines)
        next_name = found[ordinal + 1][1] if ordinal + 1 < len(found) else None
        if next_name is not None and next_name.startswith(name + " >"):
            uncovered = _container_preamble_error(lines, index, next_index, name, path)
            if uncovered:
                raise CompanionError(uncovered)
            code = None
        elif name == "Overview":
            end = next_index
            while end > index + 1 and not lines[end - 1].strip():
                end -= 1
            code = "\n".join(lines[index:end])
        else:
            first_item = _extract_item(lines[:next_index], index, path)
            first_item_end = index + len(first_item.splitlines())
            end = next_index
            while end > first_item_end and not lines[end - 1].strip():
                end -= 1
            marker_indent = len(marker_line) - len(marker_line.lstrip(" \t"))
            while (
                end > first_item_end
                and lines[end - 1].strip() in {"}", "});", "})"}
                and len(lines[end - 1]) - len(lines[end - 1].lstrip(" \t")) < marker_indent
            ):
                end -= 1
                while end > first_item_end and not lines[end - 1].strip():
                    end -= 1
            code = "\n".join(lines[index:end])
        blocks.append(
            SourceBlock(
                name=name, marker_line=marker_line, start_line=index + 1, code=code
            )
        )
    return blocks


def _leading_shell_scaffolding_error(
    lines: list[str], first_marker: int, source: Path
) -> str | None:
    """Allow only BOM, a first-line shebang and blanks before the first shell marker."""
    for index, line in enumerate(lines[:first_marker]):
        candidate = line
        if index == 0:
            candidate = candidate.lstrip("﻿")
            if candidate.startswith("#!"):
                continue
        if candidate.strip():
            return (
                f"UNCOVERED code before first '# md:' marker at "
                f"{source}:{index + 1}: {line.strip()}"
            )
    return None


def _parse_shell_source(path: Path) -> list[SourceBlock]:
    text, _ = _read(path)
    lines = text.splitlines()
    found = _find_markers(lines, SHELL_MARKER_RE)
    first_marker = found[0][0] if found else len(lines)
    uncovered = _leading_shell_scaffolding_error(lines, first_marker, path)
    if uncovered:
        raise CompanionError(uncovered)
    _reject_duplicates(found, path)
    blocks = []
    for ordinal, (index, name, marker_line) in enumerate(found):
        end = found[ordinal + 1][0] if ordinal + 1 < len(found) else len(lines)
        while end > index + 1 and not lines[end - 1].strip():
            end -= 1
        blocks.append(
            SourceBlock(
                name=name,
                marker_line=marker_line,
                start_line=index + 1,
                code="\n".join(lines[index:end]),
            )
        )
    return blocks


def parse_source(path: Path) -> list[SourceBlock]:
    kind = source_kind(path)
    if kind == "typescript":
        return _parse_ts_source(path)
    if kind == "shell":
        return _parse_shell_source(path)
    raise CompanionError(f"marked-block parsing is unsupported for {path}")


def parse_fences(
    text: str, language: str, marker_re: re.Pattern[str] | None
) -> list[Fence]:
    fences: list[Fence] = []
    opening_re = re.compile(
        rf"^```{re.escape(language)}[ \t]*(?P<newline>\r\n|\n)", re.MULTILINE
    )
    for opening in opening_re.finditer(text):
        content_start = opening.end()
        closing = CLOSE_FENCE_RE.search(text, content_start)
        if closing is None:
            raise CompanionError(
                f"unclosed {language} fence at character {opening.start()}"
            )
        content_end = closing.start()
        if text[content_start:content_end].endswith("\r\n"):
            content_end -= 2
        elif content_end > content_start and text[content_end - 1] == "\n":
            content_end -= 1
        content = text[content_start:content_end].replace("\r\n", "\n")
        first = content.split("\n", 1)[0] if content else ""
        marker = marker_re.match(first) if marker_re else None
        fences.append(
            Fence(
                start=opening.start(),
                content_start=content_start,
                content_end=content_end,
                end=closing.end(),
                content=content,
                marker_name=marker.group("name").strip() if marker else None,
                newline=opening.group("newline"),
            )
        )
    return fences


def _marker_prefix(kind: str) -> str:
    return "// md:" if kind == "typescript" else "# md:"


def _marker_re(kind: str) -> re.Pattern[str]:
    return TS_MARKER_RE if kind == "typescript" else SHELL_MARKER_RE


def verify_pair(source: Path, companion: Path) -> list[str]:
    kind = source_kind(source)
    if kind is None:
        return [f"unsupported companion source: {source}"]
    language = fence_language(source)
    prefix = _marker_prefix(kind)
    errors: list[str] = []
    try:
        blocks = parse_source(source)
    except CompanionError as exc:
        return [str(exc)]
    text = companion.read_bytes().decode("utf-8")
    try:
        fences = parse_fences(text, language, _marker_re(kind))
    except CompanionError as exc:
        return [f"{companion}: {exc}"]
    if kind == "shell":
        fences = [fence for fence in fences if fence.marker_name is not None]
    by_name = {block.name: block for block in blocks}
    fence_names = [f.marker_name for f in fences if f.marker_name]
    duplicate_fences = sorted(
        {name for name in fence_names if fence_names.count(name) > 1}
    )
    for name in duplicate_fences:
        errors.append(f"DUPLICATE fence for '{prefix}{name}' in {companion}")
    for fence in fences:
        if fence.marker_name is None:
            errors.append(
                f"ORPHAN {language} fence without a leading '{prefix}' marker in {companion}"
            )
            continue
        block = by_name.get(fence.marker_name)
        if block is None:
            errors.append(
                f"ORPHAN fence '{prefix}{fence.marker_name}' has no source block in {source}"
            )
        elif block.is_container:
            errors.append(
                f"CONTAINER '{prefix}{fence.marker_name}' must not have a {language} "
                f"fence in {companion}"
            )
        elif fence.content != block.code:
            errors.append(
                f"STALE/TRUNCATED fence '{prefix}{fence.marker_name}' in {companion}; "
                f"source block starts at {source}:{block.start_line}"
            )
    for block in blocks:
        count = fence_names.count(block.name)
        if not block.is_container and count == 0:
            errors.append(f"MISSING fence for '{prefix}{block.name}' in {companion}")
        if block.is_container and count == 0 and f"{prefix}{block.name}" not in text:
            errors.append(
                f"MISSING container section for '{prefix}{block.name}' in {companion}"
            )
    expected_order = [block.name for block in blocks if not block.is_container]
    actual_order = [
        name for name in fence_names if name in by_name and not by_name[name].is_container
    ]
    if actual_order != expected_order and not duplicate_fences:
        errors.append(
            f"REORDERED {language} fences in {companion}; fences must follow source leaf order"
        )
    return errors


def _resolve_sources(root: Path, requested: Sequence[str]) -> list[Path]:
    if not requested:
        return iter_sources(root)
    sources: set[Path] = set()
    for raw in requested:
        path = (root / raw).resolve() if not Path(raw).is_absolute() else Path(raw).resolve()
        if path.suffix == ".md" and path.is_file():
            candidate = Path(str(path)[:-3])
            if candidate.is_file() and source_kind(candidate) is not None:
                path = candidate
        if path.is_dir():
            sources.update(
                p
                for p in path.rglob("*")
                if p.is_file()
                and not any(part in IGNORED_DIRS for part in p.parts)
                and source_kind(p) is not None
            )
        elif path.is_file() and source_kind(path) is not None:
            sources.add(path)
        else:
            raise CompanionError(
                f"not a supported source, companion, or directory: {raw}"
            )
    return sorted(sources, key=lambda p: p.relative_to(root).as_posix())


def sync(root: Path, requested: Sequence[str], check: bool) -> tuple[int, int, list[str]]:
    changed = 0
    checked = 0
    errors: list[str] = []
    for source in _resolve_sources(root, requested):
        companion = companion_for_source(source)
        if not companion.is_file():
            errors.append(f"MISSING companion doc: {companion}")
            continue
        checked += 1
        kind = source_kind(source)
        assert kind is not None
        try:
            blocks = {block.name: block for block in parse_source(source)}
            text = companion.read_bytes().decode("utf-8")
            fences = parse_fences(text, fence_language(source), _marker_re(kind))
        except CompanionError as exc:
            errors.append(str(exc))
            continue
        if kind == "shell":
            fences = [fence for fence in fences if fence.marker_name is not None]
        replacements: list[tuple[int, int, str]] = []
        for fence in fences:
            name = fence.marker_name
            if name is None or name not in blocks or blocks[name].code is None:
                continue
            expected = blocks[name].code or ""
            if fence.content != expected:
                replacements.append(
                    (
                        fence.content_start,
                        fence.content_end,
                        expected.replace("\n", fence.newline),
                    )
                )
        pair_errors = verify_pair(source, companion)
        non_stale = [e for e in pair_errors if not e.startswith("STALE/TRUNCATED")]
        if non_stale:
            errors.extend(non_stale)
            continue
        if replacements:
            changed += 1
            if check:
                errors.extend(e for e in pair_errors if e.startswith("STALE/TRUNCATED"))
            else:
                for start, end, replacement in reversed(replacements):
                    text = text[:start] + replacement + text[end:]
                companion.write_bytes(text.encode("utf-8"))
    return checked, changed, errors


def _sections(text: str, heading: str) -> list[str]:
    pattern = re.compile(rf"^\*\*{re.escape(heading)}\*\*.*?$", re.MULTILINE)
    sections = []
    for match in pattern.finditer(text):
        rest = text[match.end() :]
        boundary = re.search(r"^(?:\*\*|#{1,6}\s|---\s*$)", rest, re.MULTILINE)
        sections.append(rest[: boundary.start()] if boundary else rest)
    return sections


def _section(text: str, heading: str) -> str:
    sections = _sections(text, heading)
    return sections[0] if sections else ""


def _bullets(section: str) -> list[str]:
    values: list[str] = []
    current: list[str] = []
    for line in section.splitlines():
        if line.startswith("- "):
            if current:
                values.append(re.sub(r"\s+", " ", " ".join(current)).strip())
            current = [line[2:].strip()]
        elif current and line.strip():
            current.append(line.strip())
        elif current:
            values.append(re.sub(r"\s+", " ", " ".join(current)).strip())
            current = []
    if current:
        values.append(re.sub(r"\s+", " ", " ".join(current)).strip())
    return values


def _cross_repo_contracts(text: str) -> list[str]:
    contracts = set()
    for section in _sections(text, "Cross-repo contracts"):
        for bullet in _bullets(section):
            match = CONTRACT_ID_RE.fullmatch(bullet)
            if match:
                contracts.add(match.group("id"))
    return sorted(contracts)


def _manifest_invariants(text: str) -> list[dict[str, str]]:
    invariants: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def append(origin: str, value: str, basis: str) -> None:
        key = (origin, value)
        if value and key not in seen:
            seen.add(key)
            invariants.append({"origin": origin, "value": value, "basis": basis})

    for section in _sections(text, "Invariants"):
        for bullet in _bullets(section):
            origin = "EXTRACTED" if "(EXTRACTED" in bullet else "INFERRED"
            append(origin, bullet, "authored-invariant")
    for section in _sections(text, "Dependencies"):
        for bullet in _bullets(section):
            expectation = re.search(r"(?:^|;\s*)expects:\s*(.+)$", bullet, re.IGNORECASE)
            if expectation:
                append("INFERRED", expectation.group(1).strip(), "dependency-expectation")
    return invariants


def _path_from_bullet(value: str, source: Path, root: Path) -> str | None:
    match = re.search(r"`([^`]+)`", value)
    if not match:
        return None
    raw = match.group(1).replace("\\", "/")
    if raw.endswith(".md"):
        raw = raw[:-3]
    for candidate in (root / raw, source.parent / raw):
        if candidate.is_file() and source_kind(candidate) is not None:
            return candidate.resolve().relative_to(root).as_posix()
    return None


def _risk(path: str, text: str) -> dict[str, object]:
    title = next((line for line in text.splitlines() if line.startswith("# ")), "")
    haystack = (path + "\n" + title + "\n" + _section(text, "Invariants")).lower()
    for level, terms in RISK_RULES:
        hits = sorted({term for term in terms if term in haystack})
        if hits:
            return {"origin": "INFERRED", "value": level, "basis": hits[:5]}
    return {"origin": "INFERRED", "value": "normal", "basis": ["no elevated-risk term matched"]}


def _test_command(source: Path, root: Path) -> str:
    """Route a reviewer to the narrowest suite that covers this source."""
    relative = source.resolve().relative_to(root).as_posix()
    if source.suffix == ".sh" or source.suffix == "":
        return "npm run check:tooling"
    if relative.endswith(".test.ts") or relative.endswith(".test.tsx"):
        return f"npx vitest run {relative}"
    return "npm test"


def build_manifest(root: Path) -> dict[str, object]:
    draft: list[dict[str, object]] = []
    for source in iter_sources(root):
        companion = companion_for_source(source)
        if not companion.is_file():
            continue
        source_rel = source.relative_to(root).as_posix()
        companion_rel = companion.relative_to(root).as_posix()
        text, _ = _read(companion)
        blocks = parse_source(source)
        dependencies = []
        for bullet in _bullets(_section(text, "Direct dependencies")):
            dep = _path_from_bullet(bullet, source, root)
            if dep:
                dependencies.append(
                    {
                        "path": dep,
                        "origin": "EXTRACTED" if "(EXTRACTED" in bullet else "INFERRED",
                        "required": any(
                            term in bullet.lower() for term in CONTRACT_TERMS
                        ),
                    }
                )
        dependents = []
        for bullet in _bullets(_section(text, "Direct dependents")):
            dependent = _path_from_bullet(bullet, source, root)
            if dependent:
                dependents.append(
                    {
                        "path": dependent,
                        "origin": "EXTRACTED" if "(EXTRACTED" in bullet else "INFERRED",
                    }
                )
        title = next(
            (line[2:].strip() for line in text.splitlines() if line.startswith("# ")),
            companion_rel,
        )
        draft.append(
            {
                "source": {"origin": "EXTRACTED", "value": source_rel},
                "companion": {"origin": "EXTRACTED", "value": companion_rel},
                "purpose": {"origin": "EXTRACTED", "value": title},
                "markers": {
                    "origin": "EXTRACTED",
                    "value": [block.name for block in blocks],
                },
                "invariants": {"origin": "INFERRED", "value": _manifest_invariants(text)},
                "cross_repo_contracts": {
                    "origin": "INFERRED",
                    "value": _cross_repo_contracts(text),
                },
                "direct_dependencies": dependencies,
                "direct_dependents": dependents,
                "tests": {"origin": "INFERRED", "value": [_test_command(source, root)]},
                "risk": _risk(source_rel, text),
            }
        )
    risks = {entry["source"]["value"]: entry["risk"]["value"] for entry in draft}  # type: ignore[index]
    for entry in draft:
        entry["high_risk_dependents"] = [
            dependent
            for dependent in entry["direct_dependents"]  # type: ignore[union-attr]
            if risks.get(dependent["path"], "normal") != "normal"
        ]
    return {
        "schema_version": SCHEMA_VERSION,
        "generator": "scripts/companion_tool.py",
        "entries": draft,
    }


def manifest_text(root: Path) -> str:
    return _manifest_text(build_manifest(root))


def _manifest_text(manifest: dict[str, object]) -> str:
    return json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _pinned_contracts(root: Path) -> tuple[list[str] | None, str | None]:
    """Read the checked-in cross-repo contract registry shared by both repositories."""
    registry = root / CONTRACT_REGISTRY
    if not registry.is_file():
        return None, f"MISSING cross-repo contract registry: {CONTRACT_REGISTRY}"
    text, _ = _read(registry)
    pinned = []
    for line in text.splitlines():
        entry = line.split("#", 1)[0].strip()
        if entry:
            pinned.append(entry)
    return sorted(set(pinned)), None


def verify_contract_registry(root: Path, manifest: dict[str, object]) -> list[str]:
    """Fail when the emitted contract identifiers drift from the pinned registry.

    Each repository builds its manifest alone, so nothing else can notice one side
    adding, renaming or silently losing a shared identifier.
    """
    pinned, error = _pinned_contracts(root)
    if pinned is None:
        return [error or ""]
    emitted = set()
    for entry in manifest["entries"]:  # type: ignore[index]
        field = entry.get("cross_repo_contracts") or {}  # type: ignore[union-attr]
        emitted.update(field.get("value") or [])
    errors = []
    for missing in sorted(set(pinned) - emitted):
        errors.append(
            f"MISSING cross-repo contract '{missing}': pinned in {CONTRACT_REGISTRY} but no "
            f"companion declares it. Restore the declaration or retire it in both repositories."
        )
    for extra in sorted(emitted - set(pinned)):
        errors.append(
            f"UNPINNED cross-repo contract '{extra}': declared in a companion but absent from "
            f"{CONTRACT_REGISTRY}. Add it there and in the companion repository."
        )
    return errors


def write_or_check_manifest(root: Path, output: Path, check: bool) -> list[str]:
    manifest = build_manifest(root)
    errors = verify_contract_registry(root, manifest)
    if errors:
        return errors
    expected = _manifest_text(manifest)
    if check:
        if not output.is_file():
            return [f"MISSING generated context manifest: {output}"]
        actual, _ = _read(output)
        return [] if actual == expected else [f"STALE generated context manifest: {output}"]
    output.parent.mkdir(parents=True, exist_ok=True)
    _write(output, expected)
    return []


def _resolve_target(entries: list[dict[str, object]], target: str) -> dict[str, object]:
    normalized = target.replace("\\", "/").lstrip("./")
    exact = [e for e in entries if normalized in {e["source"]["value"], e["companion"]["value"]}]  # type: ignore[index]
    if len(exact) == 1:
        return exact[0]
    symbol = [e for e in entries if any(normalized == marker or normalized in marker for marker in e["markers"]["value"])]  # type: ignore[index]
    if len(symbol) == 1:
        return symbol[0]
    if not exact and not symbol:
        raise CompanionError(f"target not found in manifest: {target}")
    raise CompanionError(f"target is ambiguous; use a source path: {target}")


def build_pack(
    root: Path,
    target: str,
    profile: str,
    output: Path | None,
    list_only: bool,
    max_bytes: int,
    max_files: int,
) -> dict[str, object]:
    manifest = build_manifest(root)
    entries: list[dict[str, object]] = manifest["entries"]  # type: ignore[assignment]
    entry = _resolve_target(entries, target)
    by_source = {e["source"]["value"]: e for e in entries}  # type: ignore[index]
    selected = {entry["source"]["value"]}  # type: ignore[index]
    if profile in {"edit", "review", "cross-repo"}:
        selected.update(
            dep["path"] for dep in entry["direct_dependencies"] if dep.get("required") and dep["path"] in by_source  # type: ignore[index]
        )
    if profile in {"review", "cross-repo"}:
        selected.update(dep["path"] for dep in entry["high_risk_dependents"] if dep["path"] in by_source)  # type: ignore[index]
    selected_entries = [by_source[path] for path in sorted(selected)]
    if len(selected_entries) > max_files:
        raise CompanionError(
            f"pack needs {len(selected_entries)} files, above --max-files={max_files}"
        )
    files: list[tuple[str, bytes]] = []
    for selected_entry in selected_entries:
        companion_rel = selected_entry["companion"]["value"]  # type: ignore[index]
        files.append((companion_rel, (root / companion_rel).read_bytes()))
    pack_meta = {
        "schema_version": SCHEMA_VERSION,
        "profile": profile,
        "target": entry["source"]["value"],  # type: ignore[index]
        "files": [name for name, _ in files],
        "external_contracts": entry["cross_repo_contracts"]["value"] if profile == "cross-repo" else [],  # type: ignore[index]
    }
    metadata = (json.dumps(pack_meta, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    files.append(("context-pack.json", metadata))
    total_bytes = sum(len(data) for _, data in files)
    estimate = {
        "profile": profile,
        "target": pack_meta["target"],
        "files": [name for name, _ in files],
        "file_count": len(files),
        "uncompressed_bytes": total_bytes,
        "estimated_tokens": math.ceil(total_bytes / 4),
        "sha256_inputs": hashlib.sha256(
            b"".join(name.encode() + b"\0" + data for name, data in files)
        ).hexdigest(),
    }
    if total_bytes > max_bytes:
        raise CompanionError(
            f"pack estimate is {total_bytes} bytes, above --max-bytes={max_bytes}"
        )
    if not list_only:
        assert output is not None
        output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for name, data in files:
                info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                archive.writestr(info, data)
        estimate["output"] = output.as_posix()
        estimate["zip_bytes"] = output.stat().st_size
        estimate["zip_sha256"] = hashlib.sha256(output.read_bytes()).hexdigest()
    return estimate


def _root(value: str | None) -> Path:
    return Path(value).resolve() if value else Path(__file__).resolve().parents[1]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", help="repository root (defaults to the script's repository)")
    sub = parser.add_subparsers(dest="command", required=True)

    sync_parser = sub.add_parser("sync", help="verify or synchronize supported source fences")
    sync_parser.add_argument("--check", action="store_true", help="report drift without writing")
    sync_parser.add_argument("paths", nargs="*")

    manifest_parser = sub.add_parser("manifest", help="generate the context manifest")
    manifest_parser.add_argument("--check", action="store_true", help="report a stale manifest without writing")
    manifest_parser.add_argument("--output", default="docs/context-manifest.json")

    pack_parser = sub.add_parser("pack", help="list or build a bounded context ZIP")
    pack_parser.add_argument("target", help="source/companion path or unique marker symbol")
    pack_parser.add_argument("--profile", choices=("understand", "edit", "review", "cross-repo"), default="understand")
    pack_parser.add_argument("--output")
    pack_parser.add_argument("--list", action="store_true", dest="list_only")
    pack_parser.add_argument("--max-bytes", type=int, default=2_000_000)
    pack_parser.add_argument("--max-files", type=int, default=25)

    args = parser.parse_args(argv)
    root = _root(args.repo_root)
    try:
        if args.command == "sync":
            checked, changed, errors = sync(root, args.paths, args.check)
            for error in errors:
                print(error, file=sys.stderr)
            if errors:
                return 1
            action = "verified" if args.check else "synchronized"
            print(f"companion code {action}: {checked} source files ({changed} companion files differed)")
            return 0
        if args.command == "manifest":
            output = (root / args.output).resolve() if not Path(args.output).is_absolute() else Path(args.output)
            errors = write_or_check_manifest(root, output, args.check)
            for error in errors:
                print(error, file=sys.stderr)
            if errors:
                return 1
            print(f"context manifest {'verified' if args.check else 'written'}: {output}")
            return 0
        target_slug = re.sub(r"[^A-Za-z0-9_.-]+", "-", Path(args.target).stem).strip("-") or "target"
        output = None if args.list_only else Path(args.output or f"context-{target_slug}-{args.profile}.zip")
        if output is not None and not output.is_absolute():
            output = (Path.cwd() / output).resolve()
        estimate = build_pack(root, args.target, args.profile, output, args.list_only, args.max_bytes, args.max_files)
        print(json.dumps(estimate, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    except (CompanionError, OSError, UnicodeError) as exc:
        print(f"companion tool error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
