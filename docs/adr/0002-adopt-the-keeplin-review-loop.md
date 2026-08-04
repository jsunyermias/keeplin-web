# 0002 — Adopt keeplin's mechanical review-loop convergence

- Status: proposed
- Date: 2026-08-04
- Decision owners: repository maintainer
- Scope: cross-repo
- Issue: follow-up to the repository bootstrap — "traslada los cambios a keeplin-web"
- Acceptance PR: link once the ADR is accepted
- Supersedes: none
- Superseded by: none

## Context and problem

`jsunyermias/keeplin` has decided, across eleven ADRs (0004–0014), that the
implementation↔review loop must end on a **computed condition** rather than on an agent
declaring itself satisfied. A pull request converges when its required checks are green and no
*reified* finding is open; findings live in a per-pull-request ledger; a stagnating loop
escalates to the maintainer and is recorded rather than iterated on quietly.

`keeplin-web`'s `AGENTS.md` was written before those decisions and still ends step 6 of the
workflow on "resolve findings and conversations" — a human judgement with no computed
condition anywhere. The two repositories are meant to be governed by one contract, and this
one is now the weaker half.

**This is not a decision this repository gets to make from scratch.** Its own
[`docs/adr/README.md`](README.md) says cross-repository decisions are canonical in
`keeplin/docs/adr/` and are linked rather than duplicated. What is left for this ADR is
narrower and genuinely local: *whether* to adopt, and *what adoption means here* given that
this repository has neither the evaluator nor an answer to the problem below.

## Forces and requirements

- **One contract, two repositories.** A reader moving between them must not have to work out
  which convergence rule applies where.
- **No duplicated decision records.** Eleven copied ADRs would drift from their originals with
  nothing to detect it.
- **Do not enforce what cannot be exited.** A gate that can enter a state with no exit is worse
  than no gate: it blocks every pull request and the only escape is to remove the gate.
- **Policy without enforcement is honest only if it says so.** Adopting the prose while the
  mechanism is absent is defensible; implying the mechanism exists is not.

## Threat model

The review loop's own threat model is decided upstream in keeplin ADR 0008 and is not
re-litigated here. One property matters to this decision and is restated because this
repository now carries the same claim: the journal's unkeyed digest chain detects accidental
corruption and casual editing, **not** forgery by another repository workflow holding the same
App identity, and **not** terminal truncation. An actor with repository write access can delete
the newest record; the evaluator then reads the shorter prefix as though that round never
happened, and a finding whose reification was established only in the deleted record can
converge advisory.

`scripts/check-bounded-history.py` exists so that limitation cannot be quietly dropped from the
documents that state it.

## Options considered

**A. Do nothing.** Leave `keeplin-web` on the older contract. Rejected: the repositories then
disagree about what "done" means, and the divergence is silent.

**B. Copy all eleven ADRs.** Literal parity. Rejected: it creates eleven records that can drift
from their originals with no mechanical link, which is the failure mode the "canonical in one
repository" rule exists to prevent.

**C. Adopt by reference, in two stages.** This ADR adopts the decisions and links them; the
policy, the ledger, the stall register and the bounded-history checker land now; the evaluator
lands separately, once the genesis problem below has an answer. Chosen.

**D. Adopt and port the evaluator immediately.** Rejected on evidence, not on principle — see
*Consequences*.

## Decision and justification

Adopt keeplin ADRs 0004–0014 by reference. They remain canonical there; this repository links
them and does not restate their decision bodies.

Adoption is staged:

**Now (this change):**

- `AGENTS.md` carries the convergence rule, the reified/advisory distinction, the ledger
  states, the stagnation brake and the bounded-history limitation.
- `.github/pull_request_template.md` carries the review ledger and round log.
- `docs/review-stalls.md` is the stall register, alongside `docs/review-debt.md`.
- `scripts/check-bounded-history.py` mechanically requires the bounded-history anchor in every
  enrolled surface, and `scripts/check-docs.sh` gains it as check 12 plus a check 11 that
  validates ledger row states.

**Deferred (a separate change):** `.github/scripts/check-review-loop.js`, its tests, its
recovery tool and `.github/workflows/review-loop-evaluator.yml` — the machinery that makes
convergence computed rather than asserted.

Invariants this establishes:

- A finding blocks only if it is reified; everything else is advisory and recorded.
- Ledger rows use exactly one of `open`, `resolved`, `dismissed`, `advisory`.
- Every enrolled surface carries the bounded-history anchor, byte for byte.
- Convergence is never a substitute for independent review; the two are conjunctive.
- Marker names (`keeplin-review-loop-authorize`, `keeplin-review-loop-metadata`) keep their
  `keeplin-` prefix in both repositories: they are protocol identifiers the evaluator matches
  on, not repository names.

## Consequences and risks

**Positive.** The two repositories state one rule. The parts that need no evaluator work
immediately: the ledger makes findings enumerable, and the stall register makes a stuck loop
visible instead of absorbable.

**Negative, and the reason for staging.** Until the evaluator lands, convergence here is
asserted rather than computed — which is precisely what keeplin ADR 0004 set out to end. This
ADR does not pretend otherwise; `docs/review-stalls.md` says so in its own opening.

**The risk that decided the staging.** At the time of writing, `keeplin` itself has an **open,
exitless stall**: [keeplin#203](https://github.com/jsunyermias/keeplin/pull/203) is stuck on
`GENESIS`, and keeplin's own register records that *no procedure for authorizing a genesis
directive exists in either repository*. Under ADR 0013 an empty journal evaluates immediately,
but synthetic `GENESIS` stays open and reified until an ordinary verified authorization closes
it. `keeplin-web`'s journal is empty. Porting the evaluator today would therefore reproduce a
state with no exit available to the author, on every pull request, and the only escape would be
to remove the gate again. Waiting costs nothing that this change does not already deliver.

**Residual risks.**

- *A policy nobody enforces decays.* Mitigated only partly: checks 11 and 12 are real, but no
  check verifies that a ledger was filled in honestly.
- *Enrolment is fixed, not discovered.* `check-bounded-history.py` names its surfaces
  literally. A new document making the same bounded claim is not enrolled until someone adds
  it, and nothing detects the omission.
- *The anchor is a raw line match.* An anchor inside a fenced block or an HTML comment
  satisfies it. That is deliberate — the checker makes no rendered-visibility claim — but it
  means the anchor can be present and invisible to a reader.

## Compatibility, migration, and rollback

No wire, format or runtime impact: this change touches governance documents and one checker.
Nothing an external system observes changes, and no application code is affected.

Migration is not applicable — there is no existing ledger or journal to convert. The first pull
request opened after this change carries the new template sections.

Rollback is total and cheap: remove checks 11 and 12 from `scripts/check-docs.sh`, delete
`scripts/check-bounded-history.py` and its tests, and revert the three documents. No source
file changes and no history is invalidated.

## Verification plan

- `npm run check:docs` — checks 11 and 12 run repository-wide.
- `npm run check:tooling` — mutation tests over the anchor checker: a near-miss anchor, a
  non-standalone anchor, a missing surface, each surface checked independently, and the
  canonical sentence without the anchor.
- **Negative check performed:** the checker was run against a fixture tree with each surface
  gutted in turn, confirming it fails closed per surface rather than only in aggregate.
- Not verifiable here, and stated rather than assumed: nothing tests that the evaluator would
  work in this repository, because the evaluator is not in this repository.

## Equivalent decision in the other repository

The canonical decisions are keeplin ADRs
[0004](https://github.com/jsunyermias/keeplin/blob/main/docs/adr/0004-review-loop-convergence.md),
[0005](https://github.com/jsunyermias/keeplin/blob/main/docs/adr/0005-loop-history-outside-the-pull-request-body.md),
[0006](https://github.com/jsunyermias/keeplin/blob/main/docs/adr/0006-trusted-review-loop-history.md),
[0007](https://github.com/jsunyermias/keeplin/blob/main/docs/adr/0007-trusted-evaluator-and-dual-store-history.md),
[0008](https://github.com/jsunyermias/keeplin/blob/main/docs/adr/0008-trusted-evaluator-verified-disposal-and-a-bounded-history-claim.md)
(standing; supersedes 0004–0006),
[0009](https://github.com/jsunyermias/keeplin/blob/main/docs/adr/0009-review-governance-evaluated-from-the-default-branch.md),
[0011](https://github.com/jsunyermias/keeplin/blob/main/docs/adr/0011-bounded-journal-authenticity.md),
[0012](https://github.com/jsunyermias/keeplin/blob/main/docs/adr/0012-default-branch-review-governance.md)
(supersedes 0009),
[0013](https://github.com/jsunyermias/keeplin/blob/main/docs/adr/0013-genesis-anchor-on-an-empty-journal.md)
and
[0014](https://github.com/jsunyermias/keeplin/blob/main/docs/adr/0014-correct-the-empty-journal-decision-record.md).

No change is required in `keeplin` for this adoption: it introduces no shared wire or format
surface and adds no identifier to `docs/cross-repo-contracts.txt`. The dependency is one-way —
this repository follows decisions taken there.

Two observations for the maintainer, offered as findings rather than as part of this decision:

1. **`reader_visible_markdown` in keeplin's `scripts/companion_tool.py` has no caller.** It was
   deliberately not ported here for that reason. `check-bounded-history.py` states in its own
   docstring that it does not parse Markdown, so the function appears to be the abandoned half
   of a superseded approach.
2. **The genesis-anchor stall has no documented exit.** Until it does, the evaluator cannot
   safely be adopted by a repository starting from an empty journal — which is every repository
   that has not already run it.
