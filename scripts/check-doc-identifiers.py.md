# `scripts/check-doc-identifiers.py` — the check that came out of five review rounds

Companion for `scripts/check-doc-identifiers.py`. Python carries **no mechanical contract** in
this repository — `source_kind` recognizes only TypeScript and shell — so this is a convention
companion. It is not walked by `scripts/check-docs.sh` and its content is not verified against
the source. Treat every quotation below as illustrative, and the source as authoritative.

The script itself is covered by tests: `npm run check:tooling` runs the
`DocIdentifierResolution` cases in `scripts/tests/test_ported_files.py`.

---

## What this file configures

Nothing. It is a checker, invoked as check 14 of `scripts/check-docs.sh`. It collects every
`test_*` identifier appearing in prose and fails when one names a test that does not exist.

## Why it exists

Five rounds of independent review on PR #6 kept returning the same class of defect, in different
files: **prose naming a mechanism more precise, more powerful or simply more current than the one
that exists.**

- Round 2 found `.github/scripts/tests-requiring-the-evaluator-workflow.txt` crediting a Python
  test with a guarantee, written before that test was.
- Round 3 found the replacement claiming "identity" while the test behind it parsed JavaScript
  with a regex that could not deliver identity.
- Round 4 found the fix for round 3 citing, in a `ci.yml` comment, the name that same change had
  renamed — `..._one_declared_test` where the test had become `..._one_real_test`.
- Round 5 found this checker's own quantifier hiding the placeholders below, and a sixth stale
  enumeration in ADR 0002 that a *different* mechanism now covers —
  `scripts/tests/test_check_docs_inventory.py`, which compares counts rather than names.

Every individual instance was one line. The reviewer's observation was that fixing instances was
not converging, and that the shape was mechanizable: a citation is an identifier, and an
identifier either resolves or it does not.

Running the first draft of this checker immediately found a **fifth** instance nobody had
reported — `scripts/tests/test_bounded_history.py.md` documenting a test under a name it had lost
several changes earlier. That is the argument for the check in one sentence: it found a defect on
its first execution, in a file four review rounds had not opened.

## Decisions worth knowing

### It resolves the name and nothing else

This is the boundary the checker must not overstate, because overstating it would *be* the defect
it exists to catch.

Check 14 proves the cited test exists. It cannot prove the cited test asserts what the
surrounding sentence claims — that would require understanding the sentence. A companion may
still say "pinned by `test_<name>`" about a test that pins something else entirely, and no check
here will notice.

A placeholder in prose must not be shaped like an identifier, for the same reason. The short
placeholders this companion once used were invisible only because `CITED` required three
characters after `test_` while `DEFINED` required none — a real gap, since a short name could be
defined, cited and silently unresolved. Round 5 closed it, which immediately exposed the
placeholders. That is the correct trade: `test_<name>` cannot be mistaken for a citation by the
checker or by a reader.

The docstring says so, and a test asserts the docstring says so:
`test_the_checker_does_not_claim_to_verify_what_a_cited_test_asserts`.

### Python identifiers only

`test_[a-z0-9_]+` matches the naming convention of `scripts/tests/`. JavaScript test names in
the ported evaluator are arbitrary strings — `"trusted workflow ignores push runs"` — not
identifiers, so no symbol match can reach them.

That gap is covered elsewhere rather than left open:
`test_every_skipped_name_matches_exactly_one_real_test` compares the skip-list's 15 names against
what `node --test` actually produces. Two mechanisms, two namespaces, stated rather than blurred.

### It scans `.yml` and `.txt`, not just Markdown

The defect that prompted it lived in a `ci.yml` comment, and three of the five instances lived in
the `.txt` skip-list header. A Markdown-only sweep would have missed four of five.

`.github/workflows/*.yml` is globbed at one level; `*.md` and `.github/scripts/*.txt` recurse.
Generated and vendored trees are pruned by name.

### A filename is not a citation

`test_ported_files.py` names a file, not a test, so a trailing `.py` disqualifies the match.
Without that, every mention of a test module's filename would fail the check — which would make
the check unusable and therefore removed, the usual fate of a checker that cries wolf.

### Historical names are described, not quoted

The check cannot tell a stale citation from a deliberate one. Prose explaining "this used to be
called X and was renamed" is indistinguishable, to a symbol match, from prose that forgot to
follow a rename — which is the whole point.

This companion hit that on its first run: the paragraph above originally quoted the pre-rename
name in full, and check 14 failed on the document explaining check 14. No escape hatch was added.
An opt-out comment would be available to exactly the sentences most likely to be wrong, and this
repository has now been shown five times to write those sentences confidently. History is
described instead, or the surviving fragment quoted — which costs a few words and keeps the check
total.

That decision is no longer protected by this paragraph alone: two tests pin it, one asserting no
ignore marker exists in the source and one asserting a plausible `doc-identifiers-ignore` comment
does not rescue a bad citation.

### It refuses to pass vacuously

If no test definitions are found under `scripts/tests/`, every citation would resolve to nothing
and the check would report success over an empty set. It returns 1 instead, with that reason.

## Cross-file couplings

- `DEFINITIONS` must point at where tests actually live. If `scripts/tests/` moves, this checker
  silently loses its corpus — which is why the empty-corpus refusal above exists.
- `SURFACES` decides what counts as prose. A new documentation surface — say `.github/*.md` at a
  path the globs miss — is not scanned until someone adds it, and nothing detects the omission.
  Same limitation as `check-bounded-history.py`'s fixed enrolment, for the same reason.
- `scripts/check-docs.sh` invokes this as check 14 and must keep doing so.

## Verification

`npm run check:tooling` runs the mutation tests: a citation of a nonexistent test, the same in a
YAML comment, the same in a `.txt` surface, a filename that must not count as a citation, an
empty definition corpus, the assertion that the source does not overclaim, and the two that pin
the absence of an opt-out.

`npm run check:docs` runs it against the real repository.
