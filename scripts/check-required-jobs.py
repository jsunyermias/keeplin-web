#!/usr/bin/env python3
"""Require the evaluator's REQUIRED_JOBS to name jobs that .github/workflows/ci.yml defines.

The evaluator is a verbatim copy and cannot be edited here, so this checker exists outside it.
It reads the REQUIRED_JOBS array literal out of check-review-loop.js and the job display names
out of ci.yml, and fails when a required job is not a job CI reports.

The parsing is deliberately shallow -- a regex over an array of string literals, and a regex over
`name:` at job-definition indentation. It is not a JavaScript parser and not a YAML parser. It
holds because both shapes are fixed and simple; it fails closed, and loudly, if either stops
looking the way it looks today, which is the correct outcome for a checker guarding a coupling
that has no compiler.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Sequence


EVALUATOR = Path(".github/scripts/check-review-loop.js")
WORKFLOW = Path(".github/workflows/ci.yml")
REQUIRED_JOBS = re.compile(r"^const REQUIRED_JOBS = \[(.*?)\];", re.MULTILINE)
STRING_LITERAL = re.compile(r'"((?:[^"\\]|\\.)*)"')
JOB_NAME = re.compile(r"^    name: (.+?)\s*$", re.MULTILINE)


def _required_jobs(source: str) -> list[str]:
    match = REQUIRED_JOBS.search(source)
    if match is None:
        raise ValueError("no `const REQUIRED_JOBS = [...];` array literal found")
    literals = STRING_LITERAL.findall(match.group(1))
    if not literals:
        raise ValueError("REQUIRED_JOBS contains no string literals")
    return [literal.encode().decode("unicode_escape") for literal in literals]


def _job_names(source: str) -> list[str]:
    names = [name.strip().strip("\"'") for name in JOB_NAME.findall(source)]
    if not names:
        raise ValueError("no job `name:` entries found at job-definition indentation")
    return names


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) > 1:
        print("usage: check-required-jobs.py [root]", file=sys.stderr)
        return 2
    root = Path(arguments[0]).resolve() if arguments else Path(__file__).resolve().parents[1]
    evaluator, workflow = root / EVALUATOR, root / WORKFLOW
    for path, label in ((evaluator, EVALUATOR), (workflow, WORKFLOW)):
        if not path.is_file():
            print(f"REQUIRED JOBS: {label} is missing from {root}")
            return 1
    try:
        required = _required_jobs(evaluator.read_text(encoding="utf-8"))
        defined = _job_names(workflow.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as error:
        print(f"REQUIRED JOBS: cannot determine the coupling: {error}")
        return 1
    missing = [job for job in required if job not in defined]
    if missing:
        print("REQUIRED JOBS: the evaluator requires jobs that CI does not define:")
        for job in missing:
            print(f"  {job!r}")
        print(f"\n{WORKFLOW} defines: {sorted(defined)!r}")
        print(
            "\nAn armed evaluator would wait forever for a job nobody reports, which looks\n"
            "exactly like a legitimate stall. Rename the CI job back, or re-port an evaluator\n"
            "whose REQUIRED_JOBS matches -- do not edit the verbatim copy here."
        )
        return 1
    print(f"required-jobs check OK: {len(required)} required jobs are all defined by CI")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
