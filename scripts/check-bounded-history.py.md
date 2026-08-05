# `scripts/check-bounded-history.py` — the limitation that may not be quietly dropped

Companion for `scripts/check-bounded-history.py`. Python carries **no mechanical contract** in
this repository — `source_kind` recognizes only TypeScript and shell — so this is a convention
companion. It is not walked by `scripts/check-docs.sh` and its content is not verified against
the source. Treat every quotation below as illustrative, and the source as authoritative.

The script itself is covered by tests: `npm run check:tooling` runs
`scripts/tests/test_bounded_history.py`.

---

## What this file configures

Nothing. It is a checker, invoked as check 11 of `scripts/check-docs.sh`.

It makes two assertions about every enrolled document. First, that one exact line — the
**bounded-history anchor** — appears in it:

> Bounded-history anchor: terminal truncation can erase reification history and enable advisory
> convergence.

Second, that some *other* line in the same document also discusses truncation.

### Why the second assertion exists

An independent review of PR #6 found that the first assertion alone does not protect what
[ADR 0002](../docs/adr/0002-adopt-the-keeplin-review-loop.md) claimed it protects. Every
explanatory paragraph could be deleted while the anchor survived, and the check would stay
green — certifying a limitation the document no longer explained. Worse, the test suite pinned
the harmless direction (canonical sentence without the anchor → fail) and left the damaging one
unpinned.

The finding was accepted with one correction to its reasoning. The anchor is not a content-free
marker: it is a sentence that *states* the limitation, so a document reduced to the anchor alone
still carries the claim. What vanishes is the explanation — why the limitation exists, what it
means for the threat model, what an operator should do about it.

So the second assertion protects the explanation, and the checker now says so rather than
letting the ADR overstate it. Be clear about what it buys: it raises "delete everything but one
line" to "delete everything but two lines". It cannot judge whether the surviving prose is
correct, complete, or even about this limitation.

## Why a checker exists for one sentence

The review loop's history is a digest chain, and that chain has a specific, non-obvious limit:
an actor with repository write access can delete the newest record, after which the evaluator
reads the shorter prefix as though that round never happened. If the deleted record was the one
establishing that a finding was *reified*, the finding can then converge as advisory — the loop
reports success on a history in which the blocking finding never existed.

That is a real property of the accepted design, not a defect awaiting a fix. It is exactly the
kind of caveat that gets trimmed from a document during an unrelated edit, by someone who reads
it as hedging. Once trimmed, the remaining prose describes a guarantee the system does not
provide.

The anchor is a fixed string so that removing it is a deliberate act rather than a side effect
of rewording, and the check makes CI notice.

## Decisions worth knowing

### It is **raw enrolment**, not rendered visibility

The check compares whole lines against the file's raw text. An anchor inside a fenced code
block, or inside an HTML comment, satisfies it — and the tests pin that behaviour rather than
tolerate it.

This is deliberate and worth understanding before "improving" it. The alternative is parsing
Markdown to determine whether a line is visible to a reader, which means implementing a
Markdown subset, deciding what counts as visible, and then defending that decision. The
narrower rule is defensible precisely because it claims less: it guarantees the sentence is
*present*, not that anyone sees it.

The consequence is stated rather than hidden: the anchor can satisfy this check and still be
invisible on the rendered page.

> **Upstream note.** `jsunyermias/keeplin` added a `reader_visible_markdown()` function to its
> `scripts/companion_tool.py` — a Markdown-subset parser that would support a visibility claim.
> Nothing calls it. It was deliberately not ported here, because porting an uncalled function
> under this repository's documentation contract costs a full companion for code that runs
> never.

### Enrolment is a fixed list, not a discovery rule

`SURFACES` names its documents literally. A new document that makes the same bounded claim is
not enrolled until someone adds it, and nothing detects the omission.

Discovery — "every file mentioning the digest chain" — would be the wrong trade: it would enrol
documents that merely reference the mechanism, and every new mention would break CI until its
author pasted a sentence they did not need. A short, explicit list is auditable.

### Enrolment now matches `keeplin`'s three surfaces

`.github/scripts/README.md` joined `SURFACES` in the change that ported the evaluator's library,
so the document explaining the evaluator carries the limitation on what its journal proves.
`test_bounded_history.py` pins the enrolment against the checker's own literal list, so the two
cannot drift.

### The explanation requirement is not a second fixed string

Only the anchor is byte-pinned. The prose around it is checked for a substring (`truncat`),
deliberately: pinning a second exact sentence would fail today, because the three surfaces word
the limitation differently and should — `AGENTS.md` states it as a contract rule, the evaluator
README as a threat-model bound, `docs/review-stalls.md` as an operational consequence. A test
pins that free wording passes.

### It fails closed, per surface

A missing file, an unreadable file, a file without the anchor and a file with the anchor but no
explanation are four distinct failures, each reported with the surface that caused it. A test
guts each surface in turn to confirm the check does not merely pass in aggregate.

## Cross-file couplings

- `ANCHOR` here must be byte-identical to the line in every file listed in `SURFACES`. That is
  the whole mechanism; there is deliberately no fuzzy match.
- `SURFACES` must list every document that states the bounded-history limitation. Nothing
  enforces the converse — a document can state it without being enrolled.
- `CLAIM` (`truncat`) must stay a substring the three surfaces genuinely use. Narrowing it to a
  full sentence would break them; widening it to something they all contain incidentally would
  make the second assertion vacuous.
- `scripts/check-docs.sh` invokes this as check 11 and must keep doing so, or the anchor stops
  being enforced with no visible change.
- The anchor text is shared with `jsunyermias/keeplin`. It is not a pinned cross-repo contract
  identifier in `docs/cross-repo-contracts.txt`, so nothing detects the two drifting apart.

## Verification

`npm run check:tooling` runs 16 mutation tests: near-miss wording, a non-standalone anchor, the
canonical sentence without the anchor, a missing surface, each surface independently, the two
raw-enrolment cases (fenced block and HTML comment), and the three that came out of the PR #6
review — an anchor surviving alone after its prose is deleted, an anchor that cannot satisfy the
explanation requirement by repeating itself, and freely-worded prose that must pass.

`npm run check:docs` runs it against the real repository.
