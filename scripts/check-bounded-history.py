#!/usr/bin/env python3
"""Require the bounded-history anchor, and surrounding prose, in the manually enrolled surfaces.

Two assertions per surface:

1. The exact anchor line is present, raw. This checker does not parse Markdown or enforce
   rendered visibility: an anchor inside an HTML comment or a fenced code block satisfies the
   deliberately narrow enrolment contract.
2. Some line other than the anchor also discusses truncation. Without this, every explanatory
   paragraph could be deleted while the check stayed green -- the anchor would certify a
   limitation the document no longer explains.

What (2) buys is a bar, not a guarantee: it raises "delete everything but one line" to "delete
everything but two lines". It cannot tell whether the surviving prose is correct, complete, or
even about this limitation. The claim itself is carried by the anchor sentence, which states the
limitation rather than merely marking it; (2) protects the explanation, not the claim.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Sequence


ANCHOR = (
    "Bounded-history anchor: terminal truncation can erase reification history and "
    "enable advisory convergence."
)
SURFACES = ("AGENTS.md", ".github/scripts/README.md", "docs/review-stalls.md")
CLAIM = "truncat"


def _read(path: Path) -> tuple[bool, bool]:
    lines = path.read_text(encoding="utf-8").splitlines()
    carries_anchor = ANCHOR in lines
    explains = any(CLAIM in line.lower() for line in lines if line != ANCHOR)
    return carries_anchor, explains


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) > 1:
        print("usage: check-bounded-history.py [root]", file=sys.stderr)
        return 2
    root = Path(arguments[0]).resolve() if arguments else Path(__file__).resolve().parents[1]
    failed = False
    for surface in SURFACES:
        path = root / surface
        if not path.is_file():
            print(f"BOUNDED HISTORY: {surface} is missing from {root}")
            failed = True
            continue
        try:
            carries_anchor, explains = _read(path)
        except (OSError, UnicodeError) as error:
            print(f"BOUNDED HISTORY: cannot read {surface} from {root}: {error}")
            failed = True
            continue
        if not carries_anchor:
            print(f"BOUNDED HISTORY: {surface} does not carry the exact bounded-history anchor")
            failed = True
        if not explains:
            print(
                f"BOUNDED HISTORY: {surface} carries the anchor but no longer explains it -- "
                f"no line other than the anchor mentions {CLAIM!r}"
            )
            failed = True
    if failed:
        print("\nThe required standalone anchor is:")
        print(f"  {ANCHOR}")
        print(f"\nSome other line in the same document must also discuss {CLAIM!r}.")
        return 1
    print(
        f"bounded-history check OK: {len(SURFACES)} surfaces carry the exact anchor "
        f"and still explain it"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
