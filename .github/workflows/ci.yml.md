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

### `permissions: checks: read` and `contents: read`

The workflow reads the repository and its own check runs, and nothing else: no comment
posting, no token with write scope. Narrowing it here rather than relying on the repository
default means adding a step that needs more permission is a visible diff.

`checks: read` exists only for the permission canary below. It is the *read* half of the
scope the canary proves the token does not have in *write* form, and it is deliberately not
`checks: write` — granting write to prove write is forbidden would make the assertion
vacuous.

A `permissions:` block can only narrow what the repository already allows. If Settings →
Actions → General is set to *Read repository contents and packages permissions*, `checks:
read` is not grantable and the canary's `GET` fails before it ever reaches the `PATCH`.
The repository must be set to *Read and write permissions* for this workflow to run as
written; the narrowing here is what keeps that repository-level maximum from reaching the
job.

### The permission canary

The trusted evaluator's entire security model rests on one assumption: a pull-request token
cannot rewrite its own check runs. If it could, a head branch would manufacture a green
required check and the evaluator would be reporting on evidence the head controls — the
journal would faithfully record a forged observation.

That assumption is a GitHub platform behaviour, not something this repository controls, and
it can change without any diff here. So the workflow asserts it instead of trusting it: it
reads the head commit's check runs, finds this job's own check-run ID, and `PATCH`es it.
The step passes only on **403**. A 200 would mean the evaluator's evidence is forgeable, and
CI should go red on the day that becomes true rather than on the day it is exploited.

It runs only on `pull_request`, because that is the token whose scope is being asserted; a
`push` build has a different token and the claim would not be the same claim.

The step tests exit codes rather than parsing prose: `test "${status}" = 403`. Both `curl`
invocations write their body to a file and capture only `%{http_code}`, so a proxy returning
an HTML error page cannot be mistaken for a verdict.

### `types: [… edited …]` on `pull_request`

The job re-runs when a PR's title or body changes, so evidence recorded in the PR template
is checked against the same head commit that CI verified.

### The evaluator's tests run last

`node --test .github/scripts/check-review-loop.test.js` is the final step of the `check`
job, and the ordering is deliberate. The evaluator is governance machinery, not application
code: a regression in it must not abort the job before the docs, type, test and build
verdicts have been reported. Putting it first would mean a broken evaluator hides whether
the frontend itself is healthy.

The tests run under `node --test` rather than Vitest because the evaluator is CommonJS
running on Actions' Node, not part of the Vite application. `.github/scripts/package.json`
declares `"type": "commonjs"` so `require` works there despite the repository root declaring
`"type": "module"`; that scoping is what let the files be copied from `jsunyermias/keeplin`
byte-for-byte instead of diverging.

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
- **This workflow's numeric ID is the evaluator's trust anchor.** `review-loop-evaluator.yml`
  accepts a `workflow_run` only from the workflow whose ID equals the `CI_WORKFLOW_ID`
  repository variable. Deleting and recreating this file allocates a new ID, and the
  evaluator then silently accepts nothing; the variable must be updated in the same change.
  `.github/scripts/README.md` records the same coupling from the evaluator's side.
- The `check` job name `Check, Test & Lint` is also the string the canary greps for in the
  check-runs response, and the string the evaluator's required-job list must name. It is
  coupled in three places, none of which the compiler can see.

## Verification

The workflow verifies itself by running. Its own correctness — step order, the job name
matching branch protection, the `CI_WORKFLOW_ID` coupling — has no automated check and is
caught only by review.

The one exception is the platform assumption the canary asserts. That single claim is
checked on every pull request; everything else about this file is checked by a reader.
