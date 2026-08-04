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

`scripts/check-bounded-history.py` requires the anchor sentence — which states the limitation
rather than merely marking it — in every enrolled surface, and requires each surface to say
something further about truncation elsewhere.

An earlier version of this ADR claimed the checker existed "so that limitation cannot be quietly
dropped". An independent review showed that overstated it: the original check would have passed
a document reduced to the anchor line alone. The correction has two halves. The reviewer's
framing was that the anchor is an empty seal certifying vanished content — that part is not
right, because the anchor is itself a statement of the limitation. What the original check
genuinely failed to protect is the *explanation*: the surrounding prose that says why the
limitation exists and what an operator should do about it. The second assertion protects that,
and buys a bar rather than a guarantee — "delete everything but one line" becomes "delete
everything but two lines".

## Options considered

**A. Do nothing.** Leave `keeplin-web` on the older contract. Rejected: the repositories then
disagree about what "done" means, and the divergence is silent.

**B. Copy all eleven ADRs.** Literal parity. Rejected: it creates eleven records that can drift
from their originals with no mechanical link, which is the failure mode the "canonical in one
repository" rule exists to prevent.

**C. Adopt by reference, in stages.** This ADR adopts the decisions and links them; the
policy, the ledger, the stall register and the bounded-history checker land first; the
evaluator's library lands as a second change, without the workflow that would run it; the
workflow and its configuration are a third step the maintainer takes once the genesis problem
below has an answer. Chosen.

**D. Adopt, port the evaluator, and arm it in one change.** Rejected on evidence, not on
principle — see *Consequences*. Note that this option is about *arming*, not porting: a library
nothing executes cannot enter an exitless state, so the two are separable and this ADR separates
them. Where the line falls is decided in stage 2: a workflow file is not separable this way.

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
  enrolled surface, and `scripts/check-docs.sh` gains it as check 11, plus a check 10 that
  validates ledger row states.

**Stage 2 — the evaluator's library and its tests (second change).**
`.github/scripts/check-review-loop.js`, its 139 tests and `check-review-loop-recovery.js` are
ported from `jsunyermias/keeplin` **byte-for-byte**, alongside an adapted
`.github/scripts/README.md` (this repository has no `check-review-governance.js`). `ci.yml`
gains the permission canary that asserts the platform assumption the evaluator's trust model
rests on, and runs the evaluator's tests as its last step. `.github/scripts/README.md` joins the
bounded-history anchor's enrolled surfaces, so the document that explains the evaluator carries
the limitation on what its journal proves.

Verbatim copying is the decision, not an accident of convenience. Nothing mechanical links the
two copies, so any edit made while porting becomes a permanent divergence that no check will
ever report. `scripts/check-ported-files.py` turns that from an author's claim into a check: it
hashes each file against a manifest generated from `keeplin`'s own blobs at the pinned commit.

Be exact about what that buys, because the review of round 2 caught this ADR rounding it up. The
checker is deliberately offline, so it cannot verify where the hashes came from: it proves the
local copies match the manifest, nothing more. What makes a wrongly-born copy detectable is that
the manifest's generation is *reproducible* — anyone can run
`git show be18dd4:<path> | sha256sum` and compare. The property holds by a single reproducible
act, not by the mechanism, and this ADR should not have said otherwise in a repository whose
whole subject is that distinction.

**`.github/workflows/review-loop-evaluator.yml` is deliberately NOT in stage 2.** An earlier
draft included it and described the result as "installed but switched off". That was wrong, and
an independent review's question about the unarmed behaviour exposed it. A library file is inert
because nothing executes it; a workflow file on the default branch is executable *by
definition*. Once merged, that workflow would listen for every CI completion, reach its
`CI_WORKFLOW_ID` guard, find no variable, and call `core.setFailed` — a red run on every pull
request, forever. Not a switched-off gate: a permanent alarm.

The distinction generalizes and is worth stating as a rule: **`.github/scripts/` can be staged;
`.github/workflows/` cannot.** Anything under `workflows/` arrives armed or does not arrive.

**The port is less divisible than this staging assumes, and the cost is named.** Removing the
workflow broke 15 of the evaluator's 139 tests, because they read the workflow file and assert
its permission set, its trigger filtering, its concurrency bound and its refusal to interpolate
pull-request content. `keeplin`'s suite treats the workflow as part of the unit under test.
Those 15 are skipped by exact name in
`.github/scripts/tests-requiring-the-evaluator-workflow.txt`; their subject is absent, so
skipping is correct rather than convenient, but the security properties they pin are
**unverified in this repository** until stage 3. CI asserts the arithmetic — total minus run must
equal the list length — so a re-port that renames a test fails instead of skipping nothing.

**Stage 3 — the workflow and its configuration.** The maintainer ports
`review-loop-evaluator.yml`, creates the `CI_WORKFLOW_ID` variable (`326858296`) in the same
change, and adds `Review loop converged` to the required checks. The permission prerequisite is
already met: Settings → Actions → General is *Read and write permissions*, confirmed by the
maintainer on 2026-08-04. **Do not take this step while the genesis problem below is open.**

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

**Why stage 2 lands anyway.** Shipping the library costs nothing and buys three things that
waiting does not. The port is reviewable now, against `keeplin`'s current files, rather than
against whatever they have drifted into by the time the blocker clears — a verbatim `diff` is
only cheap while the two are contemporaries, and check 12 now pins the comparison to a named
commit instead of an author's recollection. And the permission canary is useful on its own: the
platform assumption it asserts is worth knowing about whether or not an evaluator consumes it.

An earlier draft claimed a third benefit — that running the tests in CI catches a future edit to
the evaluator. The round-2 review showed that is near-vacuous: check 12 already makes any edit to
those files fail, byte for byte, so the tests add nothing on that axis. What they genuinely catch
is a semantic regression introduced by a deliberate re-port from a broken upstream, which is
precisely the moment someone is looking at the manifest anyway. Two benefits, not three; 124 of
the 139 tests run here, not all of them.

The cost is a reader who sees governance machinery and reasonably assumes it governs something.
That cost is paid in prose, and prose is a weak mitigation — but it is bounded, because the
thing that would actually run is not here.

**Residual risks.**

- *A policy nobody enforces decays.* Mitigated only partly: checks 10 and 11 are real — the
  ledger's row states and the bounded-history anchor — but no check verifies that a ledger was
  filled in honestly. Checks 12 and 13 do not help here: they pin the ported files and the job
  coupling, which is a different failure mode.
- *Enrolment is fixed, not discovered.* `check-bounded-history.py` names its surfaces
  literally. A new document making the same bounded claim is not enrolled until someone adds
  it, and nothing detects the omission.
- *The anchor is a raw line match.* An anchor inside a fenced block or an HTML comment
  satisfies it. That is deliberate — the checker makes no rendered-visibility claim — but it
  means the anchor can be present and invisible to a reader.
- *A library nobody runs reads as machinery that works.* A reader who sees
  `.github/scripts/check-review-loop.js` and 124 passing tests may conclude the loop is
  enforced. It is not: nothing in this repository executes that file. Mitigated by prose in
  three documents and by nothing mechanical. Keeping the workflow out of the repository is what
  makes the claim structurally true rather than merely asserted.
- *Upstream drift is still undetected.* `scripts/check-ported-files.py` pins the copy against
  `keeplin` at a fixed commit, so local drift now fails a check. It says nothing about `keeplin`
  moving on: a passing check means "identical to `be18dd4`", never "up to date". Closing that
  needs a scheduled job that fetches and diffs — proposed in the PR #6 review, not built here,
  and a different mechanism with different failure modes.
- *Branch protection is still uncoupled.* Check 13 asserts that `REQUIRED_JOBS` and `ci.yml`
  agree, but the third copy of those job names lives in Settings → Branches, which is
  configuration rather than a file. Nothing in the repository can read it.
- *The repository maximum is permissive.* Settings → Actions → General is *Read and write
  permissions*, so any workflow added here without an explicit `permissions:` block receives a
  write-scoped token. The mitigation is mechanical rather than remembered — the ported test
  `every pull-request workflow is explicitly read-only and carries the 403 canary` fails on any
  `write` scope in a pull-request workflow, and it runs here — but it covers only workflows
  triggered by `pull_request`. A `push`- or `schedule`-only workflow added later is not checked
  by it.

## Compatibility, migration, and rollback

No wire, format or runtime impact: this change touches governance documents, one checker, CI
configuration and one unexecuted library. Nothing an external system observes changes, and no
application code is affected. `src/` is untouched by both stages.

Migration is not applicable — there is no existing ledger or journal to convert. The first pull
request opened after stage 1 carries the new template sections.

Rollback of stage 1 is total and cheap: remove checks 10 and 11 from `scripts/check-docs.sh`,
delete `scripts/check-bounded-history.py` and its tests, and revert the three documents.

Rollback of stage 2 is cheaper still, because nothing executes what it adds. Deleting
`.github/scripts/` and reverting `ci.yml` leaves no residue: no journal was written, no check was
reported, and no pull request depended on either. The coupled edits are dropping
`.github/scripts/README.md` from `check-bounded-history.py`'s enrolled surfaces, and removing
checks 12 and 13 with their manifest and tests.

Rollback after stage 3 is the expensive one, and is not this change's to describe: journal
comments then exist on pull requests, and removing the required check makes previously blocked
pull requests mergeable without recording why.

## Verification plan

- `npm run check:docs` — checks 10 to 13 run repository-wide.
- `npm run check:tooling` — mutation tests over the anchor checker: a near-miss anchor, a
  non-standalone anchor, a missing surface, each surface checked independently, and the
  canonical sentence without the anchor.
- **Negative check performed:** the checker was run against a fixture tree with each surface
  gutted in turn, confirming it fails closed per surface rather than only in aggregate.
- The evaluator's own suite — **124 of its 139 tests**, run locally and as the last step of the
  `check` job. The other 15 read the absent workflow; running the suite unfiltered fails them.
  The filtered command is in `AGENTS.md` and `.github/scripts/README.md`, derived from
  `.github/scripts/tests-requiring-the-evaluator-workflow.txt`.
- `./scripts/check-ported-files.py` — check 12, with mutation tests over a single appended byte,
  each file replaced in turn, a missing file, a missing manifest, a comments-only manifest, a
  malformed line and a well-formed but wrong hash.
- `./scripts/check-required-jobs.py` — check 13, with mutation tests over each required job
  renamed in turn, a workflow with no job names, an evaluator without the literal, and a
  step-name trap.
- **Verbatim-copy check performed, and now mechanized:** the three `.js` files were compared
  against `jsunyermias/keeplin` at commit
  [`be18dd4`](https://github.com/jsunyermias/keeplin/commit/be18dd451835f045acb41948926d14d32078db88)
  and are identical. The hashes in `.github/scripts/ported-from-keeplin.sha256` were generated
  from `keeplin`'s blobs rather than from the copies — but the checker is offline and cannot
  verify that, as stated under *Decision* above. What makes a wrongly-born copy detectable is
  that the generation step is reproducible, not the local verification. `README.md` is the one
  deliberate divergence; the copies are also in `.prettierignore` so a formatter pass cannot
  destroy the property before check 12 notices.
- Not verifiable here, and stated rather than assumed: **nothing tests that the evaluator works
  against this repository.** The 124 that run here are unit tests over fixtures; they pass
  identically in a repository where the evaluator has never run. The first real evidence arrives only at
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
