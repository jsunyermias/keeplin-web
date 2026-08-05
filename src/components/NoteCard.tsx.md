# `src/components/NoteCard.tsx` — one note as a card

Self-contained companion for `src/components/NoteCard.tsx`. It documents **every code block of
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
import styles from "./NoteCard.module.css";
```

**What it does** — brings in the return type, the wire shape this component renders, and the
scoped class names. Nothing else: the card neither fetches nor mutates.

**Dependencies** —
- `react` — `ReactElement`; expects: the component returns exactly one element, never `null`.
- `../api/types` — `Note`; expects: the serialized shape of `keeplin-core`'s note, with
  `is_pinned` and `is_starred` in `snake_case` as `serde` emits them.
- `./NoteCard.module.css` — the scoped class names; expects: Vite hashes them, so `.card` here
  cannot collide with `.card` in another module.

**Used by** — every block below.

**Repeated context** — the import of a CSS Module is typed by `src/env.d.ts`. Without that
declaration TypeScript would reject `styles` as an untyped module.

---

## fn formatUpdated

**Identification** — exported function `formatUpdated(iso: string): string`. Marker
`// md:fn formatUpdated`.

**Code** — complete and verbatim:

```tsx
// md:fn formatUpdated
export function formatUpdated(iso: string): string {
  const parsed = new Date(iso);
  return Number.isNaN(parsed.getTime())
    ? iso
    : parsed.toLocaleDateString(undefined, { day: "2-digit", month: "short" });
}
```

**What it does** — renders an RFC 3339 timestamp as a short day-and-month label.

Two decisions worth knowing. It **falls back to the raw string** when the input does not parse:
a card showing `2026-08-05T09:00:00Z` is ugly, and a card showing `Invalid Date` is a bug report
from a user who cannot tell you what they saw. The wire type says `Timestamp`, but nothing
mechanical connects `src/api/types.ts` to `keeplin-core`, so a malformed value is reachable.

It passes `undefined` as the locale, which means **the browser's locale, not a fixed one**. The
consequence is that the rendered date differs between users, so it must never be compared,
sorted or parsed back — `updated_at` is the value for that, and it is kept intact on the
`dateTime` attribute.

**Dependencies** — none beyond the platform `Date` and `Number.isNaN`.

**Used by** — `NoteCard` below. Exported so it can be unit-tested without rendering.

**Repeated context** — timestamps arrive as strings, never as `Date`. The mapping rule is fixed
in `src/api/types.ts.md`: `DateTime<Utc>` → `string`.

---

## fn NoteCard

**Identification** — exported component `NoteCard({ note }: { note: Note }): ReactElement`.
Marker `// md:fn NoteCard`.

**Code** — complete and verbatim:

```tsx
// md:fn NoteCard
export function NoteCard({ note }: { note: Note }): ReactElement {
  return (
    <article className={styles.card} data-pinned={note.is_pinned || undefined}>
      {note.title !== "" && <h3 className={styles.title}>{note.title}</h3>}
      {note.body !== "" && <p className={styles.body}>{note.body}</p>}
      <footer className={styles.meta}>
        <time dateTime={note.updated_at}>{formatUpdated(note.updated_at)}</time>
        {note.is_starred && <span className={styles.flag}>destacada</span>}
      </footer>
    </article>
  );
}
```

**What it does** — renders one note as a card: optional title, optional body, and a metadata
footer carrying the date and a star flag.

`data-pinned={note.is_pinned || undefined}` is the idiom that matters. React omits an attribute
whose value is `undefined` but renders `data-pinned="false"` for `false` — and
`[data-pinned]` in CSS matches the *presence* of the attribute, so the literal string `"false"`
would style an unpinned card as pinned. Passing `undefined` removes it.

Title and body are each rendered only when non-empty. A note with a title and no body is a
legitimate state in Keeplin, and an empty `<p>` would still occupy its line-height and leave a
gap the reader cannot explain.

The card is a `<article>` with a `<footer>`, not a pile of `<div>`s: a screen reader announces it
as a self-contained item, which is what a card is.

**Dependencies** —
- `../api/types` — `Note`; expects: `title` and `body` are always present as strings (possibly
  empty), never `null`. A serialized `Option<String>` would break this and is a wire-type change.
- `./NoteCard.module.css` — `card`, `title`, `body`, `meta`, `flag`.
- `formatUpdated` above — expects: never throws, always returns a string.

**Used by** — `src/components/NoteGrid.tsx`.

**Repeated context** — all styling resolves through `NoteCard.module.css` and the `--kp-*`
tokens: no inline styles, no literal colour values. The card has no shadow and no tonal fill by
deliberate choice — see ADR 0003 on why the Keep *structure* is adopted and the Material
*surface* is not.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2; CI
publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the same
ignored `graphify-out/` layout locally. Download or generate the graph for this exact commit
before refreshing EXTRACTED relationships; local Graphify is never required to use this
companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `NoteCard` — defined here; the leaf of the grid's render tree (INFERRED)
- `formatUpdated` — defined here; the only date formatting in the application (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/api/types.ts` — supplies the `Note` shape (INFERRED)
- `src/env.d.ts` — types the CSS Module import (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/components/NoteGrid.tsx` — renders one per note (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- `data-pinned` is set to `undefined`, never `false`, so the attribute is absent when unpinned.
- `formatUpdated` never throws and never returns `Invalid Date`.
- The machine-readable timestamp stays on `dateTime`; the rendered label is locale-dependent and
  must not be parsed back.
- Empty title and empty body render nothing rather than an empty element.
- All styling resolves through `--kp-*` tokens; no inline styles, no literal colours.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `formatUpdated` function | `// md:fn formatUpdated` |
| 3 | `NoteCard` component | `// md:fn NoteCard` |
