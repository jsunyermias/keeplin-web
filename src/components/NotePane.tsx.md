# `src/components/NotePane.tsx` — one pane, holding one note or nothing

Self-contained companion for `src/components/NotePane.tsx`. It documents **every code block of
the source file, in source order, with its complete code embedded** — a reader with only this
file must be able to understand and modify the module without opening anything else, so
project-wide conventions are deliberately re-explained here (hyper-redundancy is intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here; grep it
in either direction. Each block section covers, in this fixed order: **Identification**,
**Code**, **What it does**, **Dependencies**, **Used by**, **Repeated context**.

[ADR 0003](../../docs/adr/0003-dual-mode-shell-and-pane-layout.md) defines a pane in one
sentence: *a pane holds one note, or nothing.* This file is that sentence.

---

## Read this before adding an editor

The ADR calls them "editing panes" and says the mode is *made for writing*. **This component
renders a note read-only, and says so on the pane itself.**

That is a deliberate stop, not an oversight. ADR 0003 decides the *layout* — where panes live,
how many there may be, how the arrangement is persisted. It does not decide how a note is edited,
and editing is not a small addition here: the change feed refetches the whole list on every
frame, so a pane holding an in-flight edit can be overwritten by a refetch that lands first. The
daemon models `vv` and `last_writer` precisely because concurrent writes are expected. Debounce,
conflict handling and unsaved-state semantics are a decision, and `CHANGELOG.md` lists a note
editor under "not yet present" for that reason.

Shipping a viewer that admits it is a viewer was preferred to shipping a textarea that silently
loses a paragraph.

---

## Overview

**Identification** — file-level block: the imports. Marker `// md:Overview`.

**Code** — complete and verbatim:

```tsx
// md:Overview
import type { ReactElement } from "react";

import type { Note } from "../api/types";
import { formatUpdated } from "./NoteCard";
import styles from "./NotePane.module.css";
```

**What it does** — brings in the return type, the wire shape, the shared date formatter and the
scoped class names.

**`formatUpdated` is imported from `NoteCard` rather than copied.** Both a card and a pane show
the same field in the same short form, and two implementations would drift — one gaining the
unparseable-timestamp fallback the other lacks. The import creates a real coupling between two
sibling components, which is the price; the alternative is two date formats in one application.
If a third consumer appears, that is the moment to move it into a module of its own.

**Dependencies** —
- `react` — `ReactElement`; expects: this returns exactly one element on both branches.
- `../api/types` — `Note`.
- `./NoteCard` — `formatUpdated`; expects: never throws, never returns `Invalid Date`.
- `./NotePane.module.css` — the scoped class names.

**Used by** — the block below.

**Repeated context** — the CSS Module import is typed by `src/env.d.ts`.

---

## fn NotePane

**Identification** — exported component `NotePane({ note, position, onClear })`. Marker
`// md:fn NotePane`.

**Code** — complete and verbatim:

```tsx
// md:fn NotePane
export function NotePane({
  note,
  position,
  onClear,
}: {
  note: Note | null;
  position: number;
  onClear: () => void;
}): ReactElement {
  if (note === null) {
    return (
      <section
        aria-label={`Panel ${position + 1}`}
        className={styles.pane}
        data-empty
      >
        <p className={styles.placeholder}>
          Panel vacío. Abre una nota desde el árbol.
        </p>
      </section>
    );
  }
  return (
    <section aria-label={`Panel ${position + 1}`} className={styles.pane}>
      <header className={styles.head}>
        <h2 className={styles.title}>
          {note.title === "" ? "Sin título" : note.title}
        </h2>
        <button
          aria-label={`Vaciar panel ${position + 1}`}
          className={styles.clear}
          onClick={onClear}
          type="button"
        >
          ×
        </button>
      </header>
      <div className={styles.body}>{note.body}</div>
      <footer className={styles.meta}>
        <time dateTime={note.updated_at}>{formatUpdated(note.updated_at)}</time>
        <span className={styles.readonly}>solo lectura</span>
      </footer>
    </section>
  );
}
```

**What it does** — renders a pane: either a placeholder, or the note's title, body and metadata
with a control to empty it.

**An empty pane still renders a full-height `<section>`.** It is a slot the user asked for, so it
occupies its column and says what it is waiting for. Collapsing it would make "quitar panel" and
"clear this pane" look like the same action, and they are not — one changes the arrangement, the
other changes the contents.

`data-empty` is a bare attribute with no value. The stylesheet's `[data-empty]` matches on
presence and switches the border to dashed, which is the only visual difference between "no note
here" and "a note with nothing in it".

**`position` is zero-based and every label adds one.** The prop indexes the layout array; the
label is prose for a human. `aria-label={`Panel ${position + 1}`}` and
``aria-label={`Vaciar panel ${position + 1}`}`` are what distinguish three otherwise identical
regions and three otherwise identical `×` buttons in a screen reader's landmark list. Without
them, "button, ×" three times in a row is unusable.

The `×` is a character, not an icon font or an SVG. It needs no asset, scales with the type, and
its accessible name comes from the `aria-label` rather than from the glyph.

**The body is a `<div>` with `white-space: pre-wrap`, not a `<p>` and not parsed markup.** Note
bodies contain newlines — a shopping list, a recipe — and collapsing them would be wrong. Nothing
here interprets Markdown: the daemon stores text, this renders text. Rendering markup would mean
choosing a parser and a sanitizer, which is a new operational dependency and its own decision.

**An untitled note gets a placeholder title, while `NoteCard` renders no title at all.** The
difference is deliberate and worth stating because the two components sit beside each other: a
card is a small object whose body carries it, so an absent title costs nothing; a pane has a
header bar with a clear button in it, and an empty heading beside a lone `×` reads as broken.

`solo lectura` is on the pane rather than only in this document, because the person who needs to
know is the one trying to type.

**Dependencies** —
- `formatUpdated` from `./NoteCard`.
- `./NotePane.module.css` — `pane`, `placeholder`, `head`, `title`, `clear`, `body`, `meta`,
  `readonly`.
- `onClear` — supplied by the caller; expects: it empties *this* pane, and this component is not
  told the outcome.

**Used by** — `src/components/PaneBoard.tsx`.

**Repeated context** — all styling resolves through `--kp-*` tokens: no inline styles, no literal
colours. The pane is separated from the page by a border, never by a shadow — see ADR 0003 on why
the Keep structure is adopted and the Material surface is not.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2; CI
publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the same
ignored `graphify-out/` layout locally. Download or generate the graph for this exact commit
before refreshing EXTRACTED relationships; local Graphify is never required to use this
companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `NotePane` — defined here; the leaf of the panes mode's render tree (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/components/NoteCard.tsx` — supplies `formatUpdated` (INFERRED)
- `src/api/types.ts` — supplies the `Note` shape (INFERRED)
- `src/env.d.ts` — types the CSS Module import (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/components/PaneBoard.tsx` — renders one per pane (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- A pane holds one note or nothing; `null` renders a placeholder, never an absent element.
- Every pane and every clear button carries a position-bearing accessible name.
- `position` is zero-based; every user-facing label adds one.
- The body preserves newlines and is never interpreted as markup.
- The pane is read-only, and the pane itself says so.
- All styling resolves through `--kp-*` tokens; no inline styles, no literal colours.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `NotePane` component | `// md:fn NotePane` |
