# `.github/workflows/ci.yml` — the required checks

Companion for `.github/workflows/ci.yml`. YAML carries **no mechanical contract** in this
repository: it is not walked by `scripts/check-docs.sh` and its content is not verified
against the source. Treat every quotation below as illustrative, and the source as
authoritative.

---

## What this file configures

Two jobs gating every pull request into `main`, plus the push builds for `main` and
`claude/**` branches:

| Job | Name | What it proves |
|---|---|---|
| `check` | `Check, Test & Lint` | The code type-checks, tests, builds, is formatted, and every companion is byte-faithful |
| `graph` | `Knowledge graph up to date` | The Graphify corpus is the one `.graphifyignore` describes, the graph is useful, and the build is deterministic |

They are independent jobs rather than steps of one, so a graph failure does not mask a test
failure and both verdicts arrive on the same commit.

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

### The graph job pins the extractor version

`graphifyy==0.9.25`, the same version `jsunyermias/keeplin` pins. This is not caution about
breaking changes in general: `check-graph.sh` builds the graph **twice** and fails if the
two disagree, so an extractor that changed behaviour mid-job would fail determinism for a
reason having nothing to do with this repository. The pin makes that impossible.

### The artifact is published with `if-no-files-found: error`

A silently empty artifact is worse than none: `AGENTS.md` tells readers to download the
graph for a given commit, and an empty download looks like "this commit has no graph"
rather than "the upload broke". `include-hidden-files: true` is needed because
`graphify-out/` contains a dotted cache directory.

### Retention is 14 days

Long enough to review a pull request against its own graph, short enough that the artifact
store does not accumulate one build per commit indefinitely. The graph is reproducible from
the commit, so an expired artifact is regenerable rather than lost.

## Cross-file couplings

- `node-version` here must match `"engines".node` in `package.json` — otherwise CI
  validates against a runtime no contributor uses.
- Every `run:` line names an npm script or a path in `scripts/`. A rename breaks CI with no
  compile-time link; `package.json.md` records the same coupling from the other side.
- Both job names — `Check, Test & Lint` and `Knowledge graph up to date` — are
  branch-protection required-check identifiers. Renaming one makes protection wait forever
  for a check nobody reports, silently blocking every pull request with no red signal.
  Change either only together with the required-check list in Settings → Branches.
- The `graphifyy` version pinned here must match the one named in `AGENTS.md` and in
  `scripts/check-graph.sh`'s own error message, or a contributor reproducing CI locally
  installs a different extractor than CI used.
- `branches: [main, "claude/**"]` on `push` must cover the branch-naming convention agents
  are told to use, or agent branches get no pre-PR signal.

## Verification

The workflow verifies itself by running. Its own correctness — permissions, step order,
the job name matching branch protection — has no automated check and is caught only by
review.
