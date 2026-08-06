# `src/components/PaneBoard.tsx` — the content region of panes mode

Self-contained companion for `src/components/PaneBoard.tsx`. It documents **every code block of
the source file, in source order, with its complete code embedded** — a reader with only this
file must be able to understand and modify the module without opening anything else, so
project-wide conventions are deliberately re-explained here (hyper-redundancy is intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here; grep it
in either direction. Each block section covers, in this fixed order: **Identification**,
**Code**, **What it does**, **Dependencies**, **Used by**, **Repeated context**.

This is to panes mode what `NoteGrid` is to grid mode: the content region, and nothing else. The
shell owns the top bar and the drawers; see
[ADR 0003](../../docs/adr/0003-dual-mode-shell-and-pane-layout.md).

---

## Overview

**Identification** — file-level block: the imports. Marker `// md:Overview`.

**Code** — complete and verbatim:

```tsx
// md:Overview
import type { ReactElement } from "react";

import type { Note } from "../api/types";
import { MAX_PANES } from "../layout/layout";
import { NotePane } from "./NotePane";
import styles from "./PaneBoard.module.css";
```

**What it does** — brings in the return type, the wire shape, the pane bound, the leaf component
and the scoped class names.

**`MAX_PANES` is imported, not repeated.** The same constant bounds three different things: what
may be read from storage (`parseLayout`), what may be constructed at runtime (`withPaneCount`) and
what this toolbar offers. A literal `3` here would be a fourth place to update and the one nobody
would think to check — the buttons would keep offering a fourth pane that the layout module
silently refused.

**Dependencies** —
- `react` — `ReactElement`.
- `../api/types` — `Note`.
- `../layout/layout` — `MAX_PANES`; expects: it is the same bound the layout enforces.
- `./NotePane` — `NotePane`; expects: one pane in, one element out, no key of its own.
- `./PaneBoard.module.css` — the scoped class names.

**Used by** — the block below.

**Repeated context** — the CSS Module import is typed by `src/env.d.ts`.

---

## fn PaneBoard

**Identification** — exported component `PaneBoard({ panes, onPaneCount, onClearPane })`. Marker
`// md:fn PaneBoard`.

**Code** — complete and verbatim:

```tsx
// md:fn PaneBoard
export function PaneBoard({
  panes,
  onPaneCount,
  onClearPane,
}: {
  panes: (Note | null)[];
  onPaneCount: (count: number) => void;
  onClearPane: (position: number) => void;
}): ReactElement {
  return (
    <div className={styles.board}>
      <div className={styles.toolbar}>
        <span className={styles.tally}>
          {panes.length} de {MAX_PANES}
        </span>
        <button
          className={styles.control}
          disabled={panes.length <= 1}
          onClick={() => onPaneCount(panes.length - 1)}
          type="button"
        >
          Quitar panel
        </button>
        <button
          className={styles.control}
          disabled={panes.length >= MAX_PANES}
          onClick={() => onPaneCount(panes.length + 1)}
          type="button"
        >
          Añadir panel
        </button>
      </div>
      <div className={styles.panes}>
        {panes.map((note, position) => (
          <NotePane
            key={position}
            note={note}
            onClear={() => onClearPane(position)}
            position={position}
          />
        ))}
      </div>
    </div>
  );
}
```

**What it does** — renders a toolbar that adds and removes panes, and the panes themselves in a
horizontal row.

### `key={position}` is an index key, and this is the one place that is correct

`NoteGrid.tsx.md` states the opposite rule — *cards are keyed by `note.id`, never by array index*
— and that rule is right there and wrong here. The difference is what the key identifies.

In the grid, a card **is** a note: the list is re-fetched on every change frame, positions shift
constantly, and an index key would make React reuse a component across two different notes,
carrying a focused input or a scroll position onto the wrong one.

In this board, a pane **is** a position. Pane 2 is pane 2 whatever note is in it; that is exactly
what the persisted layout stores. Keying by note identifier would be the bug: emptying pane 1
would change the keys of nothing and remounting would depend on content, and two panes showing
the *same note* — a legitimate arrangement, deliberately not prevented — would collide on
duplicate keys.

**The takeaway is not "index keys are fine here", it is that the key must name whatever the
element is.** In a positional container that is the position.

### The toolbar

`disabled` on both controls is derived from `panes.length` and `MAX_PANES` rather than tracked, so
there is no second copy of the bound to fall out of step. **The disabling is a courtesy, not the
enforcement** — `withPaneCount` clamps regardless, which is what makes a stale render or a
programmatic call harmless. Two mechanisms, and the honest ordering is that the layout module is
the one that matters.

`{panes.length} de {MAX_PANES}` shows the bound rather than only the current count, so a user who
finds "Añadir panel" greyed out can see why without guessing.

**What this deliberately does not do.** Panes cannot be reordered, resized or split vertically.
Horizontal-only, at most three, is ADR 0003's decision — a tree layout is where a docking library
stops being avoidable, and that would be a new operational dependency with its own ADR. Three is
also, stated plainly, a guess: bounded, documented, and cheap to revisit, but made without usage
data on a project with one user.

**Dependencies** —
- `MAX_PANES` from `../layout/layout`.
- `./NotePane` — `NotePane`.
- `./PaneBoard.module.css` — `board`, `toolbar`, `tally`, `control`, `panes`.
- `onPaneCount`, `onClearPane` — supplied by the caller; expects: they update the persisted
  layout, and this component holds no state of its own.

**Used by** — `src/App.tsx`, as the content region when the mode is `panes`.

**Repeated context** — `panes` arrives already resolved by `resolvePanes`, so a `null` entry may
mean either an empty slot or a note that no longer exists. This component cannot tell them apart
and does not try; both render the same placeholder.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2; CI
publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the same
ignored `graphify-out/` layout locally. Download or generate the graph for this exact commit
before refreshing EXTRACTED relationships; local Graphify is never required to use this
companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `PaneBoard` — defined here; the content region of panes mode (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/components/NotePane.tsx` — renders each pane (INFERRED)
- `src/layout/layout.ts` — supplies `MAX_PANES` (INFERRED)
- `src/api/types.ts` — supplies the `Note` shape (INFERRED)
- `src/env.d.ts` — types the CSS Module import (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/App.tsx` — renders it inside the shell's content region (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- Panes are keyed by position, because a pane *is* a position — not by note identifier.
- `MAX_PANES` is imported, never repeated as a literal.
- Disabled controls are a courtesy; `withPaneCount` is the enforcement.
- This component holds no state; every change leaves through a callback.
- Panes are horizontal only and cannot be reordered or resized.
- All styling resolves through `--kp-*` tokens; no inline styles, no literal colours.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `PaneBoard` component | `// md:fn PaneBoard` |
