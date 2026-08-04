# Changelog

All notable changes to `keeplin-web` are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); the project is pre-release and
has no published version yet.

## [Unreleased]

### Added

**Project structure and build pipeline**

- React 19 + TypeScript + Vite 7 application scaffold, with Vitest for tests and Prettier
  for formatting.
- `tsconfig.json` with `strict` plus `noUncheckedIndexedAccess`,
  `exactOptionalPropertyTypes`, `noImplicitOverride`, `noFallthroughCasesInSwitch`,
  `noUnusedLocals`, `noUnusedParameters`, `verbatimModuleSyntax` and `erasableSyntaxOnly`.
- npm scripts as the project's command surface: `dev`, `build`, `preview`, `typecheck`,
  `test`, `format`, `check:docs`, `check:tooling`.
- A development proxy in `vite.config.ts` forwarding the daemon's route prefixes (and the
  `/ws` upgrade) to `KEEPLIN_DAEMON_URL`, so the browser only ever talks to one origin.

**API layer for `keeplin-daemon`**

- `src/api/types.ts` — hand-written mirror of `keeplin-core`'s serialized shapes: `Note`,
  `Notebook`, `Tag`, `Resource`, `Bookmark`, `NoteLink`, the internally-tagged `Change`
  union and the `StreamFrame` union with its `isResyncHint` guard.
- `src/api/config.ts` — endpoint and credential resolution from `VITE_`-prefixed variables,
  defaulting to the origin that served the page; the only module that reads
  `import.meta.env`.
- `src/api/http.ts` — the single `fetch` boundary: URL assembly with percent-encoded
  queries, UTF-8-safe HTTP Basic encoding, and `DaemonError` for every non-2xx.
- `src/api/notes.ts` — list, get, create, update, delete, starred, search, tags, star, pin.
- `src/api/notebooks.ts` — list, get, create, update, delete, notes-in-notebook.
- `src/api/events.ts` — the `/ws` change feed with capped exponential backoff (1s → 30s)
  and a disposal latch that survives React Strict Mode's double-invocation.

**UI**

- `src/styles/tokens.css` — every colour, space, radius and type step as a `--kp-*` custom
  property, with a `prefers-color-scheme` dark palette.
- `src/styles/global.css` — element resets, `color-scheme`, focus-visible rings and a
  `prefers-reduced-motion` block.
- `src/App.tsx` — one vertical slice proving configuration → REST → change feed → styled
  render, with `AbortController` cleanup and refetch-on-change semantics.

**Documentation contract**

- `docs/templates/source-module.md` (v1.0.0) — the nine HARD RULES adapted to TypeScript,
  with an exhaustive list of divergences from `keeplin`'s v2.5.0.
- `scripts/companion_tool.py` — TypeScript-grammar port of the verifier, synchronizer and
  context-pack builder; standard library only.
- `scripts/check-docs.sh`, `scripts/sync-companion-code`, `scripts/context-pack` — the
  command surface for the contract.
- `scripts/tests/test_companion_tool.py` — 25 unit tests over the tooling.
- A companion `.md` for all 14 supported sources, plus convention companions for
  `package.json`, `tsconfig.json`, `index.html` and `scripts/companion_tool.py`.

**Governance**

- `AGENTS.md` (canonical contract), `CLAUDE.md`, `CONTRIBUTING.md`, `README.md`,
  `ARCHITECTURE.md`, `SECURITY.md`, AGPL-3.0-or-later `LICENSE`.
- `docs/adr/` with the lifecycle, registry, template and
  [ADR 0001 — Companion contract for TypeScript sources](docs/adr/0001-companion-contract-for-typescript.md),
  accepted by the maintainer.
- `docs/cross-repo-contracts.txt` pinning `sync-change-envelope`.
- `docs/review-debt.md`, `.github/` templates and the CI workflow.

**Knowledge graph**

- `scripts/check-graph.sh` builds the Graphify graph, validates that the corpus matches
  `.graphifyignore`, that cross-file relationships survive and that the top hubs are real
  TypeScript entities, then rebuilds and fails if the same tree yields different structure.
- A `Knowledge graph up to date` CI job publishes `graphify-out/` as the
  `knowledge-graph-<commit SHA>` artifact, with `graphifyy` pinned to 0.9.25.
- `.claude/settings.example.json` with the optional, self-disabling Graphify hooks.

**Review loop**

- Adopted `jsunyermias/keeplin`'s mechanical convergence rule by reference —
  [ADR 0002](docs/adr/0002-adopt-the-keeplin-review-loop.md) links keeplin ADRs 0004–0014 as
  canonical rather than duplicating them.
- `AGENTS.md` now defines convergence as a computed condition: required checks green and no
  reified finding open. A finding blocks only when it names something that fails mechanically;
  everything else is advisory and recorded.
- `.github/pull_request_template.md` carries a review ledger and a round log.
- `docs/review-stalls.md` records a loop that stopped making progress, the way
  `docs/review-debt.md` records deferred review.
- `scripts/check-bounded-history.py` requires the exact bounded-history anchor in every
  enrolled surface, with mutation tests in `scripts/tests/test_bounded_history.py`.
- `scripts/check-docs.sh` gains check 10 (review-ledger row states) and check 11 (the anchor).

### Notes

- ADR 0001 is **accepted**. The companion contract, its TypeScript grammar port and the
  divergences from `keeplin`'s v2.5.0 template are settled: amend them by writing a
  superseding ADR, not by editing 0001 to match later code.
- **The daemon must be same-origin.** `keeplin-daemon` sends no CORS headers, so a browser
  on another origin has every request to it blocked. Development goes through the Vite
  proxy; production requires the built assets and the daemon behind one origin. Verified in
  a real browser during bootstrap: the vertical slice fetches and renders notes through the
  proxy with the change-feed socket open.
- The change feed is lossy by design. Frames are invalidation signals, never deltas.
- HTTP Basic credentials cannot be attached to a browser WebSocket handshake; see
  `SECURITY.md`.
- No automated dependency audit runs in CI yet.
- **Convergence is adopted as policy but not yet enforced here.** `keeplin` runs a
  default-branch evaluator; this repository does not have it yet. ADR 0002 records why it is
  staged: `keeplin`'s own register currently shows an exitless `GENESIS` stall, and a
  repository starting from an empty journal would reproduce it.
- The graph check is optional locally and enforced in CI: without `GRAPHIFY_REQUIRED=1` it
  skips when Graphify is absent, so no contributor is required to install it.

### Not yet present

Routing, any component beyond `App`, a note editor, ESLint, component tests, a
data-fetching/caching layer, endpoints beyond notes and notebooks, a production
reverse-proxy recipe, and any client-side persistence. Each is a decision rather than a
default, and several need an ADR first.
