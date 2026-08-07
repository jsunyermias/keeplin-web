# `src/components/AppShell.tsx` — the chrome both modes share

Self-contained companion for `src/components/AppShell.tsx`. It documents **every code block of
the source file, in source order, with its complete code embedded** — a reader with only this
file must be able to understand and modify the module without opening anything else, so
project-wide conventions are deliberately re-explained here (hyper-redundancy is intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here; grep it
in either direction. Each block section covers, in this fixed order: **Identification**,
**Code**, **What it does**, **Dependencies**, **Used by**, **Repeated context**.

This is the "one base" of
[ADR 0003](../../docs/adr/0003-dual-mode-shell-and-pane-layout.md). The decision it implements is
short and worth holding in mind while reading: **the shell owns the top bar and the primary
drawer; a mode owns its content region and whether a secondary drawer exists, and owns nothing
else.** Two independent screens that happened to look similar would drift, and every later
feature would have to be built twice.

---

## Overview

**Identification** — file-level block: the imports. Marker `// md:Overview`.

**Code** — complete and verbatim:

```tsx
// md:Overview
import type { ReactElement, ReactNode } from "react";

import type { ChangeStreamStatus } from "../api/events";
import type { ViewMode } from "../layout/layout";
import styles from "./AppShell.module.css";
```

**What it does** — brings in the two React types, the connection status it displays, the mode
union it switches between, and the scoped class names.

**Every import except the stylesheet is type-only, and that is the shape of the decision.** The
shell has no state, no effect, no data fetch and no knowledge of notes. It cannot import
`NoteCard`, `PaneBoard` or anything that renders content, because it does not choose content —
it receives it. If a future change adds a value import from a component here, the seam ADR 0003
draws has been crossed.

**Dependencies** —
- `react` — `ReactElement` (its own return) and `ReactNode` (what it accepts as content).
- `../api/events` — `ChangeStreamStatus`; expects: a small string union rendered verbatim.
- `../layout/layout` — `ViewMode`; expects: the same union the persisted layout stores.
- `./AppShell.module.css` — the scoped class names.

**Used by** — every block below.

**Repeated context** — the CSS Module import is typed by `src/env.d.ts`. Vite hashes the class
names, so `.shell` here cannot collide with `.shell` in another module.

---

## VIEWS

**Identification** — exported constant `VIEWS`. Marker `// md:VIEWS`.

**Code** — complete and verbatim:

```tsx
// md:VIEWS
export const VIEWS = [
  "Notas",
  "Destacadas",
  "Cuadernos",
  "Etiquetas",
  "Papelera",
] as const;
```

**What it does** — the entries of the primary drawer, in order.

`as const` makes this a readonly tuple of literal types rather than `string[]`. That is what lets
`src/App.tsx` write `useState<string>(VIEWS[0])` without a non-null assertion: on a tuple,
`VIEWS[0]` is the literal `"Notas"` and `noUncheckedIndexedAccess` does not widen it to
`string | undefined`.

**Four of these five do nothing, and that is stated rather than hidden.** Only `Notas` reflects
what is rendered; `Destacadas`, `Cuadernos`, `Etiquetas` and `Papelera` highlight when clicked and
filter nothing. Shipping them inert and saying so was preferred to shipping four buttons that
look identical and behave differently for reasons the user cannot see. The daemon has the
endpoints — `src/api/notes.ts` wraps starred and search, `src/api/notebooks.ts` wraps notebooks —
so this is unfinished work, not a missing capability.

**Dependencies** — none.

**Used by** — `AppShell` below, and `src/App.tsx` for the initial view.

**Repeated context** — the drawer is identical in both modes. It belongs to the shell, never to a
mode.

---

## MODES

**Identification** — exported constant `MODES`. Marker `// md:MODES`.

**Code** — complete and verbatim:

```tsx
// md:MODES
export const MODES: { id: ViewMode; label: string }[] = [
  { id: "grid", label: "Cuadrícula" },
  { id: "panes", label: "Paneles" },
];
```

**What it does** — pairs each mode with the word shown on its button.

**The annotation is the mechanism, not decoration.** Typing the array as `{ id: ViewMode; … }[]`
means adding a third member to the `ViewMode` union does *not* fail here — but changing a mode's
name, or misspelling one, does. The complementary guarantee lives in `layout.ts`: `isViewMode`
must gain the new literal or a stored layout naming it falls back to the default. Neither
mechanism alone covers adding a mode; both are named so a reader knows to check the pair.

Labels are separate from identifiers because the identifier is persisted to `localStorage` and the
label is prose. Storing `"Cuadrícula"` would make a future rename a data migration.

**Dependencies** — `ViewMode` from `../layout/layout`.

**Used by** — `AppShell` below.

**Repeated context** — mode is state, not a route. There are no deep links and the back button
does not undo a switch; ADR 0003 names both costs and names a routing ADR as the expected
successor.

---

## fn AppShell

**Identification** — exported component `AppShell({ … })`. Marker `// md:fn AppShell`.

**Code** — complete and verbatim:

```tsx
// md:fn AppShell
export function AppShell({
  mode,
  onModeChange,
  query,
  onQueryChange,
  status,
  view,
  onViewChange,
  secondary,
  children,
}: {
  mode: ViewMode;
  onModeChange: (mode: ViewMode) => void;
  query: string;
  onQueryChange: (query: string) => void;
  status: ChangeStreamStatus;
  view: string;
  onViewChange: (view: string) => void;
  secondary?: ReactNode | undefined;
  children: ReactNode;
}): ReactElement {
  return (
    <div
      className={styles.shell}
      data-secondary={secondary !== undefined || undefined}
    >
      <header className={styles.topbar}>
        <span className={styles.brand}>Keeplin</span>
        <input
          aria-label="Buscar"
          className={styles.search}
          onChange={(event) => onQueryChange(event.target.value)}
          placeholder="Buscar en las notas"
          type="search"
          value={query}
        />
        <div aria-label="Modo de vista" className={styles.modes} role="group">
          {MODES.map((entry) => (
            <button
              aria-pressed={entry.id === mode}
              className={styles.mode}
              key={entry.id}
              onClick={() => onModeChange(entry.id)}
              type="button"
            >
              {entry.label}
            </button>
          ))}
        </div>
        <span className={styles.status} data-status={status}>
          {status}
        </span>
      </header>
      <nav aria-label="Vistas" className={styles.rail}>
        {VIEWS.map((name) => (
          <button
            aria-current={name === view || undefined}
            className={styles.railItem}
            key={name}
            onClick={() => onViewChange(name)}
            type="button"
          >
            {name}
          </button>
        ))}
      </nav>
      {secondary !== undefined && (
        <aside aria-label="Navegación secundaria" className={styles.aside}>
          {secondary}
        </aside>
      )}
      <main className={styles.main}>{children}</main>
    </div>
  );
}
```

**What it does** — renders the three fixed regions and the one slot: top bar, primary drawer,
optional secondary drawer, and whatever content the caller passes as `children`.

**It is entirely controlled and holds no state.** Every value it shows arrives as a prop and every
interaction leaves as a callback. That is what makes the same component serve both modes without
knowing which one is active beyond styling the pressed button — and it is what keeps the
persisted layout in one place, `src/App.tsx`, rather than split between a component and a store.

### The two attribute idioms, and why they are not the same

`data-secondary={secondary !== undefined || undefined}` and
`aria-current={name === view || undefined}` share an idiom worth knowing: **React omits an
attribute whose value is `undefined`, but renders `"false"` for `false`.** Both `[data-secondary]`
in CSS and `aria-current` in assistive technology key on the *presence* of the attribute, so the
literal string `"false"` would mean "yes". Passing `undefined` removes it.

`aria-pressed={entry.id === mode}` deliberately does **not** use that idiom. A toggle button must
expose `aria-pressed="false"` when it is off — that is how a screen reader announces "not
pressed" rather than "not a toggle at all". The three attributes look alike and only two of them
want the same treatment.

### Why the secondary drawer is conditional and not merely hidden

`{secondary !== undefined && …}` removes the `<aside>` from the DOM in grid mode, and
`data-secondary` switches the grid template from two columns to three. Hiding it with CSS would
leave a landmark region announced to screen readers and a tab stop to walk past, in a mode where
it does not exist. The absence is real.

**What the shell deliberately does not do.** It does not know what search *searches*: it reports
keystrokes and `src/App.tsx` decides. Today that decision is a filter over the 50 notes already
in memory, so a match on note 51 is invisible and the user is told nothing — a placeholder, not a
design, and one the daemon's `/search` endpoint already has the capability to fix.

**Dependencies** —
- `MODES`, `VIEWS` above.
- `./AppShell.module.css` — `shell`, `topbar`, `brand`, `search`, `modes`, `mode`, `status`,
  `rail`, `railItem`, `aside`, `main`.
- the callbacks — supplied by the caller; expects: they may fail, and this component is not told.

**Used by** — `src/App.tsx`, which is the only caller and owns all the state.

**Repeated context** — all styling resolves through `--kp-*` tokens: no inline styles, no literal
colours. Below 60rem the secondary drawer is hidden and below 40rem the primary drawer is too —
placeholders that keep the layout usable without inventing a mobile navigation pattern the panes
mode may contradict.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2; CI
publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the same
ignored `graphify-out/` layout locally. Download or generate the graph for this exact commit
before refreshing EXTRACTED relationships; local Graphify is never required to use this
companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `AppShell` — defined here; the chrome every mode is rendered inside (INFERRED)
- `VIEWS` — defined here; the primary drawer's entries (INFERRED)
- `MODES` — defined here; the mode switch's entries (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/layout/layout.ts` — supplies `ViewMode` (INFERRED)
- `src/api/events.ts` — supplies `ChangeStreamStatus` (INFERRED)
- `src/env.d.ts` — types the CSS Module import (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/App.tsx` — renders it and supplies every prop (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- The shell owns the top bar and the primary drawer; a mode never renders either.
- The shell holds no state and performs no data access; every value is a prop.
- The shell imports nothing that renders content — no component value imports.
- `data-secondary` and `aria-current` are absent rather than `"false"`; `aria-pressed` is not.
- The secondary drawer is absent from the DOM in grid mode, not hidden with CSS.
- All styling resolves through `--kp-*` tokens; no inline styles, no literal colours.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `VIEWS` constant | `// md:VIEWS` |
| 3 | `MODES` constant | `// md:MODES` |
| 4 | `AppShell` component | `// md:fn AppShell` |
