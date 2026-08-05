#!/usr/bin/env python3
"""Verify that every file ported verbatim from keeplin still matches its pinned upstream hash.

This detects local drift -- an edit, a formatter pass, a merge resolution -- without network
access. It does NOT detect that upstream has moved on: the pinned commit is a fixed point, so a
passing check means "identical to keeplin at that commit", never "up to date with keeplin".
Remote drift needs a fetch, which this checker deliberately does not do.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from typing import Sequence


MANIFEST = Path(".github/scripts/ported-from-keeplin.sha256")


def _parse(text: str) -> list[tuple[str, str]]:
    entries = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        digest, _, path = stripped.partition("  ")
        if not digest or not path:
            raise ValueError(f"malformed manifest line: {line!r}")
        entries.append((digest, path))
    return entries


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) > 1:
        print("usage: check-ported-files.py [root]", file=sys.stderr)
        return 2
    root = Path(arguments[0]).resolve() if arguments else Path(__file__).resolve().parents[1]
    manifest = root / MANIFEST
    if not manifest.is_file():
        print(f"PORTED FILES: manifest is missing from {root}")
        return 1
    try:
        entries = _parse(manifest.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as error:
        print(f"PORTED FILES: cannot read the manifest: {error}")
        return 1
    if not entries:
        print("PORTED FILES: the manifest lists no files, so it proves nothing")
        return 1
    failed = False
    for expected, relative in entries:
        path = root / relative
        if not path.is_file():
            print(f"PORTED FILES: {relative} is missing from {root}")
            failed = True
            continue
        try:
            actual = _digest(path)
        except OSError as error:
            print(f"PORTED FILES: cannot read {relative}: {error}")
            failed = True
            continue
        if actual != expected:
            print(f"PORTED FILES: {relative} no longer matches its pinned upstream hash")
            print(f"  expected {expected}")
            print(f"  actual   {actual}")
            failed = True
    if failed:
        print("\nThese files are verbatim copies from jsunyermias/keeplin. Do not edit them here:")
        print("change them upstream, then re-port and regenerate the manifest from that commit.")
        return 1
    print(f"ported-files check OK: {len(entries)} files match their pinned upstream hashes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
