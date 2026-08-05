#!/usr/bin/env python3
"""Require every `test_*` identifier cited in prose to resolve to a test that exists.

Documentation in this repository names its mechanisms: a companion says which test pins a
property, a CI comment says which test closes a gap. Nothing checked that the named test was
real, so a rename left the prose citing a test that no longer existed -- four times across the
review of PR #6, twice in the change that was fixing the previous two.

Scope, stated narrowly on purpose:

- It resolves **Python** test identifiers (`test_[a-z0-9_]+`) against `def <name>(` in
  scripts/tests/. JavaScript test names are arbitrary strings, not identifiers, so they are out
  of reach of a symbol match; the skip-list's 15 names are pinned instead by
  test_every_skipped_name_matches_exactly_one_real_test, which compares against the runner.
- It proves the cited test **exists**. It does not and cannot prove the cited test asserts what
  the surrounding sentence claims. Saying otherwise here would be the same defect this checker
  was written to catch.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Sequence


DEFINITIONS = ("scripts/tests",)
SURFACES = ("*.md", ".github/workflows/*.yml", ".github/scripts/*.txt")
PRUNE = {"node_modules", "graphify-out", "dist", "coverage", ".git"}
DEFINED = re.compile(r"^\s*def (test_[a-z0-9_]+)\s*\(", re.MULTILINE)
# A citation is a bare identifier. `test_foo.py` is a filename, not a test, so a trailing
# extension disqualifies the match. The quantifier matches DEFINED's: an earlier `{3,}` meant a
# short name could be defined, cited, and silently unresolved -- a gap that depended on nobody
# writing `test_ab`.
CITED = re.compile(r"\btest_[a-z0-9_]+\b(?!\.py)")


def _defined(root: Path) -> set[str]:
    names: set[str] = set()
    for directory in DEFINITIONS:
        for path in sorted((root / directory).rglob("*.py")):
            names.update(DEFINED.findall(path.read_text(encoding="utf-8")))
    return names


def _surfaces(root: Path) -> list[Path]:
    paths: list[Path] = []
    for pattern in SURFACES:
        for path in root.glob(pattern) if "/" in pattern else root.rglob(pattern):
            if not PRUNE & set(path.relative_to(root).parts) and path.is_file():
                paths.append(path)
    return sorted(set(paths))


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) > 1:
        print("usage: check-doc-identifiers.py [root]", file=sys.stderr)
        return 2
    root = Path(arguments[0]).resolve() if arguments else Path(__file__).resolve().parents[1]
    defined = _defined(root)
    if not defined:
        print(f"DOC IDENTIFIERS: no test definitions found under {DEFINITIONS[0]}, so this")
        print("check would pass vacuously. Refusing.")
        return 1
    failed = False
    citations = 0
    for path in _surfaces(root):
        relative = path.relative_to(root)
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as error:
            print(f"DOC IDENTIFIERS: cannot read {relative}: {error}")
            failed = True
            continue
        for number, line in enumerate(lines, start=1):
            for name in CITED.findall(line):
                citations += 1
                if name not in defined:
                    print(f"DOC IDENTIFIERS: {relative}:{number} cites {name}, which does not exist")
                    failed = True
    if failed:
        print("\nProse that names a test must name one that exists. Rename the citation, or")
        print("restore the test. This check resolves the name only; whether that test asserts")
        print("what the sentence claims is still a reader's judgement.")
        return 1
    print(f"doc-identifier check OK: {citations} cited test names all resolve")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
