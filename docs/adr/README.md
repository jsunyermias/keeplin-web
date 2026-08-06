# Architecture Decision Records

This directory is the canonical record of architectural decisions for
`jsunyermias/keeplin-web`. An ADR records a decision, its alternatives, the invariants it
establishes, its compatibility and migration impact, its failure modes, how it is
verified, and how it is rolled back.

## When an ADR is required

Before implementation, not after. A change needs an accepted ADR when it touches:

- **Security or privacy** — authentication, credential handling, the Content Security
  Policy, anything that weakens or removes an existing protection.
- **The cross-repo surface** — how this repository mirrors `keeplin-core`'s wire types, or
  any new identifier in `docs/cross-repo-contracts.txt`.
- **Persistence** — client-side storage of any kind (`localStorage`, IndexedDB, a service
  worker cache) and its retention.
- **The documentation contract** — the companion format, the marker grammar, or the
  mechanical checks in `scripts/`.
- **A new operational dependency** — a runtime framework, a state-management library, a
  build step that changes how the application is deployed or audited.
- **Routing, rendering or data-fetching architecture** — decisions that every subsequent
  component inherits.

Adding a component, an endpoint wrapper or a stylesheet does not need an ADR.

## Lifecycle

| Status | Meaning |
|---|---|
| `proposed` | Written and open for discussion. **Does not authorize implementation.** |
| `accepted` | The maintainer has approved it. Implementation may proceed. |
| `rejected` | The maintainer has declined it. The record stays as history. |
| `superseded` | Replaced by a later ADR, which is named in this one's header. |

Only the maintainer moves a decision out of `proposed`. If an issue depends on an
undecided ADR, stop at the decision boundary rather than embedding an unreviewed
architecture choice in code.

Once accepted, an ADR's decision body is historical record. Do not rewrite it to match
later code — write a superseding ADR instead, and mark the original `superseded`.

## Numbering

Four digits, zero-padded, allocated in order, never reused:
`NNNN-short-kebab-case-title.md`. `0000-template.md` is the template and is not a
decision.

## Cross-repository decisions

Decisions that span repositories are canonical in `keeplin/docs/adr/`. A decision recorded
there is not repeated here; this directory links to it. Decisions that concern only the
web frontend live here. Both records and both pull requests link each other rather than
duplicating a decision.

## Registry

| # | Title | Status | Date |
|---|-------|--------|------|
| [0001](0001-companion-contract-for-typescript.md) | Companion contract for TypeScript sources | accepted | 2026-08-04 |
| [0002](0002-adopt-the-keeplin-review-loop.md) | Adopt keeplin's mechanical review-loop convergence | accepted | 2026-08-04 |
| [0003](0003-dual-mode-shell-and-pane-layout.md) | One shell, two view modes: card grid and editing panes | accepted | 2026-08-05 |

ADR 0001 was written alongside the repository bootstrap so the decision could be reviewed
against working tooling rather than in the abstract, and accepted by the maintainer once
that tooling was in `main`. Its decision body is now historical record: amend the contract
by writing a superseding ADR, not by editing this one to match later code.

ADR 0002 was accepted in the same pull request that introduces it, rather than in a
follow-up one as 0001 was. Both routes are legitimate — the lifecycle table above requires a
maintainer decision, not a particular number of pull requests — but the difference is worth
knowing when reading the two headers side by side. Its decision body is likewise historical
record from now on. In particular, **the staging it decides is part of the decision**:
adopting it does not authorize arming the evaluator, which is the third stage and is
explicitly withheld. Do not read "ADR 0002 is accepted" as "the review loop is enforced
here".

ADR 0003 took the same route as 0002, and carries the same distinction. Acceptance authorizes
the panes mode, the mode switch, the secondary drawer and the persisted arrangement — **none of
which the accepting pull request implements.** That pull request lands grid mode on the shared
shell and stops there, because it was written before the decision existed. Do not read "ADR 0003
is accepted" as "the second mode exists". Its decision body, including the secondary drawer's
content, is historical record from now on.
