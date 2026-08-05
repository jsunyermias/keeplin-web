# Keeplin-web agent guide

This file is the provider-neutral, canonical contract for every human or automated agent
working in `jsunyermias/keeplin-web`. Read it completely before changing code or
documentation. Provider-specific files such as `CLAUDE.md` may add tool setup, but must not
repeat or override this contract.

It is the sibling of `keeplin/AGENTS.md` and follows the same structure deliberately. Where
a rule differs, this file says so and says why.

## What keeplin-web is and where work belongs

Keeplin is a pre-release, self-hostable notes system written in Rust. `keeplin-web` is its
**web frontend for the local daemon**, and nothing else:

- It talks to `keeplin-daemon` over REST and over the daemon's `/ws` change feed.
- It is a **client control surface** for one local, self-hosted daemon.
- It does **not** target `keeplin-srv`, the multi-user Axum/PostgreSQL server. A frontend
  for the server is a separate project with a separate authentication model, a separate
  sharing model, and the collaborative WebSocket protocol this repository does not speak.
- It does **not** implement `keeplin-core::collab::protocol`. The daemon's `/ws` is a
  one-way broadcast of `Change` values; presence and cursors against the local daemon are
  plain REST (`GET /notes/:id/presence`, `PUT /notes/:id/cursor`).

Reaching for a `keeplin-srv` concept here is a scope error, not a missing feature. If a
task appears to need one, stop at the boundary and raise it.

`keeplin-core` is the single source of truth for every shared wire type. This repository
**mirrors** those shapes in `src/api/types.ts`; it never defines them.

## Commands

Run from the repository root.

```bash
npm ci
npm run typecheck
npm test
npm run build
npm run format:check
npm run check:docs
npm run check:tooling
```

CI additionally builds and validates the knowledge graph with a pinned extractor. To
reproduce that locally:

```bash
pip install graphifyy==0.9.25
GRAPHIFY_REQUIRED=1 ./scripts/check-graph.sh
```

Without `GRAPHIFY_REQUIRED` the check skips when Graphify is absent, so a contributor never
has to install it; CI sets the variable and a missing tool is a hard failure there. The
generated `graphify-out/` directory is ignored and must never be staged or committed.

`npm run check:docs` also enforces the review-loop surfaces: check 10 validates ledger row
states and check 11 requires the bounded-history anchor — and prose explaining it — in every
enrolled document, delegated to `scripts/check-bounded-history.py`.

Check 14 requires every `test_*` identifier cited in prose to resolve to a test that exists, and
`scripts/tests/test_check_docs_inventory.py` requires every prose enumeration of these checks —
the companion's table, its spelled-out count, its delegated-check list, the ADR's range — to match
the script. Adding a check means touching those lists; they fail if you don't.

Both exist because five review rounds on PR #6 kept finding documentation naming a mechanism
stronger, older or differently-shaped than the one present. They close the *name* and *count*
halves mechanically. Whether the cited test asserts what the sentence claims is still a reader's
judgement — do not write prose that implies otherwise.

Checks 12 and 13 guard the ported evaluator from outside it: check 12 hashes every verbatim copy
against `keeplin`'s blobs at the commit pinned in `.github/scripts/ported-from-keeplin.sha256`,
and check 13 requires the evaluator's `REQUIRED_JOBS` to name jobs `ci.yml` defines. **Never edit
a file listed in that manifest.** Change it upstream in `jsunyermias/keeplin`, then re-port and
regenerate the manifest from the new commit.

The evaluator has its own test suite, which CI runs as the last step of the `check` job. It is
not an npm script, because the evaluator is CommonJS running on Actions' Node rather than part of
the Vite application. **Running it unfiltered gives 15 failures, not a red flag:** those tests
read the evaluator workflow, which this repository deliberately does not carry. Reproduce what CI
runs — Node 22 or newer, for `--test-skip-pattern`:

```bash
pattern=$(grep -vE '^[[:space:]]*(#|$)' .github/scripts/tests-requiring-the-evaluator-workflow.txt \
  | sed 's/[][\.^$*+?(){}|]/\\&/g' | paste -sd'|' -)
node --test --test-skip-pattern="^(${pattern})\$" .github/scripts/check-review-loop.test.js
```

That is 124 of 139. The other 15 are named, with their reason, in the file the command reads.

`npm run check:docs` is the documentation contract. `npm run check:tooling` runs the Python
unit tests for the tool that enforces it — a defect in the checker must fail independently
of the contract it checks.

Note what does **not** type-check: `npm run dev`, `npm test` and `vite build` all transform
TypeScript with esbuild, which strips types without checking them. `npm run build` chains
`typecheck` first for exactly that reason.

Never report a check as passing unless it ran successfully. Record unavailable checks and
their reason in the pull request.

## Companion .md format

Companion .md format: `docs/templates/source-module.md` (v1.0.0, mechanically verified).
Read it fully before touching any companion .md. Its 9 HARD RULES are contractual and
`scripts/check-docs.sh` enforces them mechanically.

The nine rules, summarized without replacing the template:

1. Every leaf block is embedded complete and verbatim, including its `// md:` marker,
   decorators and full body.
2. Code fences never elide content. Split an oversized source block instead of shortening
   its companion fence.
3. A signature in Identification never substitutes for the complete Code fence.
4. Source block, `// md:` marker, companion section and coverage row have a strict 1:1:1:1
   correspondence.
5. A block implements one function, type, feature or inseparable small statement group and
   follows source order.
6. Containers (`class`, `interface`, `namespace`, `module`, `describe`) document members as
   sub-blocks and do not duplicate their code; only a container's declaration, decorators
   and closing punctuation are scaffolding, so anything else in its preamble — fields
   included — needs its own marker and leaf section. A `type`, `enum`, `function` or
   `const` is always a leaf and can never be a container.
7. Fidelity is mechanical: `scripts/sync-companion-code --check` maps every leaf fence to
   source exactly (LF/CRLF normalization only), rejects unmarked code in a container
   preamble, and runs inside the repository-wide docs check.
8. Dependencies name the exact symbols used and the behavioral contract each use expects.
9. TypeScript source contains no comments except `// md:` markers; explanation belongs in
   the companion. This bans JSDoc, JSX `{/* */}` comments, triple-slash directives and
   pragmas (`// @ts-expect-error`, `// eslint-disable-*`) alike.

**Differences from `keeplin`** (the full list is in the template, under "TYPESCRIPT
DIVERGENCES", and the decision is
[ADR 0001](docs/adr/0001-companion-contract-for-typescript.md)):

- A companion path **appends** `.md` (`http.ts` → `http.ts.md`) rather than replacing the
  suffix, because `Foo.ts` and `Foo.tsx` may coexist in one directory.
- Fences are tagged `ts` or `tsx`, matching the source suffix.
- Nothing may precede a file's first marker but a BOM and blank lines.

Use `scripts/context-pack <source-or-symbol> --list --profile understand|edit|review|cross-repo`
to estimate bounded, reproducible companion inputs. Regenerate the provenance-labelled
index with `./scripts/context-pack manifest` after companion metadata changes.

Configuration files (`package.json`, `tsconfig.json`, `index.html`) carry a companion by
**convention only** — see `docs/templates/config-file.md`. Nothing verifies them, which is
why they document decisions and cross-file couplings rather than duplicating content.

## graphify

CI generates a knowledge graph and publishes it as the `knowledge-graph-<commit SHA>`
artifact. A local `graphify update .` creates the same ignored `graphify-out/` layout for
optional navigation.

Rules:
- For codebase questions, first run `graphify query "<question>"` when a generated or
  downloaded `graphify-out/graph.json` exists. Use `graphify path "<A>" "<B>"` for
  relationships and `graphify explain "<concept>"` for focused concepts.
- If `graphify-out/wiki/index.md` exists, use it for broad navigation instead of raw source
  browsing.
- Read `graphify-out/GRAPH_REPORT.md` only for broad architecture review.
- Never require a local Graphify install or graph to understand the repository: deliver the
  target companion directly when the artifact is unavailable.
- `.graphifyignore` is the corpus contract. It excludes generated/build/vendor trees and
  all Markdown through `*.md`, then explicitly retains only `ARCHITECTURE.md`,
  `SECURITY.md` and `docs/adr/*.md`.
- Companions are graph outputs only in the documentation sense. The direction is
  code → graph → companion, never companion → graph.
- `scripts/check-graph.sh` generates the graph twice, validates the corpus exclusions and
  report quality, and fails when the same tree produces different deterministic structure.
  CI then publishes the ignored output; contributors do not commit it.
- The generated `graphify-out/` directory is ignored and must never be staged or committed.

## Documentation & Knowledge Consistency Policy

Documentation is part of the implementation, not a post-development task. A task is not
complete until the codebase, knowledge graph and documentation consistently describe the
same state of the project.

### Mandatory completion checks

1. Update every companion document corresponding to any modified source file so it
   accurately reflects the current implementation. Run `./scripts/sync-companion-code` to
   repair fence drift, then re-read the prose — the tool fixes code, not explanations.
2. When changes affect architecture or relationships, refresh affected companion Graph
   context. Never commit `graphify-out/`.
3. Regenerate `docs/context-manifest.json` with `./scripts/context-pack manifest`.
4. Update every affected project document (`ARCHITECTURE.md`, `README.md`, `SECURITY.md`,
   `CLAUDE.md`, ADRs, `.env.example`).
5. Verify that code and companions are consistent; documentation matches the
   implementation; internal references remain valid.
6. If any inconsistency is detected, resolve it before completing the task.

### Completion rule

Never consider a task finished while any known discrepancy exists between source code,
companion documentation, Graphify corpus configuration and project documentation. The
repository must always remain in a self-consistent state after every completed task.

## Cross-repo compatibility (keeplin-web ↔ keeplin)

`src/api/types.ts` is a hand-written mirror of `keeplin-core`'s serialized shapes. **Nothing
mechanical connects the two sides**: a field renamed in `keeplin-core` compiles cleanly here
and reads `undefined` at runtime. That asymmetry is the single largest correctness risk in
this repository, and every rule below exists because of it.

- `keeplin-core` **owns** every shared wire type. This repository consumes them and never
  originates a change.
- The mapping rules are fixed and stated in `src/api/types.ts.md`: `Uuid` → `string`,
  `DateTime<Utc>` → `string`, a serialized `Option<T>` → `T | null`, and a field with
  `skip_serializing_if` → `?: T`. The last two are not interchangeable.
- Field names stay `snake_case`, matching `serde`'s default field naming. Never
  camel-case a wire type.
- `docs/cross-repo-contracts.txt` pins every shared identifier and must agree with the file
  of the same name in `jsunyermias/keeplin`. `./scripts/context-pack manifest --check`
  fails on drift in either direction.
- Introducing a **new** shared identifier requires a coordinated pull request in
  `jsunyermias/keeplin` pinning the same identifier there. It cannot be done from this
  repository alone.
- When `keeplin-core` changes a shared surface, mirroring it here is part of that same
  logical change, not follow-up work.

## Frontend invariants

Repository-specific rules, mandatory:

- **One transport boundary.** `src/api/http.ts` is the only module that calls `fetch`;
  `src/api/events.ts` is the only module that constructs a `WebSocket`. A new endpoint goes
  through `request`.
- **Failure is a rejection.** Every non-2xx becomes a thrown `DaemonError`. No function
  returns a result object a caller can forget to check.
- **Change frames are invalidation signals, not deltas.** The daemon's feed is lossy: it
  drops events for a lagging receiver and replays nothing that happened while the socket was
  down. Code that applies frames incrementally will silently diverge.
- **Every request is abortable,** and an abort is never surfaced as an error.
- **Styling resolves through tokens.** Component styles live in a sibling `.module.css` and
  every value resolves through a `--kp-*` custom property from `src/styles/tokens.css`. No
  inline styles, no literal colour values, no utility-class framework.
- **Configuration is build-time and public.** `VITE_`-prefixed variables are inlined into
  the shipped bundle. `src/api/config.ts` is the only module that reads `import.meta.env`.
- **Whole-object writes.** `PUT /notes/:id` and `PUT /notebooks/:id` replace rather than
  patch; `vv` and `last_writer` are echoed back unmodified.

## Workflow and review independence

1. Start from an issue with observable acceptance criteria.
2. Create a dedicated branch; never work directly on `main`.
3. Open a draft PR and keep its scope limited to the issue.
4. Run the applicable checks and record evidence without conflating author claims with CI.
5. Have a different model family or a human independently review the objective and diff.
6. Resolve findings and conversations, obtain green required checks on the exact commit,
   then mark the PR ready for the maintainer to merge.

The hard rule is that the implementer is not the only reviewer. Independent review starts
from the issue objective and the diff, not from the author's defense as its sole source.

### Convergence is mechanical

Step 6 above ends on a computed condition, never on an agent's satisfaction. The standing
decision is
[keeplin ADR 0008](https://github.com/jsunyermias/keeplin/blob/main/docs/adr/0008-trusted-evaluator-verified-disposal-and-a-bounded-history-claim.md),
adopted for this repository by [ADR 0002](docs/adr/0002-adopt-the-keeplin-review-loop.md).

**Nothing in this repository computes convergence.** `.github/scripts/check-review-loop.js` is
here and its tests run in CI, but no workflow executes it: the evaluator workflow itself is
deliberately absent, because a file under `.github/workflows/` on the default branch is
executable by definition and cannot be staged. ADR 0002 records why, and what has to be answered
before it arrives.

So the rule is upheld by discipline, by the pull-request ledger and by `docs/review-stalls.md`.
Do not describe a pull request here as "converged" as though a machine said so: no machine has
said so yet.

- A finding **blocks** only if it is *reified*: expressed as something that fails
  mechanically — a test, a property, a contract assertion, or a `scripts/check-docs.sh`
  check. A finding that cannot be reduced to a failing check is **advisory**: recorded in the
  ledger, not blocking. Advisory is not a verdict on importance; it is a statement about what
  can be checked, and a real defect filed advisory still earns a follow-up issue.
- **A pull request has converged when its required checks are green and no reified finding is
  open.** "The reviewer is satisfied" is not a convergence condition. Green means positive
  evidence: a check that has not finished is not a green check.
- Every finding is recorded in the pull request's **review ledger** with a stable ID and one
  state: `open`, `resolved`, `dismissed` or `advisory`. A `dismissed` finding cites its reason
  — a priority decision or an accepted ADR — and re-raising it does not reopen it and does not
  start a round unless the code in its area changed.
- A finding that names a mechanical check is reified and cannot simultaneously have `advisory`
  state.
- The blocking set `{red required checks} ∪ {open reified findings}` must shrink strictly each
  round.
- The brake is state, not a clock. When the loop-state hash repeats, or the blocking set has
  not shrunk for three rounds, the loop **escalates to the maintainer** naming the exact
  finding or check that is stuck, and the stall is recorded in
  [`docs/review-stalls.md`](docs/review-stalls.md) the way review debt is recorded. Continuing
  to iterate after a stall without that record is prohibited.
- A digest-chained journal detects accidental corruption and casual editing that does not also
  rebuild its unkeyed digests. It does not authenticate history against an actor able to add or
  modify a repository workflow. Deletion is detected only when a surviving descendant commits
  to the deleted record. An actor with repository write access can truncate the newest record
  and a shorter prefix reads as though those rounds never happened; terminal truncation is not
  detected.

Bounded-history anchor: terminal truncation can erase reification history and enable advisory convergence.

This is a floor beneath independent review, never a substitute for it. A converged pull request
with no independent reviewer is still unmergeable, and convergence never ticks the review boxes
of `.github/pull_request_template.md`. The ledger is part of the diff the independent reviewer
examines.

### Independent review is not an agent's to waive

The hard rule binds every agent without exception. An agent does not waive independent
review, does not treat its own re-reading of the diff as satisfying it, and does not tick
the review boxes of `.github/pull_request_template.md` on that basis. Merging is the
maintainer's act; an agent that performs one on the maintainer's instruction has executed a
decision, not supplied the missing review.

Only the maintainer sets the requirement aside, explicitly and for one named pull request.
Silence, ambiguity, a green CI run, a deadline and a bare "merge it" are not waivers to
infer — and an instruction that would merge an unreviewed change is acted on only after
saying so plainly.

Before acting on a waiver, say once, in a sentence or two, what goes unchecked: which diff,
which family implemented it, and the class of defect an independent reviewer would have gone
looking for. Name that risk concretely rather than restating the rule. Then comply without
repeating the objection — the decision belongs to the maintainer and has been made.

A waived change merges as **review debt**, not as a reviewed change. In the same session it
merges, record it in [`docs/review-debt.md`](docs/review-debt.md), naming the follow-up issue
or the sweep that will carry the deferred review. The entry clears only when an independent
reviewer has actually examined the merged change. Until then the change is merged, not done.

## ADR requirements

Security, privacy, persistence, cross-repo, documentation-contract, routing, rendering and
data-fetching architecture changes require an accepted ADR before implementation. This also
applies to new operational dependencies and to removing or weakening an existing
protection. The canonical lifecycle, numbering rules, registry and template live in
[`docs/adr/`](docs/adr/README.md).

`proposed` does not authorize implementation: only the maintainer moves a decision to
`accepted` or `rejected`. Once accepted, its decision body is historical record; replace it
with a new superseding ADR instead of rewriting it to match later code. If an issue depends
on an undecided ADR, stop at the decision boundary rather than embedding an unreviewed
architecture choice in code.

Cross-repository decisions are canonical in `keeplin/docs/adr/`; frontend-only decisions
live here. Both records and both PRs link each other instead of duplicating a decision.

## Definition of done

A change is done only when its issue criteria are met; applicable code, companions, graph
and project docs agree; focused and repository checks pass or explicit blockers are
recorded; cross-repo surfaces are coordinated; its review loop has converged — required checks
green and no reified finding open; and an independent reviewer has examined the objective and
diff. A maintainer waiver defers that examination and never removes it: an open entry in
`docs/review-debt.md` is an open condition here, and so is an open entry in
`docs/review-stalls.md`.

Do not call a change or deployment production-ready based only on happy-path tests. Claims
must cover failure behavior, security boundaries, compatibility, operations and rollback
evidence appropriate to the change.

## Protected `main`

The repository requires changes through PRs, required status checks on the exact merge
candidate, resolved conversations, and protection against force-pushes and deletion. The
maintainer performs merges. See `CONTRIBUTING.md` for the contributor flow.
