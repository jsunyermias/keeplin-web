---
name: Implementation task
about: A change with observable acceptance criteria
title: ""
labels: ""
assignees: ""
---

## Objective

<!-- One paragraph: what should be true after this change that is not true now. -->

## Acceptance criteria

<!-- Observable, checkable statements. Not "improve X" but "given A, the UI shows B".
     Each becomes a row a reviewer can verify against the diff without asking the author. -->

- [ ]
- [ ]

## Scope boundary

<!-- What this issue deliberately does NOT cover. Keeplin-web is a client for the local
     daemon: anything that belongs to keeplin-srv (multi-user auth, sharing, the collab
     protocol) is out of scope by construction and should be named here if it came up. -->

## Affected surfaces

- [ ] `src/api/types.ts` — a shared wire type (**requires a coordinated PR in
      `jsunyermias/keeplin`**; nothing mechanical connects the two sides)
- [ ] `src/api/*` — the transport or an endpoint
- [ ] `src/App.tsx` or a new component
- [ ] `src/styles/*` — tokens or global styles
- [ ] `scripts/*` or `docs/templates/*` — the documentation contract (**requires an ADR**)
- [ ] Build, CI or tooling configuration

## ADR

- [ ] Not required — reason:
- [ ] Required — link (an ADR must be **accepted**, not merely proposed, before
      implementation starts):

Security, privacy, client-side persistence, the cross-repo type mirror, the documentation
contract, routing/rendering/data-fetching architecture, a new runtime dependency, or
weakening an existing protection all need one. See `docs/adr/README.md`.

## Verification plan

<!-- Which of the repository checks cover this, and what a reviewer should exercise by hand.
     Name negative paths explicitly: what should fail, and how it should fail. -->

## Notes

<!-- Prior art, links to daemon handlers in jsunyermias/keeplin, screenshots. -->
