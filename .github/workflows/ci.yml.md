# `.github/workflows/ci.yml` — the required checks

Companion for `.github/workflows/ci.yml`. YAML carries **no mechanical contract** in this
repository: it is not walked by `scripts/check-docs.sh` and its content is not verified
against the source. Treat every quotation below as illustrative, and the source as
authoritative.

---

## What this file configures

The single `check` job that gates every pull request into `main`, and the push builds for
`main` and `claude/**` branches.

## Decisions worth knowing

### The docs checks run *before* `npm ci`

`scripts/companion_tool.py` uses only the Python standard library, so the documentation
contract can be verified with nothing installed. Putting those steps first means a broken
lockfile or an unavailable registry still produces a docs verdict instead of failing the
whole job before any check has run.

### `check:tooling` runs before `check:docs`

A defect in the checker must fail independently of the contract it checks. If the tool's
own tests are red, the contract's verdict is not trustworthy, and running them first says
so in the step order.

### `typecheck` is a separate step from `build` and `test`

Vite and Vitest both transform TypeScript with esbuild, which strips types without checking
them. Neither would catch a type error. `npm run build` chains `typecheck` first for the
same reason, so this step is nominally redundant — it is kept separate because a failure
then names *type-check* rather than *build*, which is a materially better signal.

### `permissions: contents: read`

The job reads the repository and nothing else: no comment posting, no artifact upload, no
token with write scope. Narrowing it here rather than relying on the repository default
means adding a step that needs more permission is a visible diff.

### `types: [… edited …]` on `pull_request`

The job re-runs when a PR's title or body changes, so evidence recorded in the PR template
is checked against the same head commit that CI verified.

### No dependency audit yet

`npm audit --omit=dev` is the intended gate and is not wired in. `SECURITY.md` records
this as outstanding rather than leaving the absence implicit.

### No Graphify job yet

`jsunyermias/keeplin` publishes a `knowledge-graph-<sha>` artifact from a second job. This
repository's `.graphifyignore` is written for that corpus, but the job itself is not added:
the pinned extractor version and its determinism check are a decision to make once, and
`AGENTS.md` already describes the graph as optional for understanding the repository.

## Cross-file couplings

- `node-version` here must match `"engines".node` in `package.json` — otherwise CI
  validates against a runtime no contributor uses.
- Every `run:` line names an npm script or a path in `scripts/`. A rename breaks CI with no
  compile-time link; `package.json.md` records the same coupling from the other side.
- The job name `Check, Test & Lint` is the branch-protection required-check identifier.
  Renaming it makes protection wait forever for a check nobody reports, silently blocking
  every pull request with no red signal. Change it only together with the required-check
  list in Settings → Branches.
- `branches: [main, "claude/**"]` on `push` must cover the branch-naming convention agents
  are told to use, or agent branches get no pre-PR signal.

## Verification

The workflow verifies itself by running. Its own correctness — permissions, step order,
the job name matching branch protection — has no automated check and is caught only by
review.
