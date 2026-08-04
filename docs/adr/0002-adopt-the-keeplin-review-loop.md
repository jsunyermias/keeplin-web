# 0002 — Adopt keeplin's mechanical review-loop convergence

- Status: accepted
- Date: 2026-08-04
- Decision owners: repository maintainer
- Scope: cross-repo
- Issue: follow-up to the repository bootstrap — "traslada los cambios a keeplin-web"
- Acceptance PR: [keeplin-web#6](https://github.com/jsunyermias/keeplin-web/pull/6) (accepted in the same pull request that introduces it)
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
this repository has no answer to the genesis problem below and therefore cannot turn the gate
on, whatever code it holds.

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

**C. Adopt by reference, in stages.** This ADR adopts the decisions and links them; the
policy, the ledger, the stall register and the bounded-history checker land first; the
evaluator lands as a second change, **installed but not armed**; arming it is a third step the
maintainer takes once the genesis problem below has an answer. Chosen.

**D. Adopt, port the evaluator, and arm it in one change.** Rejected on evidence, not on
principle — see *Consequences*. Note that this option is about *arming*, not porting: code
that is present and inert cannot enter an exitless state, so the two are separable and this
ADR separates them.

## Decision and justification

Adopt keeplin ADRs 0004–0014 by reference. They remain canonical there; this repository links
them and does not restate their decision bodies.

Adoption is staged:

**Stage 1 — the policy (first change).**

- `AGENTS.md` carries the convergence rule, the reified/advisory distinction, the ledger
  states, the stagnation brake and the bounded-history limitation.
- `.github/pull_request_template.md` carries the review ledger and round log.
- `docs/review-stalls.md` is the stall register, alongside `docs/review-debt.md`.
- `scripts/check-bounded-history.py` mechanically requires the bounded-history anchor in every
  enrolled surface, and `scripts/check-docs.sh` gains it as check 12 plus a check 11 that
  validates ledger row states.

**Stage 2 — the machinery, inert (second change).** `.github/scripts/check-review-loop.js`,
its 139 tests, `check-review-loop-recovery.js`, `.github/scripts/README.md` and
`.github/workflows/review-loop-evaluator.yml` are ported from `jsunyermias/keeplin`
**byte-for-byte**, except the README, which is adapted because this repository has no
`check-review-governance.js`. `ci.yml` gains the permission canary that asserts the platform
assumption the evaluator's trust model rests on, and runs the evaluator's tests as its last
step. `.github/scripts/README.md` joins the bounded-history anchor's enrolled surfaces, so the
document that explains the evaluator carries the limitation on what its journal proves.

Verbatim copying is the decision, not an accident of convenience. Nothing mechanical links the
two copies, so any edit made while porting becomes a permanent divergence that no check will
ever report. A byte-identical copy can at least be compared with `diff`.

The evaluator is **inert on arrival**: it triggers on `workflow_run` and accepts a run only
from the workflow whose numeric ID equals the `CI_WORKFLOW_ID` repository variable. That
variable does not exist, so no run is ever accepted, no journal record is ever written, and no
check named `Review loop converged` is ever reported. The gate is installed and switched off.

**Stage 3 — arming it (not a code change).** The maintainer creates the `CI_WORKFLOW_ID`
variable, sets Settings → Actions → General to *Read and write permissions* (a `permissions:`
block can only narrow from the repository maximum, never raise it), and adds `Review loop
converged` to the required checks. **Do not take this step while the genesis problem below is
open.**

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

**Negative, and the reason for staging.** Until stage 3, convergence here is asserted rather
than computed — which is precisely what keeplin ADR 0004 set out to end. This ADR does not
pretend otherwise; `docs/review-stalls.md` says so in its own opening.

**The risk that decided the staging.** At the time of writing, `keeplin` itself has an **open,
exitless stall**: [keeplin#203](https://github.com/jsunyermias/keeplin/pull/203) is stuck on
`GENESIS`, and keeplin's own register records that *no procedure for authorizing a genesis
directive exists in either repository*. Under ADR 0013 an empty journal evaluates immediately,
but synthetic `GENESIS` stays open and reified until an ordinary verified authorization closes
it. `keeplin-web`'s journal is empty. Arming the evaluator today would therefore reproduce a
state with no exit available to the author, on every pull request, and the only escape would be
to remove the gate again.

**Why stage 2 lands anyway.** Shipping the machinery inert costs nothing and buys three things
that waiting does not. The port is reviewable now, against `keeplin`'s current files, rather
than against whatever they have drifted into by the time the blocker clears — a verbatim
`diff` is only cheap while the two are contemporaries. The 139 tests run in CI from today, so a
future edit to the evaluator is caught by this repository's own checks instead of by nobody.
And the permission canary is useful on its own: the platform assumption it asserts is worth
knowing about whether or not the evaluator consumes it. The cost is one inert workflow file,
and a reader who must be told plainly that it is inert — which `docs/review-stalls.md`,
`.github/scripts/README.md` and this ADR all do.

**Residual risks.**

- *A policy nobody enforces decays.* Mitigated only partly: checks 11 and 12 are real, but no
  check verifies that a ledger was filled in honestly.
- *Enrolment is fixed, not discovered.* `check-bounded-history.py` names its surfaces
  literally. A new document making the same bounded claim is not enrolled until someone adds
  it, and nothing detects the omission.
- *The anchor is a raw line match.* An anchor inside a fenced block or an HTML comment
  satisfies it. That is deliberate — the checker makes no rendered-visibility claim — but it
  means the anchor can be present and invisible to a reader.
- *An inert gate reads as an active one.* A reader who sees `review-loop-evaluator.yml` in
  `.github/workflows/` has every reason to assume the loop is enforced. Mitigated by prose in
  three documents and by nothing mechanical: no check asserts that the evaluator is still
  unarmed, and none could usefully, since arming it is the intended end state.
- *The verbatim copy will drift.* `keeplin` will change its evaluator and nothing here will
  notice. The mitigation is that the copy is byte-identical today, so the drift is always
  measurable by `diff` — but measuring it requires someone to decide to look.
- *Two more couplings with no compiler.* The evaluator's accepted workflow ID must match
  `ci.yml`'s allocated ID, and its required-job list must match `ci.yml`'s job names. Both are
  strings; both fail silently by accepting nothing rather than by going red.

## Compatibility, migration, and rollback

No wire, format or runtime impact: this change touches governance documents, one checker, CI
configuration and one inert workflow. Nothing an external system observes changes, and no
application code is affected. `src/` is untouched by both stages.

Migration is not applicable — there is no existing ledger or journal to convert. The first pull
request opened after stage 1 carries the new template sections.

Rollback of stage 1 is total and cheap: remove checks 11 and 12 from `scripts/check-docs.sh`,
delete `scripts/check-bounded-history.py` and its tests, and revert the three documents.

Rollback of stage 2 is cheaper still, because the machinery is inert. Deleting
`.github/scripts/` and `.github/workflows/review-loop-evaluator.yml` and reverting `ci.yml`
leaves no residue: no journal was written, no check was reported, and no pull request depended
on either. The only coupled edit is dropping `.github/scripts/README.md` from
`check-bounded-history.py`'s enrolled surfaces and from its tests.

Rollback after stage 3 is the expensive one, and is not this change's to describe: journal
comments then exist on pull requests, and removing the required check makes previously blocked
pull requests mergeable without recording why.

## Verification plan

- `npm run check:docs` — checks 11 and 12 run repository-wide.
- `npm run check:tooling` — mutation tests over the anchor checker: a near-miss anchor, a
  non-standalone anchor, a missing surface, each surface checked independently, and the
  canonical sentence without the anchor.
- **Negative check performed:** the checker was run against a fixture tree with each surface
  gutted in turn, confirming it fails closed per surface rather than only in aggregate.
- `node --test .github/scripts/check-review-loop.test.js` — the evaluator's own 139 tests, run
  locally and as the last step of the `check` job.
- **Verbatim-copy check performed:** `check-review-loop.js`, `check-review-loop.test.js`,
  `check-review-loop-recovery.js` and `review-loop-evaluator.yml` were compared byte-for-byte
  against `jsunyermias/keeplin` at commit
  [`be18dd4`](https://github.com/jsunyermias/keeplin/commit/be18dd451835f045acb41948926d14d32078db88)
  and are identical. That SHA is the baseline any future `diff` should use. `README.md` and
  `review-loop-evaluator.yml.md` are the two deliberate divergences, both described above; the
  three copied `.js` files are listed in `.prettierignore` so a formatter pass cannot silently
  destroy the property.
- Not verifiable here, and stated rather than assumed: **nothing tests that the evaluator works
  against this repository.** Its 139 tests are unit tests over fixtures; they pass identically
  in a repository where the evaluator has never run. The first real evidence arrives only at
  stage 3, and stage 3 is exactly the step this ADR says not to take yet. That is an accepted
  gap, not an oversight.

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
   safely be *armed* by a repository starting from an empty journal — which is every repository
   that has not already run it. `keeplin-web` is now one `gh variable set` away from
   reproducing keeplin#203, which is the point at which the missing procedure stops being
   somebody else's problem.
