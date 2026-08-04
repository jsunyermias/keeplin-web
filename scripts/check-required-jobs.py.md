# `scripts/check-required-jobs.py` — a coupling that used to be only prose

Companion for `scripts/check-required-jobs.py`. Python carries **no mechanical contract** in this
repository — `source_kind` recognizes only TypeScript and shell — so this is a convention
companion. It is not walked by `scripts/check-docs.sh` and its content is not verified against
the source. Treat every quotation below as illustrative, and the source as authoritative.

The script itself is covered by tests: `npm run check:tooling` runs
`scripts/tests/test_ported_files.py`.

---

## What this file configures

Nothing. It is a checker, invoked as check 13 of `scripts/check-docs.sh`. It reads
`REQUIRED_JOBS` out of `.github/scripts/check-review-loop.js` and the job names out of
`.github/workflows/ci.yml`, and fails when the evaluator requires a job CI does not define.

## Why it exists

The evaluator converges a pull request only when every job named in `REQUIRED_JOBS` reports
`success`. Those names are strings on one side and YAML keys on the other, with nothing between
them: no compiler, no import, no type.

PR #6 documented this coupling in three companions and left it at that. The independent review
of that PR rejected the mitigation — correctly. Prose in three documents is a warning to a
reader who happens to open one of them, and the failure this coupling produces is invisible to
readers by construction: an armed evaluator whose required job was renamed does not go red. It
waits for a job nobody reports, forever, which looks *exactly* like a legitimate stall. The
worst possible time to discover it is the moment the loop is finally armed and something else is
already going wrong.

The review also pointed out the thing that makes a checker possible at all: it lives outside the
copied files, so it costs nothing in byte-identity. That objection to editing the evaluator does
not apply to asserting something about it from the outside.

## Decisions worth knowing

### The parsing is shallow on purpose

This is a regex over an array of string literals and a regex over `name:` at job-definition
indentation. It is not a JavaScript parser and not a YAML parser, and it should not become
either.

Both shapes are fixed and simple, and the checker fails closed and loudly when it cannot find
what it expects — an evaluator without the literal, or a workflow without job names, is an error
rather than a pass. That is the right trade for a guard whose entire job is to notice that two
strings stopped agreeing. A real parser would add a dependency and a second thing to be wrong.

### Job names, not step names

Indentation is what distinguishes them: jobs declare `name:` four spaces in, steps six or more.
Matching a step name would let a rename hide behind an unrelated step that happens to carry the
old string. A test constructs exactly that trap — renaming the job while giving a step the job's
former name — and asserts the checker still fails.

### It checks one direction

Every required job must be defined. The converse is deliberately not checked: CI may define jobs
the evaluator does not require, which is what `Knowledge graph up to date` was before it became
required, and what any future advisory job would be.

### It does not check branch protection

The third place these strings appear is the required-check list in Settings → Branches, which is
repository configuration and not a file. Nothing here can read it. A job can be renamed
consistently in both files and still break protection, and that failure remains a reader's
responsibility — recorded in `.github/workflows/ci.yml.md`.

## Cross-file couplings

- `REQUIRED_JOBS` in the evaluator and `name:` in `ci.yml` — the coupling this file exists to
  assert.
- `.github/scripts/check-review-loop.js` is a verbatim copy pinned by
  `scripts/check-ported-files.py`. When a rename is genuinely wanted, the CI job is what moves;
  the evaluator moves only by re-porting from `keeplin`.
- `scripts/check-docs.sh` invokes this as check 13 and must keep doing so.

## Verification

`npm run check:tooling` runs the mutation tests: each required job renamed in turn, a workflow
with no job names, an evaluator without the literal, a missing file, and the step-name trap.

`npm run check:docs` runs it against the real repository.
