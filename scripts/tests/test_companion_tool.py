"""Unit tests for the TypeScript companion fidelity tooling."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from companion_tool import (  # noqa: E402
    CompanionError,
    _mask_ts,
    companion_for_source,
    fence_language,
    parse_source,
    source_kind,
    verify_pair,
)


class TempRepo:
    """A throwaway directory that writes source/companion pairs on demand."""

    def __init__(self) -> None:
        self._dir = tempfile.TemporaryDirectory()
        self.root = Path(self._dir.name)

    def write(self, relative: str, text: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def cleanup(self) -> None:
        self._dir.cleanup()


class SourceKindTests(unittest.TestCase):
    def test_typescript_suffixes_are_supported(self) -> None:
        self.assertEqual(source_kind(Path("a.ts")), "typescript")
        self.assertEqual(source_kind(Path("a.tsx")), "typescript")
        self.assertEqual(source_kind(Path("a.d.ts")), "typescript")

    def test_unsupported_suffixes_have_no_kind(self) -> None:
        self.assertIsNone(source_kind(Path("a.css")))
        self.assertIsNone(source_kind(Path("a.json")))
        self.assertIsNone(source_kind(Path("a.py")))

    def test_fence_language_distinguishes_tsx(self) -> None:
        self.assertEqual(fence_language(Path("a.ts")), "ts")
        self.assertEqual(fence_language(Path("a.tsx")), "tsx")

    def test_companion_appends_md_so_ts_and_tsx_never_collide(self) -> None:
        self.assertEqual(companion_for_source(Path("a.ts")), Path("a.ts.md"))
        self.assertEqual(companion_for_source(Path("a.tsx")), Path("a.tsx.md"))


class MaskTests(unittest.TestCase):
    def test_masking_preserves_length_and_newlines(self) -> None:
        text = 'const a = "x{y}";\nconst b = 1;\n'
        masked = _mask_ts(text)
        self.assertEqual(len(masked), len(text))
        self.assertEqual(masked.count("\n"), text.count("\n"))

    def test_braces_inside_strings_are_masked(self) -> None:
        self.assertNotIn("{", _mask_ts('const a = "{";'))
        self.assertNotIn("{", _mask_ts("const a = '{';"))

    def test_template_literal_interpolation_is_masked_whole(self) -> None:
        self.assertNotIn("{", _mask_ts("const a = `x${ {b: 1} }y`;"))

    def test_regex_literal_is_masked_after_a_punctuator(self) -> None:
        self.assertNotIn("{", _mask_ts('const a = b.replace(/[{]/, "");'))

    def test_division_is_not_treated_as_a_regex(self) -> None:
        masked = _mask_ts("const a = b / c;\nconst d = {};\n")
        self.assertIn("{", masked)

    def test_regex_after_return_keyword_is_masked(self) -> None:
        masked = _mask_ts("function f() {\n  return /[{]/.test(s);\n}")
        self.assertEqual(masked.splitlines()[1], "  return      .test(s);")
        self.assertEqual(masked.splitlines()[0], "function f() {")


class ParseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = TempRepo()
        self.addCleanup(self.repo.cleanup)

    def test_leaf_blocks_follow_source_order(self) -> None:
        source = self.repo.write(
            "a.ts",
            "// md:Overview\n"
            'import { x } from "./x";\n'
            "\n"
            "// md:fn one\n"
            "export function one(): number {\n"
            "  return x;\n"
            "}\n",
        )
        blocks = parse_source(source)
        self.assertEqual([b.name for b in blocks], ["Overview", "fn one"])
        self.assertEqual(blocks[1].code.splitlines()[-1], "}")

    def test_semicolon_items_end_at_the_semicolon_not_the_brace(self) -> None:
        source = self.repo.write(
            "a.ts",
            "// md:T\n"
            "export type T = {\n"
            "  a: string;\n"
            "};\n"
            "\n"
            "// md:U\n"
            "export type U = number;\n",
        )
        blocks = parse_source(source)
        self.assertEqual(blocks[0].code.splitlines()[-1], "};")

    def test_arrow_const_ends_at_its_terminating_semicolon(self) -> None:
        source = self.repo.write(
            "a.ts",
            "// md:f\n"
            "export const f = (): number => {\n"
            "  return 1;\n"
            "};\n",
        )
        self.assertEqual(parse_source(source)[0].code.splitlines()[-1], "};")

    def test_code_before_the_first_marker_is_rejected(self) -> None:
        source = self.repo.write("a.ts", 'import { x } from "./x";\n\n// md:T\ntype T = 1;\n')
        with self.assertRaises(CompanionError) as raised:
            parse_source(source)
        self.assertIn("UNCOVERED code before first", str(raised.exception))

    def test_duplicate_markers_are_rejected(self) -> None:
        source = self.repo.write(
            "a.ts", "// md:T\ntype T = 1;\n\n// md:T\ntype U = 2;\n"
        )
        with self.assertRaises(CompanionError) as raised:
            parse_source(source)
        self.assertIn("duplicate source marker", str(raised.exception))

    def test_a_container_owns_no_code_and_its_members_are_sub_blocks(self) -> None:
        source = self.repo.write(
            "a.ts",
            "// md:class C\n"
            "export class C {\n"
            "  // md:class C > fn m\n"
            "  m(): number {\n"
            "    return 1;\n"
            "  }\n"
            "}\n",
        )
        blocks = parse_source(source)
        self.assertTrue(blocks[0].is_container)
        self.assertIsNone(blocks[0].code)
        self.assertFalse(blocks[1].is_container)

    def test_unmarked_code_in_a_container_preamble_is_rejected(self) -> None:
        source = self.repo.write(
            "a.ts",
            "// md:class C\n"
            "export class C {\n"
            "  private readonly n = 1;\n"
            "\n"
            "  // md:class C > fn m\n"
            "  m(): number {\n"
            "    return this.n;\n"
            "  }\n"
            "}\n",
        )
        with self.assertRaises(CompanionError) as raised:
            parse_source(source)
        self.assertIn("UNCOVERED code between container", str(raised.exception))

    def test_a_leaf_declaration_may_not_act_as_a_container(self) -> None:
        source = self.repo.write(
            "a.ts",
            "// md:T\n"
            "export type T = {\n"
            "  // md:T > a\n"
            "  a: string;\n"
            "};\n",
        )
        with self.assertRaises(CompanionError) as raised:
            parse_source(source)
        self.assertIn("must be a class, interface, namespace", str(raised.exception))


class VerifyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = TempRepo()
        self.addCleanup(self.repo.cleanup)

    def _pair(self, source_text: str, companion_text: str) -> list[str]:
        source = self.repo.write("a.ts", source_text)
        companion = self.repo.write("a.ts.md", companion_text)
        return verify_pair(source, companion)

    def test_a_faithful_pair_reports_nothing(self) -> None:
        errors = self._pair(
            "// md:T\nexport type T = number;\n",
            "```ts\n// md:T\nexport type T = number;\n```\n",
        )
        self.assertEqual(errors, [])

    def test_a_truncated_fence_is_reported(self) -> None:
        errors = self._pair(
            "// md:fn f\nexport function f(): number {\n  return 1;\n}\n",
            "```ts\n// md:fn f\nexport function f(): number {\n```\n",
        )
        self.assertTrue(any(e.startswith("STALE/TRUNCATED") for e in errors))

    def test_a_missing_fence_is_reported(self) -> None:
        errors = self._pair("// md:T\nexport type T = number;\n", "no fence here\n")
        self.assertTrue(any(e.startswith("MISSING fence") for e in errors))

    def test_an_orphan_fence_is_reported(self) -> None:
        errors = self._pair(
            "// md:T\nexport type T = number;\n",
            "```ts\n// md:T\nexport type T = number;\n```\n"
            "```ts\n// md:gone\nexport type G = 1;\n```\n",
        )
        self.assertTrue(any(e.startswith("ORPHAN fence") for e in errors))

    def test_reordered_fences_are_reported(self) -> None:
        errors = self._pair(
            "// md:A\nexport type A = 1;\n\n// md:B\nexport type B = 2;\n",
            "```ts\n// md:B\nexport type B = 2;\n```\n"
            "```ts\n// md:A\nexport type A = 1;\n```\n",
        )
        self.assertTrue(any(e.startswith("REORDERED") for e in errors))

    def test_a_container_may_not_carry_a_fence(self) -> None:
        errors = self._pair(
            "// md:class C\n"
            "export class C {\n"
            "  // md:class C > fn m\n"
            "  m(): number {\n"
            "    return 1;\n"
            "  }\n"
            "}\n",
            "```ts\n// md:class C\nexport class C {\n```\n"
            "```ts\n  // md:class C > fn m\n"
            "  m(): number {\n    return 1;\n  }\n```\n",
        )
        self.assertTrue(any(e.startswith("CONTAINER") for e in errors))

    def test_a_tsx_companion_uses_a_tsx_fence(self) -> None:
        source = self.repo.write(
            "a.tsx", "// md:fn f\nexport function f(): number {\n  return 1;\n}\n"
        )
        companion = self.repo.write(
            "a.tsx.md",
            "```tsx\n// md:fn f\nexport function f(): number {\n  return 1;\n}\n```\n",
        )
        self.assertEqual(verify_pair(source, companion), [])


if __name__ == "__main__":
    unittest.main()
