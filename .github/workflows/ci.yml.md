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

A `permissions:` block can only narrow what the repository already allows; it can never raise
the repository-level maximum set in Settings → Actions → General.

**The repository is set to *Read and write permissions*** — confirmed by the maintainer on
2026-08-04, closing finding F-006 of the PR #6 review.

The route to that answer is worth keeping, because the first attempt was wrong. An earlier
version of this companion asserted the same conclusion by reasoning backwards from the canary's
`GET` returning 200. The review caught that this contradicted ADR 0002, which listed the setting
as a future step, and was right that both could not be true. The inference was also unsound on
its own terms: a 200 there does not establish which scope was granted, since check-run reads are
not necessarily gated on `checks: read` alone. The conclusion happened to be correct; the
evidence did not support it. Recorded because a right answer reached the wrong way is worth
exactly as much as a wrong one the next time the question comes up.

Two consequences:

- **Stage 3's permission step is already satisfied.** ADR 0002 lists it as something to confirm
  rather than something to change.
- **The repository maximum is permissive, so every workflow must narrow it explicitly.** A
  workflow here that omits a `permissions:` block gets a write-scoped token by default. That is
  not left to discipline: the ported test `every pull-request workflow is explicitly read-only
  and carries the 403 canary` reads every `.github/workflows/*.yml` that triggers on
  `pull_request`, requires a top-level `permissions:` block, and fails on any `write` scope in
  it. It runs here — it is not one of the 15 skipped tests — so the mitigation for the permissive
  default is mechanical rather than remembered.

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

Both `curl` invocations write their body to a file and capture only `%{http_code}`, so a proxy
returning an HTML error page cannot be mistaken for a verdict.

**A 403 alone is not the claim.** The step also asserts the *reason*, and that assertion was
added because the PR #6 review pointed out its absence: GitHub returns 403 for secondary rate
limiting too, and a rate-limited `PATCH` would certify a permission boundary that was never
measured. The original companion argued that capturing the status code was enough because an
HTML error page could not be mistaken for a verdict — true for codes, and beside the point for
reasons. Two 403s with different causes are indistinguishable by code alone.

So the body is matched for `not accessible`, the stable part of GitHub's
`Resource not accessible by integration`. Matching prose is brittle by nature; here the
brittleness points the right way. If GitHub rewords the message the step goes red and someone
re-reads it, which is what should happen when a security canary can no longer recognize what it
is measuring.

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

They run even though no workflow in this repository executes the evaluator yet. That is the
point: the library is here, so a future edit to it is caught by this repository's own checks
rather than by nobody.

### 15 of the 139 tests do not run here

This is a coverage reduction and is written down as one, in
`.github/scripts/tests-requiring-the-evaluator-workflow.txt`.

Those tests read `.github/workflows/review-loop-evaluator.yml` or its companion, and this
repository deliberately does not carry that workflow — see ADR 0002, stage 2. Their subject is
absent: each asserts a property of the workflow file, such as its least-privilege permission
set, its trigger filtering, its concurrency bound, or that it interpolates no pull-request
content. With no workflow there is nothing for them to assert, so skipping them is the
semantically correct outcome rather than a compromise — but the properties they pin are
consequently **unverified in this repository**, and stay that way until stage 3.

Discovering this is what removed the workflow from the pull request in the first place. The
test suite treats the workflow as part of the unit under test, which is the clearest possible
evidence that `keeplin`'s evaluator is not divisible into "a library" and "a workflow" the way
an earlier draft assumed.

Two decisions in how the skipping is done:

- **By exact name, not by prefix.** A prefix like `trusted_adapter_` would also swallow tests
  that do apply, silently. The list names each test in full.
- **The arithmetic is asserted.** The step runs the suite twice and requires
  `total - ran` to equal the number of listed names. A re-port that renames one of them breaks
  the step instead of skipping nothing and reporting green, which is the failure mode a skip
  list invites.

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
- **This workflow's numeric ID will be the evaluator's trust anchor.** It is `326858296`.
  The evaluator workflow accepts a `workflow_run` only from the workflow whose ID equals the
  `CI_WORKFLOW_ID` repository variable, so deleting and recreating this file allocates a new ID
  and the variable must be updated in the same change. That workflow is not in this repository
  yet — see ADR 0002 stage 3 — but the coupling is recorded here now, because the rename that
  breaks it would otherwise look harmless.
- The `check` job name `Check, Test & Lint` is the string the canary greps for in the
  check-runs response, the string `REQUIRED_JOBS` names in the ported evaluator, and a
  branch-protection required-check identifier. Two of those three are now asserted by
  `scripts/check-required-jobs.py` (check 13). The third — branch protection — is repository
  configuration, not a file, and remains a reader's responsibility.

## Verification

The workflow verifies itself by running. Its own correctness — step order, the job name
matching branch protection, the `CI_WORKFLOW_ID` coupling — has no automated check and is
caught only by review.

The one exception is the platform assumption the canary asserts. That single claim is
checked on every pull request; everything else about this file is checked by a reader.
