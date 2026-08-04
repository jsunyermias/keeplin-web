# Contributing

Read [`AGENTS.md`](AGENTS.md) first. It is the canonical contract for humans and automated
agents alike; this file covers only the mechanics of getting a change merged.

## Setup

```bash
npm ci
```

Node 22+ and Python 3.11+ are required. The documentation tooling uses only the Python
standard library — there is nothing to install for it.

## Flow

1. **Start from an issue** with observable acceptance criteria.
2. **Branch.** Never work directly on `main`; it is protected.
3. **Open a draft PR early** and keep its scope limited to the issue.
4. **Run the checks** and record the results honestly in the PR table.
5. **Get an independent review** — a human, or a model family other than the implementer's.
6. **Resolve every conversation**, get green required checks on the exact head commit, then
   mark the PR ready. The maintainer merges.

## Checks

```bash
npm run typecheck
npm test
npm run build
npm run format:check
npm run check:docs
npm run check:tooling
```

The knowledge-graph check needs Graphify, which is optional locally:

```bash
pip install graphifyy==0.9.25
GRAPHIFY_REQUIRED=1 ./scripts/check-graph.sh
```

Without it the script skips rather than failing, so you only need it when changing
`.graphifyignore` or the graph check itself. CI always enforces it.

A check that did not run is not a check that passed. Record it as `not run — reason` rather
than leaving the row blank.

## The documentation contract

This is the part most likely to surprise a first-time contributor.

Every `.ts` and `.tsx` file has a companion `.md` at the same path **plus** `.md`
(`src/api/http.ts` → `src/api/http.ts.md`). The companion embeds each block's code verbatim
and explains it. The source carries **no comments** other than `// md:` block markers — no
JSDoc, no JSX `{/* */}`, no `// @ts-expect-error`, no `// eslint-disable`. All explanation
lives in the companion.

`npm run check:docs` enforces this mechanically and fails CI on any drift.

### Workflow after editing a source file

```bash
./scripts/sync-companion-code          # repair fence bodies from the source
```

Then **re-read the companion prose.** The tool synchronizes code, never explanations. A
synchronized fence sitting above stale prose passes CI and misleads the next reader, which
is the failure mode this repository is most exposed to.

### Adding a new source file

1. Write the source with a `// md:` marker on every block.
2. Copy `docs/templates/source-module.md` to `<source>.md` and fill in the prose, leaving
   each fence containing only its marker line.
3. Run `./scripts/sync-companion-code` — it fills the fences verbatim.
4. Run `./scripts/context-pack manifest` to regenerate `docs/context-manifest.json`.
5. Run `npm run check:docs`.

### Common failures

| Message | Cause |
|---|---|
| `MISSING companion doc` | no `<source>.md`, or the suffix was replaced instead of appended |
| `STALE/TRUNCATED fence` | source changed; run `./scripts/sync-companion-code` |
| `UNCOVERED code before first marker` | an import or statement precedes the first `// md:` |
| `UNCOVERED code between container …` | a class field or similar has no marker of its own |
| `cannot find the end of block` | usually a missing semicolon after `const f = () => {};` |
| `CHECKLIST row count != marker count` | the Coverage checklist needs one row per marker |
| `COMMENT lines that are not '// md:'` | RULE 9 — move the explanation into the companion |
| `STALE generated context manifest` | run `./scripts/context-pack manifest` |

Configuration files (`package.json`, `tsconfig.json`, `index.html`) have companions by
**convention** — nothing verifies them. Do not paste their content into the companion: an
unverified copy drifts and then misleads. Document decisions and cross-file couplings
instead, per `docs/templates/config-file.md`.

## When you need an ADR

Before implementation, for: security or privacy; client-side persistence; the cross-repo
type mirror; the documentation contract; routing, rendering or data-fetching architecture;
a new runtime dependency; or removing an existing protection. See
[`docs/adr/README.md`](docs/adr/README.md).

`proposed` does not authorize implementation. Only the maintainer accepts an ADR.

## Changing a shared wire type

`src/api/types.ts` mirrors `keeplin-core`. Nothing mechanical connects the two sides, so:

- Never change a shape here to "fix" a mismatch — fix the mismatch at its source, in
  `jsunyermias/keeplin`, and mirror it here in the same logical change.
- Keep field names `snake_case`.
- A serialized `Option<T>` is `T | null`; a `skip_serializing_if` field is `?: T`. These are
  not interchangeable.
- A **new** cross-repo identifier requires a coordinated pull request in
  `jsunyermias/keeplin` pinning it in that repository's
  `docs/cross-repo-contracts.txt` too.

## Style

Prettier decides formatting; `npm run format` applies it. Note that `.prettierignore`
excludes `*.md`, because reformatting a companion would rewrite the fences the fidelity
check keeps byte-identical to the source.

Beyond formatting, the conventions that are not obvious:

- Plain module-level functions over classes. Classes with many members must be documented
  member-by-member under RULE 6; flat functions are independent leaf blocks and tree-shake.
- Every API function takes `DaemonConfig` first and an optional `AbortSignal` last.
- Every value in a stylesheet resolves through a `--kp-*` token. No literal colours, no
  inline styles.
- Test names are `snake_case` sentences stating the rule being asserted, matching the
  convention in the Rust repositories.

## Review independence

The implementer is not the only reviewer. An agent cannot waive this requirement; only the
maintainer can, explicitly and for one named pull request, and a waived change merges as
**review debt** recorded in [`docs/review-debt.md`](docs/review-debt.md) — merged, but not
done, until an independent reviewer has actually examined it.
