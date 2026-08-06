# 0003 — One shell, two view modes: card grid and editing panes

- Status: accepted
- Date: 2026-08-05 (accepted 2026-08-06)
- Decision owners: repository maintainer
- Scope: keeplin-web
- Issue: follow-up to the bootstrap — "imitar el layout de Keep con personalidad" and "dos modos
  de vista que partan del mismo sistema base"
- Acceptance PR: [#8](https://github.com/jsunyermias/keeplin-web/pull/8) — the same pull request
  that introduces it, as ADR 0002 was. What that PR *implements* is grid mode only; acceptance
  authorizes the rest, it does not mean the rest is present.
- Supersedes: none
- Superseded by: none

## Context and problem

`keeplin-web` currently renders one screen: `App.tsx` with a header and a list. The maintainer
wants two ways of working with the same notes:

- **Grid mode** — the Google Keep shape: a masonry of variable-height cards, a collapsed
  composer, pinned notes separated from the rest. Made for capture and for scanning many notes.
- **Panes mode** — the Obsidian shape: a second left drawer beside the first, and one, two or
  three editing panes the user arranges. Made for writing and for holding several notes open.

Both must sit on **one base**: the same top bar, the same primary navigation, the same tokens.
Two independent screens that happen to look similar would drift, and every later feature would
have to be built twice.

This is not a component decision. Where the mode lives, what a pane is, and where the user's
arrangement is stored are inherited by every screen built afterwards, and `AGENTS.md` requires an
accepted ADR for rendering architecture and for any client-side persistence before either is
implemented.

## Forces and requirements

- **One chrome, two contents.** The top bar and primary rail are identical in both modes; only
  the content region and the second drawer differ.
- **The arrangement must survive a reload,** or "personalizado por el usuario" means nothing.
- **No new operational dependency without its own decision.** A docking/pane-layout library is a
  runtime dependency and would need its own ADR; this one does not assume one.
- **The visual language stays editorial.** The Keep *structure* is adopted; the Material
  *surface* is not — no elevation, no tonal fills, no sans body face. Tokens already encode this.
- **No router exists yet.** Whatever this decides must not pretend one does.

## Threat model

Not a security decision, with one exception worth stating: **persisted layout is untrusted
input.** A stored arrangement naming three panes, a pane referencing a deleted note, or a mode
string the build no longer knows must not be able to render a broken or empty application. The
loader validates and falls back to the default rather than trusting what it reads.

Nothing here changes the daemon's attack surface: no new endpoint, no new credential, no change
to what is sent over the wire.

## Options considered

**A. Two screens, no shared shell.** Each mode owns its own chrome. Rejected: the top bar,
search, navigation and status indicator would exist twice and drift apart, which is the failure
mode this repository spends most of its tooling preventing.

**B. One shell, a mode flag, and a content slot.** The shell renders chrome plus whatever the
active mode returns; the mode owns only its content region and whether a second drawer exists.
**Chosen.**

**C. A generic docking framework.** `golden-layout`, `react-mosaic` or similar. Rejected for now
on two grounds: it is a new operational dependency requiring its own ADR, and every such library
ships an opinionated visual language that would have to be overridden token by token — the exact
cost this project avoided by not taking a component library.

**D. Mode as a URL route.** Rejected *for now*, not on merit: there is no router, and adding one
is a separate architectural decision. Recorded as the expected successor — see *Consequences*.

## Decision and justification

### The shared base

A single `AppShell` owns three fixed regions and one slot:

| Region | Grid mode | Panes mode |
|---|---|---|
| Top bar | brand, search, mode switch, connection status | identical |
| Primary drawer | Notas · Destacadas · Cuadernos · Etiquetas · Papelera | identical |
| Secondary drawer | absent | present — the notebook and note tree |
| Content | masonry grid + composer | 1–3 editing panes |

The shell knows nothing about cards or editors. A mode is a module that declares whether it wants
the secondary drawer and returns the content region.

### What a pane is

A pane holds **one note**, or nothing. Panes are arranged **horizontally only**, and there are
**at most three**.

The bound is deliberate and worth defending: below three the arrangement is describable in a
sentence and fits a laptop; above three each pane is too narrow to write in, and the layout model
has to become a tree rather than a list — which is the point where option C stops being
avoidable. If three ever proves too few, that is a new decision, not a constant to bump.

### What the secondary drawer holds

**The notebook and note tree**, and nothing else for now.

This was the one question left open when the ADR was written, and the maintainer answered it at
acceptance rather than deferring it. The reason it is the tree and not an outline or a backlink
panel: without hierarchical navigation, opening a *second* note into a *specific* pane depends
entirely on the search field, which makes the mode awkward on its first day. An outline and a
backlink panel are both useful and neither is load-bearing — the mode works without them.

Both remain candidates and neither is decided here. An outline requires parsing note bodies, and
backlinks require either a daemon endpoint or client-side filtering over `NoteLink`; each is a
later decision. If the drawer eventually holds more than one of them, how they coexist — tabs, a
stack, a switcher — is part of that decision and not of this one.

### Where the arrangement is stored

**`localStorage`, under one versioned key.** The stored value is the mode, the pane count, and
the note ID in each pane.

The alternative was the daemon's `/profile` endpoint, which would follow the user across
browsers. Rejected: it means inventing a shared wire field, which is a `keeplin-core` change and
requires a coordinated pull request in `jsunyermias/keeplin` plus a new identifier in
`docs/cross-repo-contracts.txt`. That is a real cross-repository commitment in exchange for
convenience on a preference that is arguably per-device anyway. If it later proves wrong, a
superseding ADR moves it, and the loader below is the only code that changes.

Loading is **validating, not parsing**: an unknown mode, a pane count outside 1–3, or a malformed
payload resets to the default arrangement. A note ID that no longer resolves leaves its pane
empty rather than failing the render.

### Invariants this establishes

- The top bar and primary drawer are rendered by the shell, never by a mode.
- A mode owns its content region and may request the secondary drawer; it owns nothing else.
- Pane count is 1, 2 or 3 — validated on read, not assumed.
- Persisted layout is untrusted input and always has a fallback.
- No mode may introduce a runtime dependency; that needs its own ADR.
- Every value still resolves through a `--kp-*` token.

## Consequences and risks

**Positive.** Adding a third mode later — a calendar, a graph — costs a content region, not a
chrome. Chrome fixes reach both modes at once. The pane model is small enough to hold in the head.

**Negative, and stated rather than discovered.** Because the mode is state and not a route:

- **No deep links.** A pane arrangement cannot be shared or bookmarked.
- **The back button does not undo a mode switch.**

Both are real and both are the cost of not having a router. The expected successor is a routing
ADR that moves mode and pane state into the URL, at which point `localStorage` becomes a fallback
for the last-used arrangement rather than the source of truth.

**Residual risks.**

- *Two modes, one test surface.* Nothing forces a change to the shell to be exercised in both
  modes. There are no component tests yet, so this is carried by review.
- *`localStorage` is per-origin and silent.* A user on two browsers has two arrangements and is
  told nothing. Accepted; `/profile` is the fix and it costs a cross-repo change.
- *Three panes is a guess.* It is bounded, documented and cheap to revisit — but it is a guess,
  made without usage data, on a project with one user.
- *The secondary drawer's content is decided; its depth is not.* It holds the notebook and note
  tree. How that tree behaves on a large corpus — lazy loading, collapse state, whether it
  persists alongside the pane arrangement — is not settled here, and the first version may be a
  flat list of notebooks before it is a tree.

## Compatibility, migration, and rollback

No wire impact: no new endpoint, no new shared identifier, no change to `src/api/types.ts`.
`docs/cross-repo-contracts.txt` is untouched, which is precisely why `/profile` was rejected.

Migration is not applicable — there is no stored layout to convert. The first load with no key
present is the default arrangement, which is the same path as a corrupted key.

Rollback is cheap while only one mode exists: delete the panes module and the mode switch, and
the shell degrades to grid mode with the secondary drawer removed. Once notes are routinely
opened in panes the cost rises, not in code but in habit.

## Verification plan

- `npm run typecheck`, `npm test`, `npm run build`, `npm run check:docs`, `npm run check:tooling`.
- Unit tests for the layout loader specifically, since it is the only part that consumes
  untrusted input: an unknown mode, a pane count of 0 and of 4, a malformed payload, an absent
  key, and a pane naming a note that no longer exists.
- **Not covered, and stated rather than assumed:** there are no component tests in this
  repository, so neither mode's rendering is verified mechanically. Both are checked by running
  the application in a browser, the way the same-origin constraint was found during bootstrap.

## Equivalent decision in the other repository

None. This is a frontend-only decision: it introduces no shared wire or format surface and adds
no identifier to `docs/cross-repo-contracts.txt`. `jsunyermias/keeplin` needs no companion change.

Should the arrangement later move to `/profile`, that *would* become a cross-repository decision,
canonical in `keeplin/docs/adr/`, and this ADR would be superseded rather than amended.
