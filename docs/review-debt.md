# Review debt

Changes merged **without** the independent review that `AGENTS.md` requires, deferred by an
explicit maintainer waiver for one named pull request.

A waiver defers independent review; it never removes it. An open entry here is an open
condition in the definition of done: the change is merged, not done. An entry clears only
when an independent reviewer — a human, or a model family other than the implementer's —
has actually examined the merged change against its objective and diff. Clearing it means
recording who reviewed it and when, not deleting the row.

Record the entry in the same session the waived change merges, not afterwards.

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

The implementer flagged the first and fourth items in the PR body. A review that only
confirms the author's self-reported concerns has not been an independent review, so those
are a starting point rather than the scope.

### #2 — ADR 0001 acceptance

Documentation-only, and narrow. The substance — whether the companion contract should be
adopted — was the maintainer's decision and was made explicitly. What remains reviewable is
that the status transition is recorded consistently across the ADR, the registry and the
changelog, and that the registry now routes readers to a superseding ADR rather than
implying the decision body can be edited.

### Why the debt is bounded

Branch protection on `main` now requires an approval, so no further change can merge
unreviewed. These two entries are the whole of the debt and it cannot grow.

## Cleared

| PR | Merged | Reviewed | Reviewer | Notes |
|---|---|---|---|---|
| _(none)_ | | | | |
