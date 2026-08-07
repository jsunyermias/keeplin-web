# `src/App.tsx` — the composition root: state, data, and which mode is showing

Self-contained companion for `src/App.tsx`. It documents **every code block of the source file,
in source order, with its complete code embedded** — a reader with only this file must be able to
understand and modify the module without opening anything else, so project-wide conventions are
deliberately re-explained here (hyper-redundancy is intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here; grep it
in either direction. Each block section covers, in this fixed order: **Identification**,
**Code**, **What it does**, **Dependencies**, **Used by**, **Repeated context**.

**What this file is, in one sentence.** Under
[ADR 0003](../docs/adr/0003-dual-mode-shell-and-pane-layout.md) the shell owns the chrome and a
mode owns its content region; **`App.tsx` is the only thing that owns state**. Every fetch, every
piece of state and every decision about which mode is showing is here, and every component below
is controlled.

```
loadDaemonConfig ──> DAEMON ──┬──> listNotes ─────────> notes ─────┬──> visible ──> NoteGrid | NoteTree
                              ├──> listNotebooks ─────> notebooks ─┘
                              └──> openChangeStream ──> revision++ ─┘
                                                    └──> status ──> AppShell badge

readLayout(localStorage) ──> layout ──> mode ──> AppShell content slot
                                     └──> panes ──> resolvePanes(notes) ──> PaneBoard
                        layout changes ──> writeLayout(localStorage)
```

---

## Overview

**Identification** — file-level block: the imports. Marker `// md:Overview`.

**Code** — complete and verbatim:

```tsx
// md:Overview
import { useEffect, useMemo, useState } from "react";
import type { ReactElement } from "react";

import { loadDaemonConfig } from "./api/config";
import type { ChangeStreamStatus } from "./api/events";
import { openChangeStream } from "./api/events";
import { listNotebooks } from "./api/notebooks";
import { createNote, listNotes } from "./api/notes";
import type { Note, Notebook, Uuid } from "./api/types";
import type { LayoutStorage } from "./layout/layout";
import {
  nextPaneIndex,
  readLayout,
  resolvePanes,
  withNoteInPane,
  withPaneCount,
  writeLayout,
} from "./layout/layout";
import styles from "./App.module.css";
import { AppShell, VIEWS } from "./components/AppShell";
import { Composer } from "./components/Composer";
import { NoteGrid } from "./components/NoteGrid";
import { NoteTree } from "./components/NoteTree";
import { PaneBoard } from "./components/PaneBoard";
```

**What it does** — brings in React's three hooks, the API surface this screen uses, the layout
module, and every component either mode renders.

**The import list is the architecture diagram.** Nothing below `App` imports from `./api/`, and
nothing below it imports from `./layout/` except for the `MAX_PANES` constant and the `ViewMode`
type. Data access and persistence are concentrated here on purpose: a component that fetched its
own data would be untestable without a network and would make the change-feed invalidation below
incomplete.

Both modes' components are imported unconditionally, so both are in the bundle whichever mode the
user is in. Code-splitting a mode is possible and is not done: the whole application is 200 kB,
and a lazy boundary would add a loading state to a mode switch that is currently instant.

**Dependencies** —
- `react` — `useEffect`, `useMemo`, `useState`; expects: cleanup runs on unmount and before every
  re-run, which both data effects rely on to avoid leaks.
- `./api/config`, `./api/events`, `./api/notes`, `./api/notebooks` — the daemon surface.
- `./layout/layout` — the persistence and pane rules; expects: every function is pure and none
  touches the DOM.
- `./components/*` — the shell and both modes' content.

**Used by** — every block below.

**Repeated context** — the CSS Module import is typed by `src/env.d.ts`. Types and values are
imported in separate statements because `verbatimModuleSyntax` makes the distinction
load-bearing.

---

## DAEMON

**Identification** — module-level constant `DAEMON`. Marker `// md:DAEMON`.

**Code** — complete and verbatim:

```tsx
// md:DAEMON
const DAEMON = loadDaemonConfig(import.meta.env, window.location.origin);
```

**What it does** — resolves the daemon's endpoint and credentials once, at module load.

It is module-level rather than in state because the configuration cannot change while the page is
open: `import.meta.env` is substituted at build time and the origin is fixed. Recomputing it per
render would suggest otherwise.

**This line is why `App.tsx` cannot be imported in a test.** `window.location.origin` is read at
module scope, and the Vitest environment is `node`. That is the reason `describeError` and
`matchesQuery` below are exported and still have no tests, and it is stated rather than left to be
discovered: covering them needs a DOM environment, which is a tooling decision for the maintainer.
Moving the constant inside `App` would make the module importable — and would also mean every
mount re-reads configuration that cannot change. The trade is recorded, not hidden.

**The daemon must be same-origin.** `keeplin-daemon` sends no CORS headers, so a browser on
another origin has every request blocked. Development goes through the Vite proxy; production
requires the built assets and the daemon behind one origin.

**Dependencies** — `loadDaemonConfig` from `./api/config`; expects: it is the only module that
reads `import.meta.env`.

**Used by** — every call into the daemon in `App` below.

**Repeated context** — no secret, credential or internal hostname may be introduced into a
`VITE_` variable: everything prefixed `VITE_` is baked into the client bundle and is readable by
anyone who loads the page.

---

## fn browserStorage

**Identification** — exported function `browserStorage(): LayoutStorage | undefined`. Marker
`// md:fn browserStorage`.

**Code** — complete and verbatim:

```tsx
// md:fn browserStorage
export function browserStorage(): LayoutStorage | undefined {
  try {
    return window.localStorage;
  } catch {
    return undefined;
  }
}
```

**What it does** — hands back `localStorage` when the browser has one, and `undefined` when it
does not.

**The `try` wraps a property access, and that is not paranoia.** Reading `window.localStorage`
*itself* throws — not `getItem`, the property — in browsers where storage is disabled by policy
or by a privacy setting. A version without this guard would throw during the first render, before
anything is on screen, and the application would show a blank page because a *preference* could
not be read.

It lives here rather than in `layout.ts` deliberately: `layout.ts` is pure and DOM-free, which is
what makes every rule it enforces unit-testable under the `node` environment. This function is the
one adapter between that purity and the browser, it is three lines, and it is the seam.

`layout.ts` guards the *use* of storage separately — `readLayout` and `writeLayout` both catch
around their calls — because a storage object that exists can still throw on quota or in private
mode. Two guards, two different failures.

**Dependencies** — `LayoutStorage` from `./layout/layout`; expects: `window.localStorage`
satisfies it structurally, so nothing adapts.

**Used by** — `App` below, on read and on every write.

**Repeated context** — it is exported for symmetry with the other helpers here, not because
anything imports it. Like them, it cannot be tested without a DOM.

---

## fn describeError

**Identification** — exported function `describeError(error: unknown): string`. Marker
`// md:fn describeError`.

**Code** — complete and verbatim:

```tsx
// md:fn describeError
export function describeError(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}
```

**What it does** — turns anything thrown into a string that can be rendered.

The parameter is `unknown` because that is what a `catch` gives you, and because a rejected
promise can carry any value at all — a string, a `DOMException`, `undefined`. `String(error)` is
the fallback that cannot itself throw.

It returns the `message` alone, not the stack: this string goes on screen, and a stack trace in
the user interface is noise for the user and a leak of build paths for everyone else.

**Dependencies** — none beyond the platform.

**Used by** — both `catch` handlers in `App`. Exported so it *can* be unit-tested; it is not,
because importing this module needs a DOM. See `DAEMON` above.

**Repeated context** — `DaemonError` from `./api/http` extends `Error`, so a non-2xx response
takes the first branch and the daemon's own message reaches the screen intact.

---

## fn matchesQuery

**Identification** — exported function `matchesQuery(note: Note, query: string): boolean`. Marker
`// md:fn matchesQuery`.

**Code** — complete and verbatim:

```tsx
// md:fn matchesQuery
export function matchesQuery(note: Note, query: string): boolean {
  const needle = query.trim().toLowerCase();
  return (
    needle === "" ||
    note.title.toLowerCase().includes(needle) ||
    note.body.toLowerCase().includes(needle)
  );
}
```

**What it does** — decides whether one note matches the search box, case-insensitively, over title
and body.

An empty or whitespace-only query matches everything, which is what makes the search box's initial
state show the full list rather than nothing.

**This is a placeholder and the honest statement of its limit is: it searches the 50 notes already
in memory.** The daemon has a `/search` endpoint and `src/api/notes.ts` already wraps it. A match
on note 51 is invisible and the user is told nothing — no "showing 50 of N", no hint that the
result set is bounded. That is the worst property of the current behaviour and the reason to
replace it, not the case-folding.

`toLowerCase` is not locale-aware and does not fold accents, so `cafe` does not match `café`. For
a Spanish-language notes application that is a real limitation; fixing it properly means
`Intl.Collator` or normalization, and it is not worth building on top of a filter that is going to
be replaced by the daemon's search.

**Dependencies** — `Note` from `./api/types`; expects: `title` and `body` are always strings,
possibly empty, never `null`.

**Used by** — `App`'s `visible` memo, which feeds both the grid **and** the tree.

**Repeated context** — the same filtered list goes to both, so typing in the top bar narrows the
secondary drawer as well as the content region. That is what a search sitting above both should
do.

---

## fn App

**Identification** — exported component `App(): ReactElement`. Marker `// md:fn App`.

**Code** — complete and verbatim:

```tsx
// md:fn App
export function App(): ReactElement {
  const [notes, setNotes] = useState<Note[]>([]);
  const [notebooks, setNotebooks] = useState<Notebook[]>([]);
  const [status, setStatus] = useState<ChangeStreamStatus>("connecting");
  const [error, setError] = useState<string | undefined>(undefined);
  const [revision, setRevision] = useState(0);
  const [query, setQuery] = useState("");
  const [view, setView] = useState<string>(VIEWS[0]);
  const [layout, setLayout] = useState(() => readLayout(browserStorage()));

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      listNotes(DAEMON, { page_size: 50 }, controller.signal),
      listNotebooks(DAEMON, {}, controller.signal),
    ])
      .then(([page, shelf]) => {
        setNotes(page.items);
        setNotebooks(shelf.items);
        setError(undefined);
      })
      .catch((cause: unknown) => {
        if (!controller.signal.aborted) {
          setError(describeError(cause));
        }
      });
    return () => {
      controller.abort();
    };
  }, [revision]);

  useEffect(() => {
    return openChangeStream(DAEMON, {
      onFrame: () => {
        setRevision((current) => current + 1);
      },
      onStatus: setStatus,
    });
  }, []);

  useEffect(() => {
    writeLayout(browserStorage(), layout);
  }, [layout]);

  const visible = useMemo(
    () => notes.filter((note) => matchesQuery(note, query)),
    [notes, query],
  );
  const panes = useMemo(() => resolvePanes(layout, notes), [layout, notes]);
  const occupied = layout.panes.filter((id): id is Uuid => id !== null);

  return (
    <AppShell
      mode={layout.mode}
      onModeChange={(mode) => setLayout((current) => ({ ...current, mode }))}
      onQueryChange={setQuery}
      onViewChange={setView}
      query={query}
      secondary={
        layout.mode === "panes" ? (
          <NoteTree
            notebooks={notebooks}
            notes={visible}
            onOpen={(id) =>
              setLayout((current) =>
                withNoteInPane(current, nextPaneIndex(current), id),
              )
            }
            open={occupied}
          />
        ) : undefined
      }
      status={status}
      view={view}
    >
      {error !== undefined && <p className={styles.error}>{error}</p>}
      {layout.mode === "grid" ? (
        <>
          <div className={styles.composer}>
            <Composer
              onCreate={(draft) => {
                createNote(DAEMON, draft)
                  .then(() => setRevision((current) => current + 1))
                  .catch((cause: unknown) => setError(describeError(cause)));
              }}
            />
          </div>
          {visible.length === 0 ? (
            <p className={styles.empty}>Nada que mostrar todavía.</p>
          ) : (
            <NoteGrid notes={visible} />
          )}
        </>
      ) : (
        <PaneBoard
          onClearPane={(position) =>
            setLayout((current) => withNoteInPane(current, position, null))
          }
          onPaneCount={(count) =>
            setLayout((current) => withPaneCount(current, count))
          }
          panes={panes}
        />
      )}
    </AppShell>
  );
}
```

**What it does** — holds every piece of state, runs the three effects, and renders the shell with
whichever mode's content region is active.

### The layout is read once and written on every change

`useState(() => readLayout(browserStorage()))` uses the **lazy initializer form**. Passing
`readLayout(...)` directly would call it on every render and throw the result away on all but the
first — a wasted `localStorage` read per keystroke in the search box.

The third effect is the mirror: keyed on `layout`, it persists whatever the state now is. No
action handler remembers to save, because none of them can forget. The cost is a write on every
mode switch and pane change, which is a few dozen bytes.

**A rejected write is silent by design.** `writeLayout` swallows quota and private-mode failures;
`layout.test.ts` asserts that. The reasoning is in `layout.ts.md` and worth repeating: a user
whose arrangement does not survive a reload has lost a convenience, and a user shown an error
banner because a *preference* could not be cached has lost confidence in the application.

### Why refetch instead of applying the frame

The daemon's change feed is lossy by design: it drops events for a receiver that falls behind
(sending `{"type":"resync"}` instead) and replays nothing that happened while the socket was down.
A component that applied frames as deltas would silently diverge after the first drop. Treating
every frame as a pure **invalidation signal** cannot diverge — the cost is a refetch per change,
which for a single-user local daemon is the right trade.

The two lists are fetched together in one `Promise.all` sharing one `AbortController`, so a change
frame cannot leave the tree describing a shelf the notes no longer belong to. **The cost is
stated: either request failing loses both.** A partial render — notes with an empty tree — was
judged worse than one error line, because an empty secondary drawer looks like "you have no
notebooks" rather than "the shelf could not be loaded".

`if (!controller.signal.aborted)` guards the error path so an aborted request — Strict Mode's
double-invocation, or a change frame arriving mid-flight — does not paint an `AbortError` on
screen.

### Why a `useEffect` and not a data library

Adding a fetching library is a real architectural decision — a dependency, a cache model, a
devtools surface — and belongs to an ADR rather than to a feature commit. Three plain effects with
explicit cleanup make the actual requirements legible to whoever writes that ADR. This is the
point at which a query cache with per-entity invalidation would belong: the invalidation semantics
are already correct, only the granularity is coarse.

### Every state update is a functional update

`setRevision((current) => current + 1)` and every `setLayout((current) => …)` take the previous
value rather than closing over the rendered one. In a change-feed application the handler that
fires may have been created several renders ago, and `setLayout(withNoteInPane(layout, …))` would
apply an edit to a stale layout — silently losing whichever change landed in between.

`withNoteInPane` returns the *same object* for an out-of-range index, which lets React skip the
re-render entirely. `layout.test.ts` asserts that identity with `toBe` for exactly this reason.

### The mode decides two things, in two places

`layout.mode` selects the `secondary` prop (a tree, or `undefined`) and the content region (grid,
or board). Passing `undefined` rather than `false` or `null` matters: `AppShell` tests
`secondary !== undefined` to decide whether the `<aside>` exists in the DOM at all, and a `false`
would be a defined value.

`occupied` narrows `(Uuid | null)[]` to `Uuid[]` with the predicate `(id): id is Uuid`. It is not
memoized — it is a filter over at most three elements, and a `useMemo` would cost more than it
saves.

**What is deliberately absent.** No router: mode and view are state, so there are no deep links
and the back button does not undo a mode switch. ADR 0003 names both costs and names a routing ADR
as the expected successor, at which point `localStorage` becomes a fallback for the last-used
arrangement rather than the source of truth.

Four of the five drawer entries are inert — they highlight and filter nothing. The composer
appears in grid mode only, so a note cannot be created from panes mode. Panes are read-only; see
`NotePane.tsx.md` on why an editor is a decision rather than a `<textarea>`.

**Dependencies** —
- every import above.
- `AppShell` — expects: it holds no state and renders whatever it is given.
- `NoteTree` — expects: it reports a chosen identifier and opens nothing itself.
- `PaneBoard` — expects: its disabled controls are a courtesy, and `withPaneCount` is the
  enforcement.

**Used by** — `src/main.tsx`, which mounts it.

**Repeated context** — all styling resolves through `--kp-*` tokens: no inline styles, no literal
colour values.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2; CI
publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the same
ignored `graphify-out/` layout locally. Download or generate the graph for this exact commit
before refreshing EXTRACTED relationships; local Graphify is never required to use this
companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `App` — defined here; the composition root and the only owner of state (INFERRED)
- `matchesQuery` — defined here; the in-memory search filter (INFERRED)
- `describeError` — defined here; the only error-to-string conversion in the UI (INFERRED)
- `browserStorage` — defined here; the single adapter between `layout.ts` and the browser
  (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/api/config.ts`, `src/api/events.ts`, `src/api/notes.ts`, `src/api/notebooks.ts` — the
  daemon surface (INFERRED)
- `src/layout/layout.ts` — persistence and pane rules (INFERRED)
- `src/components/AppShell.tsx` — the chrome (INFERRED)
- `src/components/NoteGrid.tsx`, `src/components/Composer.tsx` — grid mode (INFERRED)
- `src/components/NoteTree.tsx`, `src/components/PaneBoard.tsx` — panes mode (INFERRED)
- `src/env.d.ts` — types the CSS Module import (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/main.tsx` — mounts `App` (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- This is the only module that holds state or calls the daemon; every component below is
  controlled.
- Change frames are invalidation signals, never deltas.
- Every state update is a functional update; nothing closes over a rendered value.
- The layout is read once, lazily, and written on every change by an effect — never by a handler.
- `secondary` is `undefined`, never `false` or `null`, when the mode has no second drawer.
- The daemon must be same-origin; no `VITE_` variable may carry a secret or an internal hostname.
- All styling resolves through `--kp-*` tokens; no inline styles, no literal colours.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `DAEMON` constant | `// md:DAEMON` |
| 3 | `browserStorage` function | `// md:fn browserStorage` |
| 4 | `describeError` function | `// md:fn describeError` |
| 5 | `matchesQuery` function | `// md:fn matchesQuery` |
| 6 | `App` component | `// md:fn App` |
