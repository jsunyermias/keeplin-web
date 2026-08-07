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
- `src/App.tsx` — the composition root and the only owner of state. Every fetch, every piece
  of state and the choice of which mode is showing live here; every component below is
  controlled. It still carries the vertical slice that proves configuration → REST → change
  feed → styled render, with `AbortController` cleanup and refetch-on-change semantics.
- `src/components/AppShell.tsx` — the chrome both modes share: a top bar whose primary
  element is search, the mode switch, the connection badge, the persistent navigation drawer,
  an optional secondary drawer and a content slot. It holds no state and performs no data
  access.
- `src/components/NoteCard.tsx` — one note as a card: optional title, optional body, and a
  metadata footer carrying the date and the starred flag.
- `src/components/NoteGrid.tsx` — the masonry and the pinned/unpinned split. The masonry is
  CSS `columns`, which tiles variable-height cards without JavaScript and decouples visual
  order from DOM order; the trade is recorded in the companion rather than left to be found.
- `src/components/Composer.tsx` — the capture affordance, collapsed until used. It never
  calls the daemon: it reports a draft upward and the caller decides.
- The Keep *structure* without the Material *surface*. Kept: the masonry, the expanding
  composer, the pinned split, search-first, the drawer. Rejected: elevation, tonal fills,
  ripple, the sans body face, 8px radii. A card is separated from the page by a border,
  never by a shadow.
- **Panes mode**, the second view mode [ADR 0003](docs/adr/0003-dual-mode-shell-and-pane-layout.md)
  decides, on the same base as grid mode.
  - `src/layout/layout.ts` — the view mode, the pane arrangement, and its persistence. Pure and
    DOM-free: the whole module is unit-tested under the `node` environment.
  - `src/components/NoteTree.tsx` — the secondary drawer's notebook and note tree. A note whose
    notebook is not in the shelf lands in a "Sin cuaderno" group rather than vanishing.
  - `src/components/PaneBoard.tsx` — the content region: one to three horizontal panes and the
    controls that add and remove them.
  - `src/components/NotePane.tsx` — one pane, holding one note or nothing.
- The arrangement — mode, pane count and the note in each pane — persists in `localStorage`
  under one versioned key, `keeplin.layout.v1`. **It is read as untrusted input:** an unknown
  mode, a pane count outside 1–3 or a malformed payload resets to the default; a pane naming a
  note that no longer resolves renders empty rather than failing.
- Panes are **read-only**, and each pane says so. ADR 0003 decides the layout, not how a note
  is edited: the change feed refetches on every frame, so an in-flight edit can be overwritten,
  and the daemon models `vv` and `last_writer` because concurrent writes are expected. Debounce,
  conflict handling and unsaved-state semantics are a decision, not a `<textarea>`.

- **Search asks the daemon.** `src/search/search.ts` plus a debounced, abortable effect in
  `src/App.tsx` call `GET /search`, which is backed by an FTS5 index over title, body, tags
  and notebook name. A match outside the loaded page is now reachable — previously it was
  invisible.
- **And, more to the point, the application says what it is not showing.** A truncated listing,
  a result count, a hit limit and a degraded fallback each get their own line; silence is
  reserved for the one state where the screen provably holds everything. Calling the endpoint
  was the easy half of this change.
- If the daemon has no search index it answers `503`, which is a healthy state rather than a
  fault — `search::start` returns `Option` and the daemon keeps serving. The frontend degrades
  to filtering the notes already loaded **and says so in a warning-coloured line**, because an
  empty grid otherwise reads as "that note does not exist" when it exists in the daemon. Every
  other failure still surfaces as an error: the status decides, never the message text.
- `matchesQuery` moved from `src/App.tsx` to `src/search/search.ts`. It was exported "so it
  could be tested" and could not be — `App.tsx` reads `window.location.origin` at module scope,
  so importing it needs a DOM. In a module that reads no globals it is covered.

**Frontend tests**

- `src/api/http.test.ts` — 6 cases over URL assembly, credential encoding and error
  extraction.
- `src/components/NoteCard.test.ts` — 3 cases over `formatUpdated`: the raw-string fallback
  for an unparseable timestamp, the invariant that `Invalid Date` never reaches a card, and
  the happy path. No locale-dependent string is asserted literally.
- `src/components/NoteGrid.test.ts` — 3 cases over `partitionByPin`: within-group order from
  an interleaved input, conservation of every note across the two groups, and the empty page.
- `src/components/NoteTree.test.ts` — 3 cases over `groupByNotebook`: notebook and note order
  from a fixture where the two orders disagree, an empty notebook surviving, and the
  conservation invariant that a note whose notebook is absent is never lost.
- `src/layout/layout.test.ts` — 12 cases over the whole layout module. Every case ADR 0003's
  verification plan names exists here by name: an unknown mode, a pane count of 0 and of 4, a
  malformed payload, an absent key, and a pane naming a note that no longer exists. It also
  pins `STORAGE_KEY`'s literal value, so a rename — which is a data loss for every existing
  user — cannot pass silently.
- `src/search/search.test.ts` — 9 cases over the search rules. The user-facing sentences are
  asserted **verbatim**, because they are the feature: the fallback warning is pinned as
  unconditional over every count and both truncation values, and the 503 boundary is pinned in
  both directions and on the status rather than on the message text. One case asserts a
  *limitation* — that the in-memory fallback does not fold accents, so `cafe` does not match
  `café` — so closing that gap has to be deliberate.
- All 36 assert pure functions only. There is no DOM environment in this repository, so no
  component is rendered in a test and none of these files claims otherwise; the rendering is
  checked by looking at it. Adding `jsdom` or `happy-dom` and a component-testing library is
  a tooling decision left to the maintainer.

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

**Review-loop evaluator — the library only, nothing that runs it**

- `.github/scripts/check-review-loop.js`, `check-review-loop.test.js` (139 tests) and
  `check-review-loop-recovery.js` — copied byte-for-byte from `jsunyermias/keeplin` at commit
  `be18dd4`, so any future divergence stays measurable with `diff`. The three files are in
  `.prettierignore` for that reason.
- `.github/scripts/README.md` — the same document, adapted: every reference to keeplin's
  `check-review-governance.js` is removed because this repository has no such script, and the
  porting note, the inertness warning and the `REQUIRED_JOBS` coupling are added.
- `.github/scripts/package.json` declaring `"type": "commonjs"`, so the copied files run
  unmodified even though the repository root is an ES module.
- `.github/scripts/ported-from-keeplin.sha256` and `scripts/check-ported-files.py` — the
  byte-identity of those copies as a check rather than a claim. The checker is offline, so it
  proves only that the copies match the manifest; what makes a wrongly-born copy detectable is
  that the manifest was generated from `keeplin`'s own blobs by a step anyone can reproduce with
  `git show be18dd4:<path> | sha256sum`.
- `scripts/check-required-jobs.py` — asserts that the evaluator's `REQUIRED_JOBS` names jobs
  `ci.yml` defines, a coupling that previously existed only as prose in three companions.
- `scripts/check-docs.sh` gains check 12 (ported-file hashes), check 13 (the job coupling) and
  check 14 (cited test identifiers resolve); check 11 now also requires each enrolled surface to
  still *explain* the anchor, not merely carry it.
- `scripts/tests/test_check_docs_inventory.py` — the round-3 fix named the delegated checks one
  by one so "the next addition has to touch a list rather than a number". Check 14 was that
  addition and ADR 0002's enumeration went stale anyway, so the trap is now mechanical: every
  prose enumeration of `check-docs.sh`'s checks is compared against the script.
- `scripts/check-doc-identifiers.py` — the answer to a pattern four review rounds kept finding:
  prose naming a mechanism that had been renamed or never existed. It resolves every `test_*`
  identifier cited in `.md`, `.yml` and `.txt` surfaces against the tests that exist, and found a
  fifth instance on its first run that no review round had reported. It proves the name resolves
  and explicitly claims nothing about what the cited test asserts.
- `.github/workflows/ci.yml` gains `checks: read`, a permission canary asserting that a
  pull-request token gets **403** *for the right reason* when it tries to rewrite its own check
  run, and the evaluator's test suite as its last step.
- **15 of the evaluator's 139 tests do not run here**, listed by exact name in
  `.github/scripts/tests-requiring-the-evaluator-workflow.txt`. They assert properties of the
  absent evaluator workflow, so their subject does not exist; the properties they pin stay
  unverified in this repository until stage 3. Two guards, in different places: a tooling test
  requires each listed name to equal exactly one name `node --test` actually produced (identity),
  and CI requires total-minus-run to equal the list length (cardinality).
- `.github/scripts/README.md` becomes the third bounded-history enrolled surface, alongside
  `AGENTS.md` and `docs/review-stalls.md`.

### Notes

- ADR 0001 is **accepted**. The companion contract, its TypeScript grammar port and the
  divergences from `keeplin`'s v2.5.0 template are settled: amend them by writing a
  superseding ADR, not by editing 0001 to match later code.
- ADR 0002 is **accepted**, in the same pull request that introduces it. Adopting keeplin's
  convergence rule by reference, and the three-stage staging, are both settled. Acceptance
  does **not** authorize stage 3: the evaluator stays unarmed until the genesis blocker has
  an answer.
- ADR 0003 is **accepted**, in the same pull request that introduces it, as 0002 was.
  Settled: one shell owning the top bar and primary drawer, a mode owning only its content
  region and whether a secondary drawer exists, panes holding one note each and arranged
  horizontally with a hard bound of three, the arrangement in `localStorage` under one
  versioned key and validated on read, and the secondary drawer holding the notebook and
  note tree. All of it is now implemented, in the pull request after the accepting one. What
  it does **not** decide is how a note is edited: the panes are read-only, and an editor is a
  separate decision.
- **The daemon must be same-origin.** `keeplin-daemon` sends no CORS headers, so a browser
  on another origin has every request to it blocked. Development goes through the Vite
  proxy; production requires the built assets and the daemon behind one origin. Verified in
  a real browser during bootstrap: the vertical slice fetches and renders notes through the
  proxy with the change-feed socket open.
- The change feed is lossy by design. Frames are invalidation signals, never deltas.
- HTTP Basic credentials cannot be attached to a browser WebSocket handshake; see
  `SECURITY.md`.
- No automated dependency audit runs in CI yet.
- **Nothing computes convergence here, and `.github/workflows/review-loop-evaluator.yml` is
  deliberately absent.** A workflow file on the default branch is executable by definition and
  cannot be shipped switched off: with no `CI_WORKFLOW_ID` variable it would fail on every CI
  completion — a permanent alarm, not an unarmed gate. The library and its test suite are here,
  and 124 of the 139 tests run in this CI; the thing that would run *the library* is not. **ADR 0002 says not to add it yet**: `keeplin`'s own
  register shows an exitless `GENESIS` stall, and this repository's empty journal would
  reproduce it.
- The graph check is optional locally and enforced in CI: without `GRAPHIFY_REQUIRED=1` it
  skips when Graphify is absent, so no contributor is required to install it.

### Not yet present

Routing, a note editor, ESLint, a DOM test environment and the component tests it would
allow, a data-fetching/caching layer, endpoints beyond notes and notebooks, and a production
reverse-proxy recipe. Each is a decision rather than a default, and several need an ADR
first. Client-side persistence is no longer on this list: the pane arrangement uses
`localStorage`, which ADR 0003 decides.

Three behaviours are present but placeholders, and are named here rather than left to be
discovered: four of the five drawer entries render and highlight without filtering anything;
the note tree re-expands every group on reload, because its collapse state is not persisted;
and a note can only be created from grid mode, because the composer lives there.

There is still **no pagination** — the listing is one page of 50 and there is no "load more".
What changed is that the application no longer presents that page as the whole corpus: when a
second page exists it says so, and points at the search box.
