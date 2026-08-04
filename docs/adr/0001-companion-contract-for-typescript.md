# 0001 — Companion contract for TypeScript sources

- Status: accepted
- Date: 2026-08-04
- Decision owners: repository maintainer
- Scope: keeplin-web
- Issue: repository bootstrap — "estructura de directorios y archivos para el frontend web"
- Acceptance PR: [keeplin-web#2](https://github.com/jsunyermias/keeplin-web/pull/2) (accepted); introduced by [keeplin-web#1](https://github.com/jsunyermias/keeplin-web/pull/1)
- Supersedes: none
- Superseded by: none

## Context and problem

`jsunyermias/keeplin` enforces a documentation contract that is unusually strict and
entirely mechanical. Every `.rs` file has a companion `.md` at the same path with the
suffix replaced; every code block carries a `// md:` marker; every leaf block's code is
embedded **verbatim** in the companion; `scripts/check-docs.sh` and
`scripts/companion_tool.py` verify all of it byte for byte and fail CI on any drift. The
stated goal is that a small model given only a companion can safely rewrite the paired
source without opening it.

The maintainer has asked for that same contract — "gobernanza completa" — in
`jsunyermias/keeplin-web`. The contract cannot simply be copied: its enforcement is
Rust-specific. `companion_tool.py` masks Rust string, char and raw-string literals; it
classifies items by Rust keywords (`fn`, `struct`, `impl`, `mod`); it treats `impl`/`mod`/
`trait` as the only containers; and it permits `#![...]` crate attributes as the sole
file-level scaffolding. None of that applies to TypeScript, and TypeScript has constructs
Rust does not: template literals with embedded expressions, regular-expression literals,
JSX, `.d.ts` ambient declarations, and two suffixes (`.ts`, `.tsx`) that may share a
basename in one directory.

Without a decision, the contract in this repository would be either aspirational (prose
rules with no enforcement, which the Rust repository's own template history shows decays)
or silently divergent (an ad-hoc grammar nobody wrote down).

## Forces and requirements

- **Equivalence of guarantee.** A reader who knows the Rust contract must be able to trust
  the TypeScript one without relearning it. The nine HARD RULES and their numbering must
  survive.
- **Mechanical enforcement, no exceptions.** A rule CI does not check is a rule that
  will drift. Structural checks and byte-exact fence fidelity are both required.
- **Deterministic, dependency-free tooling.** The Rust repository's checker uses only the
  Python standard library, so CI needs no virtualenv and no lockfile for the docs check.
  That property must be preserved.
- **No collision may be possible.** `Foo.ts` and `Foo.tsx` are legal in one directory.
- **Repair, not rewrite.** Synchronization must update fence bodies and never touch
  authored prose, or contributors will avoid running it.
- **The divergences must be enumerable.** A reader must be able to find the complete list
  of differences from the Rust template in one place.

## Threat model

Not a security decision in the usual sense; no assets, adversaries or trust boundaries are
introduced. There is one integrity concern worth naming: the companions are the primary
input an automated agent is given in place of source. A contract that permits a companion
to drift from its source is a contract that lets an agent act on a false description of the
code. Byte-exact fence verification is what closes that gap, and it is the reason fidelity
is mechanical rather than reviewed by eye.

## Options considered

**A. Prose-only contract.** Copy the template's rules, enforce nothing. Cheap now; the
first drifted fence is undetectable and every later one compounds. Rejected: it does not
deliver what was asked for, and an unverified companion is worse than none because it is
trusted.

**B. Reuse the Rust tool unchanged, treating `.ts` as Rust.** Braces balance similarly, so
this half-works — until a template literal, a regex literal or a JSX expression container
appears. Failures would be silent mis-extractions, not errors. Rejected.

**C. Port the tool with a TypeScript grammar.** Keep the architecture, the CLI, the
manifest and the pack machinery; replace the masking, item-classification, container and
scaffolding rules with TypeScript equivalents. Costs a real port (~900 lines) and a test
suite. Chosen.

**D. Generate companions from the TypeScript compiler API.** Most precise, and it would
make container/leaf classification exact. Rejected for now: it introduces a Node
dependency into the docs check, breaking the "standard library only, no install" property,
and it makes the check unavailable to a contributor without `node_modules` installed. Worth
revisiting if the heuristics below prove insufficient in practice — that is the evidence
that would change this assessment.

## Decision and justification

Adopt option C. `docs/templates/source-module.md` (v1.0.0) is this repository's contract,
carrying the same nine HARD RULES with the same numbering as `keeplin`'s v2.5.0, and
`scripts/companion_tool.py` enforces it.

The following divergences are exhaustive, and the template lists them in the same order
under "TYPESCRIPT DIVERGENCES":

1. **Companion path appends rather than replaces.** `http.ts` → `http.ts.md`,
   `App.tsx` → `App.tsx.md`. The Rust rule (`rest.rs` → `rest.md`) cannot be used, because
   `Foo.ts` and `Foo.tsx` would both map to `Foo.md` and one would silently overwrite the
   other's verification. Appending also makes the rule uniform with the shell scripts,
   which already append in `keeplin`.
2. **Fence language is `ts` or `tsx`,** selected by the source suffix and part of the
   mechanical check.
3. **Containers are `class`, `interface`, `namespace`, `module` and `describe(...)`,**
   replacing `impl`/`mod`/`trait`. A `type`, `enum`, `function` or `const` is always a leaf
   and the tool rejects an attempt to nest markers under one, by name.
4. **Block termination is kind-dependent.** `import`, `export`, `const`, `let`, `var` and
   `type` end at their top-level `;`; everything else ends at the brace closing it.
5. **No file-level scaffolding.** Only a BOM and blank lines may precede the first marker;
   there is no TypeScript analogue of `#![...]`.
6. **`.css`, `.json`, `.html` and `.py` carry no mechanical contract** and are documented
   by convention through `docs/templates/config-file.md`.

Three consequential sub-decisions follow from RULE 9 (the source carries no comment but a
`// md:` marker) and are stated here because each removes an idiom a TypeScript developer
would otherwise reach for:

- **Prettier runs with `semi: true`, and that is load-bearing rather than stylistic.** An
  omitted semicolon after `const f = () => {};` leaves the block unterminatable under
  rule 4; the tool reports it rather than mis-extracting, but the code cannot be
  documented until the semicolon is added.
- **`/// <reference types="vite/client" />` is unavailable,** because a triple-slash
  directive is a comment. `src/env.d.ts` writes out the three declarations the repository
  actually needs instead, and `tsconfig.json` sets `"types": []` so the ambient surface is
  exactly what is documented.
- **Pragmas (`// @ts-expect-error`, `// eslint-disable-*`) are banned.** Needing one is
  treated as a signal to fix the types. Legitimising a class of pragma requires amending
  the template and `check-docs.sh` in the same change.

Invariants this decision establishes:

- Every `.ts` and `.tsx` file in the repository has a companion at `<path>.md`.
- Every leaf block's fence is byte-identical to its source after LF normalization only.
- A container owns no fence, and no unmarked code may sit in its preamble.
- The docs check depends only on `bash`, a POSIX toolchain and the Python standard library.
- The contract is enforced repo-wide by one command, `./scripts/check-docs.sh`.

## Consequences and risks

**Positive.** The contract is real rather than aspirational: a drifted fence fails CI in
the same commit that caused it. The tooling is portable and installs nothing. A reviewer or
an agent can be handed a bounded, provenance-labelled context pack instead of a repository.

**Negative, and worth stating plainly.** The cost per source file is high — every block is
documented and its code duplicated into the companion, so a small module produces a large
`.md`. That cost is the point of the contract, but it is a real tax on velocity and it is
the most likely reason a future maintainer would want to revisit this ADR.

**Residual risks.**

- *Heuristic extraction.* Item classification and container detection are regex-driven, not
  a parser. Decorated class members, overload sets and unusual formatting are the likely
  failure surface. The failure mode is designed to be loud — `cannot find the end of block`
  or `UNCOVERED` — rather than a silent mis-extraction, but "loud" is not "impossible to
  get wrong".
- *Regex-literal detection.* Distinguishing `/` as division from `/` opening a regex is
  undecidable without a full parser. The tool uses the standard preceding-token heuristic
  (punctuator or a keyword such as `return`), which covers ordinary code and is unit-tested
  in both directions.
- *Wildcard CSS Module typing.* `declare module "*.module.css"` cannot check class names
  per file, so `styles.typo` is `undefined` at runtime rather than a compile error. Named
  as a known gap in `src/env.d.ts.md`.
- *No component tests yet.* Vitest runs under the `node` environment; adding a component
  test requires `jsdom` and a testing library, which is a separate decision.

**Observability.** `./scripts/check-docs.sh` is the single signal. `npm run check:tooling`
covers the tool itself, so a defect in the checker fails independently of the contract it
checks.

## Compatibility, migration, and rollback

No wire or format compatibility impact: this decision governs documentation tooling only
and changes nothing an external system observes.

Migration is not applicable — the repository is new and every source file is written under
this contract from its first commit.

Rollback is cheap and total: delete `scripts/`, drop the `check:docs` and `check:tooling`
scripts from `package.json`, and remove the CI step. No source file changes, because the
`// md:` markers are ordinary comments that no build step depends on. This is the main
reason the decision is safe to make early rather than deferring it.

## Verification plan

- `npm run check:tooling` — 25 unit tests over `scripts/tests/test_companion_tool.py`
  covering source-kind detection, companion-path derivation, masking of strings, template
  literals and regex literals (including the division-versus-regex distinction in both
  directions), block termination for brace- and semicolon-terminated kinds,
  container/leaf classification, rejection of code before the first marker, rejection of
  duplicate markers, rejection of unmarked container preambles, and the six verifier
  verdicts (faithful, truncated, missing, orphan, reordered, container-with-fence).
- `npm run check:docs` — the contract itself, repo-wide: 14 source/companion pairs
  structurally checked and byte-verified, plus the generated manifest and the cross-repo
  registry.
- `npm run typecheck`, `npm test`, `npm run build` — the contract must not have been
  satisfied by degrading the code it documents.
- **Negative check performed during bootstrap:** the tool was run against every real source
  file and its extracted block boundaries were inspected by hand before any companion was
  written, so the heuristics were validated against real input rather than only against
  fixtures.

## Equivalent decision in the other repository

No equivalent decision is required in `jsunyermias/keeplin`. This ADR governs how
`keeplin-web` documents its own TypeScript sources; it establishes no shared surface and
changes nothing in the Rust repositories. The relationship runs the other way: this
contract is deliberately derived from `keeplin/docs/templates/source-module.md` v2.5.0, and
a future amendment to that template's HARD RULES should be mirrored here so the two
contracts stay recognisably the same.

The one genuinely shared surface, `sync-change-envelope`, is pinned in
`docs/cross-repo-contracts.txt` in both repositories and is governed by
`keeplin/docs/adr/0002-shared-domain-model.md`, not by this ADR. Introducing a **new**
shared identifier cannot be done by a `keeplin-web` pull request alone: it requires a
coordinated pull request in `jsunyermias/keeplin` pinning the same identifier, because each
repository builds its manifest alone and the pinned file is the only place the two sides
can be compared.
