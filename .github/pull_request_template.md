## Summary

<!-- What changes, why, and who is affected? -->

## Linked work

- Issue:
- Companion PR in `jsunyermias/keeplin` (if a shared wire type changed):
- Accepted ADR or `not required` with reason:

## Author assertions

These are claims made by the implementer and must remain distinct from CI evidence.

- [ ] The diff is limited to the linked issue and contains no unrelated changes.
- [ ] I checked every acceptance criterion against the resulting behavior.
- [ ] Source, companion documents, Graphify corpus configuration and project documentation
      are consistent; no generated `graphify-out/` or `dist/` file is staged.
- [ ] Every embedded TypeScript fence passes the mechanical fidelity check, and I re-read
      the companion **prose** after running `sync-companion-code` — the tool synchronizes
      code, not explanations.
- [ ] `docs/context-manifest.json` was regenerated if companion metadata changed.
- [ ] Wire types still mirror `keeplin-core`: `snake_case` field names, serialized
      `Option<T>` as `T | null`, `skip_serializing_if` fields as `?: T`. Any new cross-repo
      identifier has a coordinated PR pinning it in `jsunyermias/keeplin`.
- [ ] Frontend invariants hold: `http.ts` is still the only `fetch`, `events.ts` the only
      `WebSocket`, change frames are treated as invalidation signals rather than deltas,
      requests are abortable, and styles resolve through `--kp-*` tokens.
- [ ] No secret, credential or internal hostname is introduced into a `VITE_` variable,
      which would be inlined into the shipped bundle.
- [ ] I assessed negative paths, failure behavior and security appropriate to this change.
- [ ] Every required ADR is accepted and linked; this PR does not cross an unresolved
      decision boundary.
- [ ] I have not described the change as production-ready based only on happy-path tests.

## Verification reported by the author

<!-- Record exact commands and outcomes. Use "not run — reason" where appropriate. -->

| Check | Result |
|---|---|
| `npm run typecheck` | |
| `npm test` | |
| `npm run build` | |
| `npm run format:check` | |
| `npm run check:docs` | |
| `npm run check:tooling` | |
| `GRAPHIFY_REQUIRED=1 ./scripts/check-graph.sh` when applicable | |

## Review ledger

Every finding raised in the review loop, with a stable ID and exactly one state. A finding
**blocks** only when it is *reified* — named as something that fails mechanically: a test, a
property, a contract assertion, or a `scripts/check-docs.sh` check. A finding that cannot be
reduced to a failing check is `advisory`: recorded, not blocking. A `dismissed` finding cites
the priority decision or accepted ADR that settles it, and re-raising it does not reopen it
unless the code in its area changed. See
[ADR 0002](../docs/adr/0002-adopt-the-keeplin-review-loop.md).

States: `open` · `resolved` · `dismissed` · `advisory`. An `open` finding must name a failing
check; leave `Reified by` as `advisory` only for a finding that is not blocking.
`scripts/check-docs.sh` check 10 rejects any other state.

| ID | Round | Reified by | State | Resolution |
|---|---|---|---|---|

<!-- keeplin-review-loop-metadata {"genesisEvidence":null,"tombstones":[]} -->

### Round log

`Blocking` is the size of `{red required checks} ∪ {open reified findings}` and must shrink
strictly each round. A repeated loop-state hash, or no shrink for 3 rounds, escalates to the
maintainer and is recorded in [`docs/review-stalls.md`](../docs/review-stalls.md). Required
jobs must explicitly report `success`; skipped, neutral, missing and unknown are not green.

| Round | Loop-state hash | Blocking |
|---|---|---|

**No evaluator computes these fields in this repository yet** — see ADR 0002. Fill them in by
hand and do not describe a pull request as converged as though a machine said so.

Convergence is not review. This section is a separate, conjunctive requirement: a pull
request can converge above and still be unmergeable for want of an independent reviewer.

## Verified by CI

<!-- Complete from GitHub checks, not from the author's local claims. -->

- [ ] Required checks are green on the exact head commit.
- [ ] No required check is skipped or neutral without an accepted explanation.
- CI run or check-suite link:

## Independent review

The independent reviewer receives the objective and diff; the author's explanation is not
the sole source.

- Reviewer (human or model family):
- Implementer (human or model family):
- [ ] Reviewer is independent from the implementer.
- [ ] Blocking findings are resolved and conversations are closed.
- Review evidence/link:

Independent review is not the implementer's to skip. If it did not happen, this PR merges
only on an explicit maintainer waiver for this PR, and merges as review debt.

- Maintainer waiver (leave empty unless the maintainer set the review aside here):
  - Where the maintainer said so:
  - What goes unreviewed:
  - Entry in `docs/review-debt.md`:
  - Follow-up issue or sweep that will carry the deferred review:

## Merge readiness

- [ ] PR is out of draft only after implementation and self-review are complete.
- [ ] Required CI is green on the merge candidate.
- [ ] Independent review is recorded, or a maintainer waiver and its review-debt entry are.
- [ ] Companion PR status is consistent with this PR.

The maintainer performs the merge.
