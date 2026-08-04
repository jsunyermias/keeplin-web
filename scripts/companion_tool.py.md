# `scripts/companion_tool.py` — the companion verifier, synchronizer and pack builder

Companion for `scripts/companion_tool.py`. Python carries **no mechanical contract** in
this repository — `source_kind` recognizes only TypeScript and shell — so this file is a
convention companion. It is not walked by `scripts/check-docs.sh` and its content is not
verified against the source. Treat every quotation below as illustrative, and the source as
authoritative.

The tool is nonetheless covered by tests: `npm run check:tooling` runs
`scripts/tests/test_companion_tool.py`, which is what stops a defect in the checker from
silently reporting a broken contract as green.

---

## What this file configures

Nothing — it is the implementation behind the three shell wrappers:

| Wrapper | Subcommand | Purpose |
|---|---|---|
| `scripts/sync-companion-code` | `sync` | verify or repair fence fidelity |
| `scripts/context-pack manifest` | `manifest` | generate or check `docs/context-manifest.json` |
| `scripts/context-pack` | `pack` | build a bounded context ZIP |

It is a port of `jsunyermias/keeplin`'s `scripts/companion_tool.py`, keeping the
architecture, the CLI and the manifest/pack machinery, and replacing the Rust grammar with
a TypeScript one. The decision and the exhaustive list of divergences are in
[`docs/adr/0001-companion-contract-for-typescript.md`](../docs/adr/0001-companion-contract-for-typescript.md).

**Standard library only.** No third-party import, no virtualenv, no lockfile. The docs
check must run on a clean checkout with nothing installed, which is also why CI can run it
before `npm ci`.

## How it works

Four stages, each independently testable:

### 1. Masking — `_mask_ts`

Blanks out comments, string literals, template literals and regex literals **in place**,
preserving byte positions and newlines so a masked offset still maps to the same source
line. Only the masked text drives brace balancing, so a brace, quote or semicolon inside a
string can never terminate a block early.

Template literals are masked whole, interpolations included: `${…}` braces are balanced by
construction, so consuming the entire literal is both correct for brace counting and
simpler than recursing into it.

Regex literals are the one genuinely undecidable case — `/` is division or a regex opener
depending on the preceding token, and deciding it exactly requires a parser. The tool uses
the standard heuristic: a regex is admitted after a punctuator (`( , = : [ ! & | ? { ; …`)
or after a keyword that cannot end an expression (`return`, `typeof`, `case`, …), and
treated as division otherwise. Both directions are unit-tested.

### 2. Block extraction — `_item_kind`, `_extract_item`, `_parse_ts_source`

`_item_kind` classifies the first non-decorator line after a marker by keyword, having
stripped `export`, `default`, `declare`, `abstract` and `async`. The kind selects the
terminator: `import`, `export`, `const`, `let`, `var` and `type` end at their top-level
`;`; everything else ends at the brace that closes it. Both rules also accept whichever
comes first, so an unclassified construct still terminates.

`_parse_ts_source` walks the markers in order. A marker whose successor starts with
`"<name> >"` is a **container**: it owns no code, and `_container_preamble_error` verifies
that nothing but the declaration, its decorators and its closing punctuation sits between
it and its first child. Everything else is a **leaf**, extending to just before the next
marker with trailing blank lines and surrounding closing braces trimmed.

Extraction is line-granular, which is what makes a trailing `;` on the same line as the
closing brace part of the block without special handling.

### 3. Verification — `verify_pair`

Compares the parsed blocks against the fences in the companion and reports six distinct
verdicts: `STALE/TRUNCATED`, `MISSING fence`, `MISSING container section`, `ORPHAN fence`,
`DUPLICATE fence`, `CONTAINER … must not have a fence`, plus `REORDERED` when leaf order
diverges from source order. Comparison normalizes CRLF to LF and nothing else.

### 4. Synchronization — `sync`

In write mode, rewrites fence bodies by byte range, in reverse order so earlier offsets
stay valid. It only ever replaces the interior of a fence whose first line is a valid
marker: prose, headings, tables and delimiters are untouched, which is what makes running
it safe on a companion someone has carefully written. A pair with any non-`STALE` error is
skipped rather than repaired, so a structural problem is reported instead of being papered
over.

## Divergences from the `keeplin` original

- `source_kind` recognizes `.ts`/`.tsx` and shell; SQL support is dropped (a frontend has
  no migrations).
- `companion_for_source` **appends** `.md` for every kind, so `Foo.ts` and `Foo.tsx` cannot
  collide.
- `fence_language` returns `tsx` for a `.tsx` source and `ts` otherwise.
- `IGNORED_DIRS` covers `node_modules`, `dist` and `coverage`.
- `RISK_RULES` is retuned for frontend concerns (`token`, `credential`, `cors`, `xss`,
  `localstorage`, …).
- `_test_command` emits npm/Vitest commands instead of `cargo test -p …`.
- Leading scaffolding permits only a BOM and blank lines: TypeScript has no analogue of
  Rust's `#![...]` crate attributes.

## Cross-file couplings

- `companion_for_source` here must agree with `md="${src}.md"` in `scripts/check-docs.sh` —
  they encode the same rule for two consumers, and a disagreement makes one check pass
  while the other reports every file missing.
- `fence_language` here must agree with the fence-open pattern `/^```tsx?$/` in
  `check-docs.sh`'s elision check.
- `IGNORED_DIRS` here must stay in step with the `-prune` list in `check-docs.sh` and with
  `.gitignore`.
- `CONTRACT_REGISTRY` points at `docs/cross-repo-contracts.txt`, which must also exist,
  with the same identifiers, in `jsunyermias/keeplin`.
- The rules implemented here are the rules stated in
  `docs/templates/source-module.md`. Changing one means changing all three — template,
  tool and shell check — in one pull request, with an ADR.

## Verification

`npm run check:tooling` — 25 unit tests covering masking (including the division-versus-
regex distinction in both directions), block termination for both terminator kinds,
container and leaf classification, rejection of code before the first marker, rejection of
duplicate markers, rejection of unmarked container preambles, and each verifier verdict.

`npm run check:docs` then exercises the tool against the real repository.
