# `src/components/NoteTree.tsx` — the secondary drawer's notebook and note tree

Self-contained companion for `src/components/NoteTree.tsx`. It documents **every code block of
the source file, in source order, with its complete code embedded** — a reader with only this
file must be able to understand and modify the module without opening anything else, so
project-wide conventions are deliberately re-explained here (hyper-redundancy is intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here; grep it
in either direction. Each block section covers, in this fixed order: **Identification**,
**Code**, **What it does**, **Dependencies**, **Used by**, **Repeated context**.

This is what [ADR 0003](../../docs/adr/0003-dual-mode-shell-and-pane-layout.md) decides goes in
the secondary drawer, and the reason is recorded there: without hierarchical navigation, opening
a *second* note into a *specific* pane depends entirely on the search field, which makes the panes
mode awkward on its first day. An outline and a backlink panel are both useful, neither is
load-bearing, and neither is decided.

---

## Overview

**Identification** — file-level block: the imports. Marker `// md:Overview`.

**Code** — complete and verbatim:

```tsx
// md:Overview
import type { ReactElement } from "react";

import type { Note, Notebook, Uuid } from "../api/types";
import styles from "./NoteTree.module.css";
```

**What it does** — brings in the return type, the two wire shapes this renders, the identifier
type its callback carries, and the scoped class names.

Note what is **absent**: no API import. This component never fetches notebooks or notes and never
opens anything itself — it reports a chosen identifier upward and `src/App.tsx` decides which
pane it lands in. That is what keeps the landing rule (`nextPaneIndex`) a pure function that can
be argued with in a test rather than buried in a click handler.

**Dependencies** —
- `react` — `ReactElement`.
- `../api/types` — `Note`, `Notebook`, `Uuid`; expects: `note.notebook_id` is always present.
- `./NoteTree.module.css` — the scoped class names.

**Used by** — every block below.

**Repeated context** — the CSS Module import is typed by `src/env.d.ts`.

---

## fn groupByNotebook

**Identification** — exported function
`groupByNotebook(notebooks: Notebook[], notes: Note[]): { groups: …; orphans: Note[] }`. Marker
`// md:fn groupByNotebook`.

**Code** — complete and verbatim:

```tsx
// md:fn groupByNotebook
export function groupByNotebook(
  notebooks: Notebook[],
  notes: Note[],
): { groups: { notebook: Notebook; notes: Note[] }[]; orphans: Note[] } {
  const known = new Set(notebooks.map((notebook) => notebook.id));
  return {
    groups: notebooks.map((notebook) => ({
      notebook,
      notes: notes.filter((note) => note.notebook_id === notebook.id),
    })),
    orphans: notes.filter((note) => !known.has(note.notebook_id)),
  };
}
```

**What it does** — puts every note under its notebook, **preserving the daemon's order in both
dimensions**, and collects the ones whose notebook is not in the list.

**`orphans` is the whole reason this function is worth testing.** The two lists come from two
independent requests: `/notes` returns a page of at most 50, `/notebooks` returns the shelf.
Nothing makes them consistent — a note can name a notebook created after the shelf was fetched,
deleted since, or simply outside whatever page the daemon returned. Grouping by notebook alone
would make those notes **silently vanish from the tree**, which is the worst failure a navigation
panel can have: the user knows the note exists, sees no error, and concludes the application lost
it.

The invariant is therefore conservation, and it is the same one `partitionByPin` keeps in
`NoteGrid.tsx`: every input note appears exactly once across `groups` and `orphans`.

An empty notebook produces a group with no notes rather than being dropped. A notebook the user
created is a place they expect to find, empty or not.

The `Set` is built once rather than searching the array per note; with a shelf of this size that
is legibility, not speed — the shape states "membership test".

It is exported so the split can be unit-tested without rendering anything, which is the only part
of this file with behaviour worth pinning.

**Dependencies** — `Note`, `Notebook`; expects: `notebook.id` is unique, and `note.notebook_id` is
a plain string, so a note falls in exactly one place.

**Used by** — `NoteTree` below, and `NoteTree.test.ts`.

**Repeated context** — ordering comes from the daemon; this module never sorts.

---

## fn NoteTree

**Identification** — exported component `NoteTree({ notebooks, notes, open, onOpen })`. Marker
`// md:fn NoteTree`.

**Code** — complete and verbatim:

```tsx
// md:fn NoteTree
export function NoteTree({
  notebooks,
  notes,
  open,
  onOpen,
}: {
  notebooks: Notebook[];
  notes: Note[];
  open: Uuid[];
  onOpen: (id: Uuid) => void;
}): ReactElement {
  const { groups, orphans } = groupByNotebook(notebooks, notes);
  return (
    <div className={styles.tree}>
      {groups.map(({ notebook, notes: contained }) => (
        <details className={styles.group} key={notebook.id} open>
          <summary className={styles.summary}>
            {notebook.title}
            <span className={styles.tally}>{contained.length}</span>
          </summary>
          <NoteList notes={contained} onOpen={onOpen} open={open} />
        </details>
      ))}
      {orphans.length > 0 && (
        <details className={styles.group} open>
          <summary className={styles.summary}>
            Sin cuaderno
            <span className={styles.tally}>{orphans.length}</span>
          </summary>
          <NoteList notes={orphans} onOpen={onOpen} open={open} />
        </details>
      )}
    </div>
  );
}
```

**What it does** — renders one collapsible group per notebook, plus a "Sin cuaderno" group when
anything was orphaned.

**`<details>`/`<summary>` rather than a custom disclosure.** Keyboard operation, the expanded
state exposed to assistive technology, and the open/closed toggle are all native. A `<div>` with
an `onClick` and a rotating chevron would need `aria-expanded`, a `role`, key handling and focus
management to reach the same place.

**The `open` attribute means groups start expanded and their state is not persisted.** ADR 0003
records this as an open question — whether the tree's collapse state persists alongside the pane
arrangement is *not* settled, and the honest consequence is that every reload re-expands
everything. On a large corpus that is wrong; on this one it is the least surprising default.

The orphan group renders only when it has contents, so the normal case shows no phantom heading.
Its title is prose, not a notebook name, because there is no notebook to name.

**Dependencies** —
- `groupByNotebook` above — expects: returns every input note in exactly one place.
- `NoteList` below.
- `./NoteTree.module.css` — `tree`, `group`, `summary`, `tally`.

**Used by** — `src/App.tsx`, passed to `AppShell` as `secondary` when the mode is `panes`.

**Repeated context** — the notes passed in are the *filtered* ones, so typing in the top bar's
search narrows the tree as well as the content region. That follows from `App` passing `visible`
rather than `notes`, and it is the behaviour a user expects from a search that sits above both.

---

## fn NoteList

**Identification** — local component `NoteList({ notes, open, onOpen })`. Marker
`// md:fn NoteList`.

**Code** — complete and verbatim:

```tsx
// md:fn NoteList
function NoteList({
  notes,
  open,
  onOpen,
}: {
  notes: Note[];
  open: Uuid[];
  onOpen: (id: Uuid) => void;
}): ReactElement {
  if (notes.length === 0) {
    return <p className={styles.empty}>Vacío</p>;
  }
  return (
    <ul className={styles.list}>
      {notes.map((note) => (
        <li key={note.id}>
          <button
            aria-current={open.includes(note.id) || undefined}
            className={styles.entry}
            onClick={() => onOpen(note.id)}
            type="button"
          >
            {note.title === "" ? "Sin título" : note.title}
          </button>
        </li>
      ))}
    </ul>
  );
}
```

**What it does** — renders one group's notes as a list of buttons, marking the ones currently
open in a pane.

**It is not exported.** Both call sites are in this file, and exporting it would invite a second
tree elsewhere that drifts from this one. The companion contract still requires it to be
documented as its own block, which is why it has a marker.

Entries are `<button>` inside `<li>`, not clickable `<li>`. A list item is not focusable or
activatable; a button is, for free.

`aria-current={open.includes(note.id) || undefined}` uses the presence idiom: React renders
`aria-current="false"` for `false`, and both the CSS selector and assistive technology key on the
attribute *existing*, so `"false"` would mean "yes". Passing `undefined` removes it.

`open` is an array rather than a `Set` because it holds at most three identifiers. `includes` over
three elements is not a cost worth a different data structure, and the array is what the layout
already has.

**An untitled note is labelled, not blank.** A button whose accessible name is the empty string is
unreachable in practice — nothing to read, nothing to announce. `NoteCard` makes the opposite
choice for the same field, rendering nothing at all, and the difference is deliberate: a card has
a body to show, a navigation entry has only its name.

`Vacío` is rendered for an empty notebook instead of nothing, so an expanded group never looks
like a rendering failure.

**Dependencies** — `./NoteTree.module.css` — `empty`, `list`, `entry`.

**Used by** — `NoteTree` above, twice.

**Repeated context** — clicking reports the identifier upward; `src/App.tsx` applies
`nextPaneIndex` to decide which pane it fills — the leftmost empty one, or pane 0 when all are
full.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2; CI
publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the same
ignored `graphify-out/` layout locally. Download or generate the graph for this exact commit
before refreshing EXTRACTED relationships; local Graphify is never required to use this
companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `NoteTree` — defined here; the secondary drawer's only content (INFERRED)
- `groupByNotebook` — defined here; the notebook/note grouping and its orphan rule (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/api/types.ts` — supplies `Note`, `Notebook` and `Uuid` (INFERRED)
- `src/env.d.ts` — types the CSS Module import (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/App.tsx` — renders it as the shell's secondary drawer in panes mode (INFERRED)
- `src/components/NoteTree.test.ts` — the unit tests (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- Every note appears exactly once across `groups` and `orphans`; none is ever dropped.
- A notebook with no notes still renders, as an empty group.
- This module never sorts — the daemon's order is preserved in both dimensions.
- `aria-current` is absent rather than `"false"` when a note is not open.
- Entries are real `<button>`s, keyboard-reachable without extra handlers.
- An untitled note still has a non-empty accessible name.
- All styling resolves through `--kp-*` tokens; no inline styles, no literal colours.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `groupByNotebook` function | `// md:fn groupByNotebook` |
| 3 | `NoteTree` component | `// md:fn NoteTree` |
| 4 | `NoteList` component | `// md:fn NoteList` |
