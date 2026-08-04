<!--
  TEMPLATE (v1.0.0, mechanically verified): companion doc for a source module
  (`foo.ts` -> `foo.ts.md`, same directory). Use for every `.ts` and `.tsx` file —
  modules, ambient declaration files (`.d.ts`), configuration modules
  (`vite.config.ts`) and test files (`*.test.ts`); for test files each top-level
  `test(...)` call is simply a block.

  RELATIONSHIP TO `jsunyermias/keeplin`. This template is the TypeScript sibling of
  `keeplin/docs/templates/source-module.md` (v2.5.0). The nine HARD RULES are the same
  contract with the same numbering; only the grammar-bound details differ, and every
  such difference is listed under "TYPESCRIPT DIVERGENCES" below. Read a rule here as
  authoritative for this repository.

  ══════════════════════════════ HARD RULES ══════════════════════════════
  CI (`scripts/check-docs.sh`) mechanically verifies: the companion exists, it has a
  `## Graph context` section, every `// md:` marker in the source appears here, no marker
  is duplicated in the source, the Coverage checklist has exactly one row per marker,
  no elision pattern appears inside any TypeScript fence, the source carries no comment
  lines other than `// md:` markers, every TypeScript fence is exactly faithful to its
  source leaf, and no unmarked item hides in a container's preamble.
  Line endings are normalized to LF; indentation, blank lines, decorators, signatures and
  bodies are not normalized. A file that violates any rule is an INCOMPLETE migration, no
  matter how good the prose is.

  RULE 1 — COMPLETE CODE, ALWAYS. Every leaf-block section embeds the block's code
  complete and verbatim in a ```ts fence (```tsx for a `.tsx` source): character-for-
  character as it appears in the source, including the `// md:` marker comment, all
  decorators and the full body.

  RULE 2 — NO ELISION, EVER. Forbidden inside code fences: `// ...`, `/* ... */`,
  `// snip`, `// rest unchanged`, `// (as before)`, omitted function bodies, collapsed
  switch cases, elided interface members, "signature only". There are no exceptions — CI
  greps for these patterns. If the code feels too long to embed, the block is too big:
  split it in the source into smaller blocks, each with its own marker — never shorten
  the code instead.

  RULE 3 — SIGNATURE ≠ CODE. The signature quoted in **Identification** never
  substitutes the fence. A section without its **Code** fence is unfinished work.

  RULE 4 — 1:1:1 CORRESPONDENCE. Each block in the source has exactly one `// md:` marker,
  exactly one section here (header chain = marker path), and exactly one row in the
  Coverage checklist. Nothing in the source without a section; no section without code.
  NEVER group blocks into one checklist row (no `| 5–17 |` ranges) — CI counts rows
  against markers and fails on grouped rows.

  RULE 5 — WHAT A BLOCK IS. A block is a section of code that implements one function
  or feature: the imports group; a type definition (`type`/`interface`/`enum`); a
  function declaration; a `const`/`let` binding; a small class documented as a unit; one
  method of a large class; one test function; an ambient `declare module` declaration; or
  a small group of statements that only make sense together (e.g. an application
  bootstrap). Blocks follow source order.

  RULE 6 — CONTAINERS vs LEAVES. A `class`, `interface`, `namespace`, `module` or
  `describe(...)` block whose members are documented individually is a CONTAINER: its
  section has NO code fence; its **Code** subsection reads "Members documented as
  sub-blocks below: …". A class with ≤ 3 short members MAY instead be one leaf block
  with the whole class in a single fence. Never both (no duplicated code), never neither.
  A `type` alias, an `enum`, a function and a `const` are always leaves: they can never
  be containers, and `parse_source` rejects the attempt by name.

  CONTAINER PREAMBLE IS SCAFFOLDING — AND SCAFFOLDING IS ONLY THIS. A container's own
  structural lines are not block content and carry no fence: the `class`/`interface`/
  `namespace`/`module`/`describe` declaration with its type parameters, `extends` and
  `implements` clauses, its decorators, and the braces, parentheses, commas, semicolons
  and arrow token that close the declaration. That list is exhaustive and mechanically
  enforced. EVERY other line between a container's marker and its first child marker is
  real code and needs its own marker and leaf section: fields, index signatures, static
  initializers, nested classes, helper functions, imports.
  `scripts/sync-companion-code --check` reports anything else as UNCOVERED and CI fails.
  A class field is the canonical case: mark it `// md:class Foo > field bar` and embed it
  verbatim, one leaf like any other. Prefer plain module-level functions over classes
  wherever the class exists only to carry collaborators — the flat form documents better
  and tree-shakes.

  RULE 7 — FIDELITY IS MECHANICAL. Run `scripts/sync-companion-code --check`: every
  leaf marker must own exactly one fence with identical content, while containers own no
  fence and no unmarked code in their preamble. The comparison normalizes CRLF/LF line
  endings and nothing else. The check detects stale, truncated, reordered, missing,
  orphan, duplicate and uncovered blocks. To repair ordinary drift, run
  `scripts/sync-companion-code path/to/file.ts`; it updates only existing fence bodies
  and leaves all authored prose intact. `scripts/check-docs.sh` runs this repo-wide;
  do not mark the migration done until it passes clean.

  Before the first marker, scaffolding is limited to an optional UTF-8 BOM and blank
  lines. A TypeScript module has no file-level preamble equivalent to Rust's
  `#![...]` attributes: imports belong to `Overview` (or another explicit leaf),
  otherwise the tool reports `UNCOVERED`. Synchronization edits raw fence-body byte
  ranges, so prose, delimiters and mixed EOL outside valid fences are preserved exactly.

  RULE 8 — DEPENDENCIES ARE CONTRACTS. The **Dependencies** subsection is a bullet
  list, one bullet per dependency, in this shape:

      - `symbol` — {what it is used for here}; expects: {the behaviour/contract this
        block relies on}.

  Name the specific functions/methods used, not just the owning module. The "expects"
  half is the load-bearing part: it is what breaks if the dependency changes, and
  what a reader modifying the DEPENDENCY must preserve. Note silent-failure risks
  explicitly (e.g. "if X stops doing Y this degrades quietly, no type error" — the
  common case when a wire type drifts from the daemon it mirrors). `—` stays valid for
  pure delegation. **Used by** keeps the call-site + purpose form.

  RULE 9 — THE CODE IS UNCOMMENTED. The source carries NO explanatory comments:
  no `//` lines, no `/** */` JSDoc, no `/* */` blocks, no trailing comments, no JSX
  `{/* */}` comments. The only comment lines allowed are `// md:` markers. All
  explanation lives in this companion — if the code needs a comment, write it
  here instead. CI (check 7) greps for stray comment lines and fails. Pragmas
  (`// @ts-expect-error`, `// eslint-disable-*`) are comments and are therefore banned:
  needing one is a signal to fix the types, and legitimising a class of pragma requires
  amending this template and `check-docs.sh` together.

  ═══════════════════════ TYPESCRIPT DIVERGENCES ════════════════════════
  The exhaustive list of where this template differs from the Rust original, so a reader
  who knows one can trust the other:

  1. COMPANION PATH. Rust strips the suffix (`rest.rs` -> `rest.md`). TypeScript APPENDS
     it (`http.ts` -> `http.ts.md`, `App.tsx` -> `App.tsx.md`). `Foo.ts` and `Foo.tsx`
     are both legal in one directory and would collide under the stripping rule; see
     `docs/adr/0001-companion-contract-for-typescript.md`.
  2. FENCE LANGUAGE. `ts` for a `.ts` source, `tsx` for a `.tsx` source. The language tag
     is part of the mechanical check: a `tsx` fence in a `.ts` companion is invisible to
     the verifier and reports as a MISSING fence.
  3. CONTAINERS. `impl`/`mod`/`trait` become `class`/`interface`/`namespace`/`module`/
     `describe`.
  4. BLOCK TERMINATION. `import`, `export`, `const`, `let`, `var` and `type` blocks end at
     their top-level `;`; everything else ends at the brace that closes it. Prettier runs
     with `semi: true` for exactly this reason — an omitted semicolon after
     `const f = () => {};` makes the block unterminatable and the tool reports it.
  5. NO CRATE SCAFFOLDING. Nothing may precede the first marker but a BOM and blanks.
  6. UNSUPPORTED SOURCES. `.css`, `.json`, `.html` and `.py` carry no mechanical contract.
     Configuration files still get a companion by convention — see
     `docs/templates/config-file.md`.

  Delete every HTML comment and every section that does not apply before committing.
-->

# `{{path/to/module.ts}}` — {{one-line purpose}}

Self-contained companion for `{{path/to/module.ts}}`. It documents **every code block of
the source file, in source order, with its complete code embedded** — a reader with only
this file must be able to understand and modify the module without opening anything else,
so project-wide conventions are deliberately re-explained here (hyper-redundancy is
intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here;
grep it in either direction. Each block section covers, in this fixed order:
**Identification**, **Code**, **What it does**, **Dependencies**, **Used by**,
**Repeated context**.

---

## Overview

**Identification** — file-level block: the imports. Marker `// md:Overview`.

**Code** — complete and verbatim:

```ts
{{the file's full import block, copied exactly, marker comment included}}
```

**What it does** — {{one paragraph: what this module is responsible for, the key type(s)
it defines, and where it sits in the system — e.g. "the only module that calls `fetch`",
or "intentionally DOM-free so it is unit-testable under the `node` Vitest environment".
Then the module's load-bearing mechanism at narrative level: the wire shape, the
reconnection state machine, the render contract — whatever a reader must hold in their
head before the block sections below make sense. Long algorithms get their own
`## {{Mechanism}}` section instead; keep this to what orients, not what exhausts.}}

**Dependencies** — {{one bullet per import above (HARD RULE 8): what it provides here and
what the module relies on.}}

**Used by** — {{the files/modules that import this one, with the symbols they use}}.

**Repeated context** — {{project-wide conventions this module relies on, restated even
if documented elsewhere: the snake_case wire naming inherited from the daemon's serde
representation, the token-only styling rule, the uncommented-code rule… "none" is a
valid answer.}}

---

<!--
  BLOCK SECTION SKELETON — repeat per block, in source order.
  Top-level blocks use `##`; members of a container use `###` under the container's `##`.
  Separate sections with `---`.
-->

## {{Block name — type / fn / class / interface / module, as in the source}}

**Identification** — {{what it is (exported interface / module-level function / ambient
module declaration / unit test / …) and its full signature}}; marker
`// md:{{marker path}}`.

**Code** — complete and verbatim:

```ts
{{THE ENTIRE BLOCK, character-for-character from the source: marker comment, decorators,
full body. See HARD RULES 1–3 — no elision of any kind.}}
```

**What it does** — {{the contract: inputs, outputs, error cases, side effects, edge cases
deliberately handled, invariants maintained. What would break if this were wrong.}}

**Dependencies** — {{one bullet per dependency (HARD RULE 8):
`- \`symbol\` — {what it is used for here}; expects: {the behaviour/contract this block
relies on, including silent-failure risks}`. Name the specific functions used, not just
the module. `—` for pure delegation.}}

**Used by** — {{who calls this and for what — name the call sites, including tests}}.

**Repeated context** — {{project-wide conventions relevant to THIS block, restated.
"none" is valid.}}

---

<!--
  OPTIONAL — include only when the module has a load-bearing algorithm, protocol, or
  data layout that needs more narrative than the Overview holds. Name it after the
  mechanism, not "Design notes". Fold invariants and rejected alternatives here.
-->

## {{Module-specific mechanism — optional}}

{{The algorithm/layout/state machine, its invariants, and the alternatives rejected
and why.}}

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally. Download or generate the graph for this exact
commit before refreshing EXTRACTED relationships; local Graphify is never required to use
this companion.

<!-- Data source: CI artifact or local graphify-out/graph.json from this exact commit.
     EXTRACTED = mechanically from the graph; INFERRED = authored judgement. Never
     present inference as fact. -->
**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `{{Symbol}}` — {{defined here / relationship held by the graph}} (EXTRACTED|INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `{{path}}` — {{ONE-LINE summary}} (EXTRACTED|INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `{{path}}` — {{ONE-LINE summary}} (EXTRACTED|INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- {{invariant}}

<!-- OPTIONAL: include only for a real cross-repository surface. The identifier, not the
     repository-specific explanation, is emitted to the manifest and context pack. Use the
     same identifier in the companion on the other side, and list it in
     docs/cross-repo-contracts.txt in BOTH repositories — the manifest check fails on any
     identifier declared here but unpinned there, or pinned there and declared nowhere. -->
**Cross-repo contracts**

- `{{stable-contract-id}}` — {{what this file owns or consumes on this side}}

---

## Coverage checklist

<!-- MANDATORY, machine-checked. One row per block in the source, in source order — never
     group blocks into a single row. `scripts/check-docs.sh` counts these rows against
     the `// md:` markers in the source and fails on any mismatch. Every row corresponds
     to exactly one marker in the source and exactly one section above. -->

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | {{block}} | `// md:{{marker path}}` |
