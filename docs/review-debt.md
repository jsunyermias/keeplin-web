# Review debt

Changes merged **without** the independent review that `AGENTS.md` requires.

Two paths lead here, and the distinction matters. A maintainer may set the requirement
aside explicitly, for one named pull request — a waiver. Or a change may simply have been
merged without a review being requested, which is **not** a waiver at all: `AGENTS.md` is
explicit that silence, ambiguity, a green CI run, a deadline and a bare "merge it" are not
waivers to infer. Recording that second case here is the remediation for it, never the
authorisation.

Either way the requirement is deferred, never removed. An open entry here is an open
condition in the definition of done: the change is merged, not done. An entry clears only
when an independent reviewer — a human, or a model family other than the implementer's —
has actually examined the merged change against its objective and diff. Clearing it means
recording who reviewed it and when, not deleting the row.

Record the entry in the same session the change merges, not afterwards.

The two entries below break that rule, and are the only ones permitted to. Both were
merged before this file had ever been filled in, and are recorded retroactively. That
follows from the requirement having been bypassed rather than waived — there was no moment
of waiving at which to write the entry. It is not a precedent: an entry written after the
fact when the requirement *was* consciously set aside is simply late.

## Open

| PR | Merged | Implementer | What went unreviewed | Risk class | Follow-up |
|---|---|---|---|---|---|
| [#1](https://github.com/jsunyermias/keeplin-web/pull/1) | 2026-08-04 | Claude (Anthropic) | The entire repository bootstrap: wire-type mirror, transport, change-feed client, companion tooling, governance documents (67 files, +15310) | protocol, security | [#3](https://github.com/jsunyermias/keeplin-web/issues/3) |
| [#2](https://github.com/jsunyermias/keeplin-web/pull/2) | 2026-08-04 | Claude (Anthropic) | The ADR 0001 `proposed` → `accepted` transition across three documents (+12/−13) | normal | [#3](https://github.com/jsunyermias/keeplin-web/issues/3) |

### #1 — repository bootstrap

Merged directly by the maintainer without a review being requested. No waiver was written
out at the time; this entry records the merge as review debt on the terms `AGENTS.md` sets,
since the requirement is deferred rather than met.

What an independent reviewer should go looking for, ordered by how costly and how invisible
a defect would be:

- **`src/api/types.ts` against `keeplin-core`.** The load-bearing one. It is a hand-written
  mirror of `serde`'s output and **nothing mechanical connects the two repositories**. A
  wrong field name, or `T | null` where a `skip_serializing_if` field needs `?: T`,
  compiles cleanly and reads `undefined` at runtime — no type error, no HTTP error, no test
  failure.
- **`src/api/events.ts` reconnection lifecycle.** Whether the `stopped` latch actually
  closes every path by which disposal could still schedule a reconnect, including React
  Strict Mode's double invocation.
- **`src/api/http.ts` transport edges.** The UTF-8 Base64 credential path, the
  `readErrorMessage` precedence and its single-read of the response body, and the two
  `undefined as T` casts on empty responses.
- **`scripts/companion_tool.py` extraction heuristics.** Regex-driven rather than a parser.
  A silent mis-extraction would mis-document code while reporting the contract as green —
  the one failure mode that undermines the rest of the documentation.
- **`SECURITY.md` claims against the code**, rather than against the prose asserting them.
- **Where the credential actually lives** once `config.ts` has read it, and what that means
  for exposure through the shipped bundle.
- **`notes.ts` / `notebooks.ts`: id encoding in URLs**, and how transport errors propagate
  to callers. Path segments are interpolated without encoding, safe only for as long as
  every id originates from the daemon.
- **Dependencies and the lockfile.** No supply-chain audit runs in CI; `SECURITY.md` says
  so, which makes it a stated gap rather than an unknown one, but not a reviewed one.
- **Whether the verifier verifies itself.** `scripts/companion_tool.py` is Python, which is
  not a supported source kind, so the tool that enforces the documentation contract is not
  itself under it.

The risk classes in the table above are **authored judgement**, not tool output. The
`RISK_RULES` in `scripts/companion_tool.py` classify context-manifest entries, not the rows
of this file; nothing mechanical assigns them here.

The implementer flagged the first and fourth items in the PR body. A review that only
confirms the author's self-reported concerns has not been an independent review, so those
are a starting point rather than the scope.

### #2 — ADR 0001 acceptance

Documentation-only, and narrow. The substance — whether the companion contract should be
adopted — was the maintainer's decision and was made explicitly. What remains reviewable is
that the status transition is recorded consistently across the ADR, the registry and the
changelog, and that the registry now routes readers to a superseding ADR rather than
implying the decision body can be edited.

### How far the debt is bounded

Branch protection was enabled on `main` after both merges and requires an approving review.
That is what stops this list from growing in the ordinary case.

It is not an absolute bound, and this section should not claim one. Whether the rule also
forbids an administrator from bypassing it is **not recorded here**, and was not verifiable
from the session that wrote this entry. If bypass is permitted, the bound is a convention
rather than a mechanism and a further entry remains possible. Check the current rule rather
than trusting this paragraph.

## Cleared

| PR | Merged | Reviewed | Reviewer | Notes |
|---|---|---|---|---|
| _(none)_ | | | | |
