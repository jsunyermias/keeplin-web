# `scripts/tests/test_bounded_history.py` — mutation tests for the anchor checker

Companion for `scripts/tests/test_bounded_history.py`. Python carries **no mechanical
contract** in this repository, so this is a convention companion: not walked by
`scripts/check-docs.sh` and not verified against the source.

---

## What this file tests

`scripts/check-bounded-history.py`, by mutation rather than by assertion of its happy path. A
checker that only ever sees a correct tree proves nothing: the question is whether it *fails*
on each way the anchor can be lost.

Each test builds a fixture tree in a temporary directory, breaks exactly one thing, and runs
the real checker as a subprocess against it.

## The mutations, and what each would otherwise let through

| Test | What would slip past without it |
|---|---|
| `canonical_sentence_without_anchor` | The prose explaining the limitation survives while the machine-checkable line is gone — the most likely real edit |
| `anchor_must_be_one_exact_standalone_line` | A prefixed anchor, i.e. the sentence absorbed into a paragraph and no longer greppable |
| `near_match_does_not_satisfy` | "might erase" for "can erase" — a reworded, weakened claim |
| `a_missing_surface_fails_closed` | A deleted document reading as "nothing to check" |
| `every_surface_is_checked_independently` | One surface carrying the anchor for all of them |
| `enrolment_remains_the_same_fixed_surfaces` | Enrolment silently widening to any file |

Two tests pin behaviour that looks like a bug and is not: an anchor inside an HTML comment, and
one inside a fenced code block, both **pass**. The checker makes a raw-enrolment claim, not a
visibility claim, and these tests exist so a future reader does not "fix" that without deciding
to.

## Decisions worth knowing

### The checker runs as a subprocess, not as an import

`run()` shells out to the real script with a fixture root. That tests the file CI actually
executes — including its shebang, its exit codes and its argument handling — rather than a
function that happens to live in it.

### Two tests reach outside the fixtures

`test_the_real_repository_passes` runs against the repository itself, so a broken real tree
fails here and not only in `check-docs.sh`. `test_changelog_names_the_real_bounded_history_checker`
and the companion test assert on real documents, pinning that the changelog names the `.py`
file rather than a `.sh` that does not exist, and that the companion states raw enrolment
without claiming visibility.

Those are documentation assertions in a test file, which is unusual and deliberate: the claim
they protect is a claim about what the checker does *not* guarantee, and that is exactly the
kind of sentence that gets confidently rewritten into something false.

### `test_enrolment_matches_the_checker_and_covers_the_evaluator`

Pins the three-surface enrolment against the checker's own source, so the list in the test and
the list in `SURFACES` cannot drift apart. `.github/scripts/README.md` joined that list in the
change that ported the evaluator's library; before then the test asserted its *absence*, so the
file could not arrive unenrolled — this test failed until it was, rather than
letting a surface arrive unenrolled and unnoticed.

## Cross-file couplings

- `SURFACES` and `ANCHOR` are duplicated from `scripts/check-bounded-history.py`. That
  duplication is the test: a change to the checker that is not mirrored here fails.
- `CANONICAL` is the prose sentence in `AGENTS.md` and `docs/review-stalls.md` that the anchor
  accompanies. If that wording changes, this constant should follow — nothing detects it.
- `BOUNDED_HISTORY_REPO` and `BOUNDED_HISTORY_CHECK` override the paths, so the suite can run
  against a different tree.

## Verification

`npm run check:tooling` discovers this file alongside `test_companion_tool.py`.
