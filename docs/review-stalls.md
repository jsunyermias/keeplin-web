# Review stalls

The implementation↔review loop converges mechanically: a pull request is done when its
required checks are green and no reified finding is open. When instead the loop stops making
progress, it escalates to the maintainer rather than iterating quietly. This file is the
durable record of what is currently stuck, so a loop that ran out of ideas stays visible
instead of being absorbed into another round.

The convergence rule, the blocking criterion and the bounded stagnation brake are decided in
[`keeplin/docs/adr/0008-trusted-evaluator-verified-disposal-and-a-bounded-history-claim.md`](https://github.com/jsunyermias/keeplin/blob/main/docs/adr/0008-trusted-evaluator-verified-disposal-and-a-bounded-history-claim.md),
adopted for this repository by [ADR 0002](adr/0002-adopt-the-keeplin-review-loop.md).

> **Not yet mechanically enforced here.** `keeplin` enforces this with a default-branch
> `workflow_run` evaluator (`.github/scripts/check-review-loop.js`). That evaluator is not in
> this repository yet — see ADR 0002 for what remains, and for the unresolved genesis-anchor
> problem that has to be answered before it can be. Until then, the policy below is upheld by
> discipline and by this register, exactly the way review debt is.

## What counts as a stall

The loop state is SHA-256 over canonical JSON containing normalized changed-file tuples, open
reified finding IDs and non-successful required job names. A stall is either of:

- **A repeated state.** The current hash equals an earlier round's hash: the round changed
  nothing that matters to convergence.
- **No monotonic progress.** The blocking set `{red required checks} ∪ {open reified
  findings}` has not shrunk strictly for `REVIEW_LOOP_STAGNATION_LIMIT` rounds (3 by default).

The brake measures state, not elapsed time or token budget. A slow round that shrinks the
blocking set is progress; a fast round that does not is not.

The accepted brake has two residual accounting limitations. Alternating between different
blocking sets can reset the non-shrinking streak even when the loop makes no lasting progress.
Also, records created by a legacy pull-request path used every observed red check while the
trusted path uses only its explicitly named required jobs, so a migrated journal can compare
blocking counts drawn from different domains. These are advisory limitations of the accepted
design; neither changes the convergence rule.

## How an entry is opened

The pull request fails with the exact finding or check that is stuck, and does not pass until
the stall is recorded here naming that pull request. An agent does not decide to escalate and
does not decide to keep going: continuing to iterate after a stall without this record is
prohibited. Write the entry in the same session the stall is detected.

An entry names what is stuck, not a narrative of the rounds. If the stuck item is a reified
finding, give its ID and the check that fails. If it is a red required check, name the check.

A row must name **every** current blocker as an exact token, separated by `<br>`; commas and
semicolons are ordinary characters inside a blocker name, so `F-0010` does not name `F-001`.
Mentioning the pull request elsewhere in this file, or a row under `Cleared`, does not satisfy
it. Naming the pull request without naming what stuck it would tell the maintainer nothing.

## The bound on what history proves

The journal's unkeyed digest chain detects accidental corruption and casual editing that does
not rebuild the chain. It does not authenticate records against another repository workflow,
which can use the same App identity, recompute the digests, and manufacture convergence on a
history in which no finding was ever reified. A deleted record is detected when a surviving
descendant names it. An actor with repository write access can delete the newest record and the
evaluator reads the shorter prefix as though the missing round never happened. Terminal
truncation is not detected: it can erase the record that established reification, after which
the shorter authentic prefix may converge with that finding advisory.

Bounded-history anchor: terminal truncation can erase reification history and enable advisory convergence.

## How an entry is cleared

A stall is the maintainer's to resolve, and there are exactly three exits:

1. **Fix what fails** — the reified finding's check goes green, the blocking set shrinks, and
   the loop resumes normally.
2. **Dismiss the finding with a cited reason** — a priority decision or an accepted ADR. The
   finding moves to `dismissed` in the ledger with that citation and does not reopen unless the
   code in its area changes.
3. **Reclassify it as advisory** — only when it genuinely cannot be reduced to a failing check
   and an independent authorized reference carries the machine-readable reclassification
   directive. It is then recorded, tracked as a follow-up issue, and no longer blocking. That
   authorization requirement is bounded by the truncation limit above, and the "only" holds no
   further: it is enforced while the record establishing reification survives.

Recording a stall here does not make the pull request mergeable, and neither does a green CI
run on an unrelated commit: convergence still requires zero open reified findings. Move the
entry to Cleared with the exit that was taken and a link to it.

## Open

| Detected | Pull request | Stuck on | Rounds without progress | Exit taken |
|---|---|---|---|---|
| _(none)_ | | | | |

## Cleared

| Detected | Pull request | Stuck on | Exit | Resolution |
|---|---|---|---|---|
| _(none)_ | | | | |
