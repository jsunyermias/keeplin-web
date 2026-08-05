"""Require every prose enumeration of `check-docs.sh`'s checks to match the script.

The round-3 review objected that the companion said "the two delegated checks" while the script
had five, and the fix named them one by one so "the next addition has to touch a list rather than
a number". Check 14 was that next addition, and the ADR's enumeration went stale anyway.

A trap that only works when the author remembers it is not a trap. These tests read the check
numbers out of the script and require every place that enumerates them to agree.

What this does not do: it compares *numbers and lists*, never meanings. A companion row can
describe check 12 as something check 12 does not do, and nothing here notices. That half stays a
reader's judgement, as it does for `scripts/check-doc-identifiers.py`.
"""

import os
import re
import unittest
from pathlib import Path

REPO = Path(os.environ.get("CHECK_DOCS_REPO", Path(__file__).resolve().parents[2])).resolve()
SCRIPT = REPO / "scripts" / "check-docs.sh"
COMPANION = REPO / "scripts" / "check-docs.sh.md"
ADR = REPO / "docs" / "adr" / "0002-adopt-the-keeplin-review-loop.md"

HEADER_ENTRY = re.compile(r"^#\s+(\d+)\.\s", re.MULTILINE)
BODY_SECTION = re.compile(r"^# (\d+)\.\s", re.MULTILINE)
DELEGATION = re.compile(r"^if ! \./scripts/([^;\s]+)", re.MULTILINE)
TABLE_ROW = re.compile(r"^\| (\d+) \|", re.MULTILINE)
SHORT_CIRCUIT = re.compile(r"Checks ([\d, and]+) each assign")
SPELLED = re.compile(r"documenting the ([a-z]+) checks")
ADR_RANGE = re.compile(r"checks (\d+) to (\d+) run repository-wide")

NUMBER_WORDS = {
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
}


class CheckDocsInventory(unittest.TestCase):
    def setUp(self):
        whole = SCRIPT.read_text(encoding="utf-8")
        # The header comment enumerates the checks; the body implements them, and its section
        # comments share the `# N.` shape. `set -uo pipefail` is the boundary between them.
        self.header, _, self.body = whole.partition("set -uo pipefail")
        self.assertTrue(self.body, "the shell-options line that separates header from body is gone")
        self.script = whole
        self.companion = COMPANION.read_text(encoding="utf-8")
        self.adr = ADR.read_text(encoding="utf-8")

    def header_numbers(self):
        numbers = [int(n) for n in HEADER_ENTRY.findall(self.header)]
        self.assertTrue(numbers, "no numbered entries parsed from the script's header comment")
        return numbers

    def delegated_numbers(self):
        """Check numbers whose body section invokes a ./scripts/ helper."""
        sections = list(BODY_SECTION.finditer(self.body))
        self.assertTrue(sections, "no numbered body sections parsed from the script")
        delegated = []
        for index, match in enumerate(sections):
            end = sections[index + 1].start() if index + 1 < len(sections) else len(self.body)
            if DELEGATION.search(self.body[match.start():end]):
                delegated.append(int(match.group(1)))
        return delegated

    def test_the_header_enumerates_a_contiguous_run_from_one(self):
        numbers = self.header_numbers()
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)))

    def test_the_companion_table_covers_exactly_the_checks_the_script_defines(self):
        # Scoped to the overview table. Every companion also carries a `## Coverage checklist`
        # whose rows share the `| N |` shape, and counting those too would compare the wrong
        # table -- the kind of near-miss this whole file exists to stop.
        _, _, after = self.companion.partition("| # | Check | Rule |")
        table, _, _ = after.partition("\n\n")
        rows = [int(n) for n in TABLE_ROW.findall(table)]
        self.assertEqual(rows, self.header_numbers())

    def test_the_spelled_out_count_matches_the_real_one(self):
        """`documenting the fourteen checks` is the sentence that went stale twice."""
        match = SPELLED.search(self.companion)
        self.assertIsNotNone(match, "the companion no longer spells out a check count")
        word = match.group(1)
        self.assertIn(word, NUMBER_WORDS, f"unrecognized number word {word!r}")
        self.assertEqual(NUMBER_WORDS[word], len(self.header_numbers()))

    def test_the_short_circuit_list_names_every_delegated_check(self):
        """The list the round-3 fix turned into a trap. This is the trap, mechanized."""
        match = SHORT_CIRCUIT.search(self.companion)
        self.assertIsNotNone(match, "the companion no longer enumerates the delegated checks")
        listed = sorted(int(n) for n in re.findall(r"\d+", match.group(1)))
        self.assertEqual(listed, sorted(self.delegated_numbers()))

    def test_the_adr_range_reaches_the_last_check(self):
        """Sixth occurrence of the class: the ADR still said `checks 10 to 13`."""
        match = ADR_RANGE.search(self.adr)
        self.assertIsNotNone(match, "ADR 0002 no longer states a repository-wide check range")
        self.assertEqual(int(match.group(2)), max(self.header_numbers()))

    def test_every_delegated_helper_named_in_the_script_exists(self):
        for name in DELEGATION.findall(self.body):
            with self.subTest(helper=name):
                self.assertTrue((REPO / "scripts" / name).is_file())


if __name__ == "__main__":
    unittest.main()
