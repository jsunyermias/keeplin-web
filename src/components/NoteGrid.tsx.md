# `src/components/NoteGrid.tsx` — the masonry of cards, pinned first

Self-contained companion for `src/components/NoteGrid.tsx`. It documents **every code block of
the source file, in source order, with its complete code embedded** — a reader with only this
file must be able to understand and modify the module without opening anything else, so
project-wide conventions are deliberately re-explained here (hyper-redundancy is intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here; grep it
in either direction. Each block section covers, in this fixed order: **Identification**,
**Code**, **What it does**, **Dependencies**, **Used by**, **Repeated context**.

---

## Overview

**Identification** — file-level block: the imports. Marker `// md:Overview`.

**Code** — complete and verbatim:

```tsx
// md:Overview
import type { ReactElement } from "react";

import type { Note } from "../api/types";
import { NoteCard } from "./NoteCard";
import styles from "./NoteGrid.module.css";
```

**What it does** — brings in the return type, the wire shape, the card component and the scoped
class names.

**Dependencies** —
- `react` — `ReactElement`.
- `../api/types` — `Note`; expects: `is_pinned` is a boolean, always present.
- `./NoteCard` — `NoteCard`; expects: renders one note and keys nothing itself.
- `./NoteGrid.module.css` — the scoped class names.

**Used by** — every block below.

**Repeated context** — the CSS Module import is typed by `src/env.d.ts`.

---

## fn partitionByPin

**Identification** — exported function
`partitionByPin(notes: Note[]): { pinned: Note[]; rest: Note[] }`. Marker
`// md:fn partitionByPin`.

**Code** — complete and verbatim:

```tsx
// md:fn partitionByPin
export function partitionByPin(notes: Note[]): { pinned: Note[]; rest: Note[] } {
  return {
    pinned: notes.filter((note) => note.is_pinned),
    rest: notes.filter((note) => !note.is_pinned),
  };
}
```

**What it does** — splits the list into pinned and unpinned, **preserving the daemon's order
within each group**. It filters twice rather than reducing once: two passes over a page of at
most 50 notes is not a cost worth trading legibility for, and the two predicates being literal
negations of each other is the property a reader checks at a glance.

It is exported so the split can be unit-tested without rendering anything, which is the only
part of this file that has behaviour worth pinning.

**Dependencies** — `../api/types` — `Note`; expects: `is_pinned` is a plain boolean, so a note is
in exactly one of the two groups and no note is lost.

**Used by** — `NoteGrid` below.

**Repeated context** — ordering comes from the daemon; this module never sorts. `sort_key` exists
on the wire type and is the daemon's business, not the frontend's.

---

## fn NoteGrid

**Identification** — exported component `NoteGrid({ notes }: { notes: Note[] }): ReactElement`.
Marker `// md:fn NoteGrid`.

**Code** — complete and verbatim:

```tsx
// md:fn NoteGrid
export function NoteGrid({ notes }: { notes: Note[] }): ReactElement {
  const { pinned, rest } = partitionByPin(notes);
  return (
    <div className={styles.stack}>
      {pinned.length > 0 && (
        <section className={styles.section}>
          <h2 className={styles.legend}>Fijadas</h2>
          <div className={styles.columns}>
            {pinned.map((note) => (
              <NoteCard key={note.id} note={note} />
            ))}
          </div>
        </section>
      )}
      <section className={styles.section}>
        {pinned.length > 0 && <h2 className={styles.legend}>Otras</h2>}
        <div className={styles.columns}>
          {rest.map((note) => (
            <NoteCard key={note.id} note={note} />
          ))}
        </div>
      </section>
    </div>
  );
}
```

**What it does** — renders the pinned group above the rest, each as its own masonry region.

The **"Otras" heading appears only when something is pinned.** With no pinned notes there is
nothing to contrast against, and a lone "Otras" over the only group on screen is noise.

Cards are keyed by `note.id`, never by array index. The list is re-fetched whenever a change
frame arrives, so positions shift constantly; an index key would make React reuse the wrong
component and carry state — a focused input, a scroll position — onto a different note.

### The masonry is CSS `columns`, and that has a real cost

`NoteGrid.module.css` uses `columns: var(--kp-column-width)`, which is what makes cards of
different heights tile without gaps and without JavaScript measuring anything.

**It changes reading order.** CSS columns flow top-to-bottom and then to the next column, so the
visual sequence is not the DOM sequence a screen reader announces, and it is not the order a
sighted reader scans left-to-right either. Google Keep avoids this by absolutely positioning
every card from measured heights in JavaScript.

That was not adopted: it needs a measurement pass, a resize observer and a reflow on every
content change, which is a lot of machinery to buy an ordering nicety on a page of at most 50
notes. The trade is recorded rather than hidden, and it is the first thing to revisit if the
grid ever feels wrong to use. Native CSS masonry (`grid-template-rows: masonry`) would fix it
without the machinery, and is not yet available across browsers.

**Dependencies** —
- `partitionByPin` above — expects: returns every input note in exactly one group.
- `./NoteCard` — `NoteCard`; expects: one note in, one element out, no key of its own.
- `./NoteGrid.module.css` — `stack`, `section`, `legend`, `columns`.

**Used by** — `src/App.tsx`.

**Repeated context** — this is the content region of grid mode as ADR 0003 describes it. The
shell owns the top bar and the primary drawer; this component owns nothing but its own region.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2; CI
publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the same
ignored `graphify-out/` layout locally. Download or generate the graph for this exact commit
before refreshing EXTRACTED relationships; local Graphify is never required to use this
companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `NoteGrid` — defined here; the content region of grid mode (INFERRED)
- `partitionByPin` — defined here; the pinned/unpinned split (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/components/NoteCard.tsx` — renders each note (INFERRED)
- `src/api/types.ts` — supplies the `Note` shape (INFERRED)
- `src/env.d.ts` — types the CSS Module import (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/App.tsx` — renders the grid inside the shell's content region (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- Cards are keyed by `note.id`, never by array index.
- Every note appears in exactly one group; nothing is dropped and nothing is duplicated.
- This module never sorts — the daemon's order is preserved inside each group.
- The "Otras" heading exists only when a pinned group is rendered above it.
- CSS `columns` decouples visual order from DOM order; that is a known, recorded trade.
- All styling resolves through `--kp-*` tokens; no inline styles, no literal colours.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `partitionByPin` function | `// md:fn partitionByPin` |
| 3 | `NoteGrid` component | `// md:fn NoteGrid` |
