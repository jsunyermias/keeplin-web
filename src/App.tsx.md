# `src/App.tsx` — the shared shell and grid mode

Self-contained companion for `src/App.tsx`. It documents **every code block of the source
file, in source order, with its complete code embedded** — a reader with only this file
must be able to understand and modify the module without opening anything else, so
project-wide conventions are deliberately re-explained here (hyper-redundancy is
intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here;
grep it in either direction. Each block section covers, in this fixed order:
**Identification**, **Code**, **What it does**, **Dependencies**, **Used by**,
**Repeated context**.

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
import { createNote, listNotes } from "./api/notes";
import type { Note } from "./api/types";
import styles from "./App.module.css";
import { Composer } from "./components/Composer";
import { NoteGrid } from "./components/NoteGrid";
```

**What it does** — `App.tsx` is the root component and, deliberately, the **only**
component in this scaffolding. It exists to prove one end-to-end path through the layers
this repository establishes — configuration → REST → live change feed → styled render —
rather than to be a finished UI.

**The vertical slice it demonstrates.** On mount it fetches the first page of notes over
REST and opens the daemon's change feed. Every frame on that feed bumps a revision
counter, which re-runs the fetch. Connection status is rendered as a badge.

```
loadDaemonConfig ──> DAEMON ──┬──> listNotes ────────> notes state ──> <ul>
                              └──> openChangeStream ──> revision++ ──┘
                                                   └──> status state ──> badge
```

**Why refetch instead of applying the frame.** The daemon's change feed is lossy by
design: it drops events for a receiver that falls behind (sending `{"type":"resync"}`
instead) and replays nothing that happened while the socket was down. A component that
applied frames as deltas would silently diverge from the daemon after the first drop.
Treating every frame as a pure invalidation signal cannot diverge — the cost is a refetch
per change, which for a single-user local daemon is the right trade. When the UI grows
past a single list, this is the point at which a query cache with per-entity invalidation
belongs; the invalidation semantics are already correct, only the granularity is coarse.

**Why a `useEffect` and not a data library.** Adding a fetching library is a real
architectural decision — a dependency, a cache model, a devtools surface — and it belongs
to an ADR rather than to a scaffolding commit. Two plain effects with explicit
`AbortController` cleanup make the actual requirements legible to whoever writes that ADR.

**Dependencies** —
- `useEffect`, `useState` (from `react`) — mount effects and local state; expects: cleanup
  runs on unmount and before every re-run, which both effects rely on to avoid leaks.
- `ReactElement` (type-only import from `react`) — the return annotation; expects: it is
  React 19's element type, which is why `JSX.Element` (a global that React 19 no longer
  publishes by default) is not used.
- `loadDaemonConfig` (from `./api/config`) — resolves the endpoint, defaulting to the
  serving origin; expects: it throws on a malformed URL, which fails the module load rather
  than producing a silent misroute.
- `ChangeStreamStatus` (type-only) and `openChangeStream` (value, from `./api/events`) —
  the live feed; expects: the returned disposer stops reconnection permanently.
- `listNotes` (from `./api/notes`) — the REST read; expects: it rejects with `DaemonError`
  on any non-2xx and honours the `AbortSignal`.
- `Note` (type-only import from `./api/types`) — the rendered entity.
- `./App.module.css` — scoped class names; expects: the keys read on `styles` exist, since
  a missing one is `undefined` at runtime rather than a compile error.

**Used by** — `src/main.tsx`, which renders it inside `StrictMode`.

**Repeated context** — `verbatimModuleSyntax` is enabled, so type-only imports must be
written `import type`; note that `ChangeStreamStatus` and `openChangeStream` come from the
same module through two separate import statements for that reason.

---

## DAEMON

**Identification** — module-level constant `const DAEMON`; marker `// md:DAEMON`.

**Code** — complete and verbatim:

```tsx
// md:DAEMON
const DAEMON = loadDaemonConfig(import.meta.env, window.location.origin);
```

**What it does** — Resolves the daemon configuration exactly once, at module
initialization, defaulting the base URL to the page's own origin.

**Module scope rather than component scope is a correctness requirement, not an
optimization.** `DAEMON` is a dependency of the change-feed effect, and a fresh object per
render would give that effect a new identity every time, tearing down and reopening the
WebSocket on each render. As a module constant its identity is stable for the process
lifetime, which is what lets the feed effect declare an empty dependency array honestly.

**Why `window.location.origin`.** `keeplin-daemon` sends no CORS headers, so a browser
served from any other origin has every request to it blocked before the daemon is reached.
Defaulting to the serving origin means the application works behind the dev proxy
(`vite.config.ts`) and behind a production reverse proxy without configuration.
`VITE_KEEPLIN_DAEMON_URL` overrides it where something supplies the missing headers.

A consequence worth stating: because `normalizeBaseUrl` throws on a malformed URL, a
misconfigured `VITE_KEEPLIN_DAEMON_URL` throws while this module is being evaluated. The
app fails to start with a precise message instead of rendering an empty list and failing
every request. That is the intended behaviour for a configuration error.

**Dependencies** —
- `loadDaemonConfig` — reads and validates the environment; expects: it throws rather than
  falling back on an invalid URL.
- `import.meta.env` — the build-time environment; expects: the `ImportMetaEnv` shape
  declared in `src/env.d.ts`.
- `window.location.origin` (DOM, global) — the same-origin default; expects: an absolute
  `http:`/`https:` origin, which `normalizeBaseUrl` then accepts. This is the one browser-
  only dependency in the module's initialization path, which is why `loadDaemonConfig`
  takes it as a parameter rather than reading it itself.

**Used by** — both effects in `App`, and the endpoint shown in the header.

**Repeated context** — configuration is build-time, not runtime: changing
`VITE_KEEPLIN_DAEMON_URL` requires a rebuild, because Vite inlines the value as a literal.
The origin default, by contrast, is resolved at load time and follows wherever the bundle
is served from.

---

## VIEWS

**Identification** — module-level constant `const VIEWS`; marker `// md:VIEWS`.

**Code** — complete and verbatim:

```tsx
// md:VIEWS
const VIEWS = [
  "Notas",
  "Destacadas",
  "Cuadernos",
  "Etiquetas",
  "Papelera",
] as const;
```

**What it does** — Names the entries of the primary drawer, in render order.

`as const` makes the array readonly and its members literal types rather than `string`, so a
typo in a comparison is a compile error instead of a silently false branch.

**These are labels, not routes.** There is no router in this repository, so selecting an entry
sets state and nothing else — the URL does not change and the back button does not undo it. That
is a stated cost of ADR 0003 choosing state over routing, not an oversight, and the ADR names a
routing decision as its expected successor.

Only the first entry currently filters anything. The rest render and highlight but do not yet
change what the grid shows; wiring them needs endpoints this repository does not call yet
(`/tags`, the trash view) and a decision about what "Destacadas" means when search is also
active. Shipping them inert and saying so is preferred to shipping four buttons that look
identical but behave differently for reasons the user cannot see.

**Dependencies** — none.

**Used by** — the drawer in `App`, both to render the entries and to seed `view` state.

**Repeated context** — the shell owns the drawer; a view mode owns only its content region. That
split is the substance of ADR 0003 and the reason this constant lives here rather than inside a
mode.

---

## fn describeError

**Identification** — exported function
`export function describeError(error: unknown): string`; marker `// md:fn describeError`.

**Code** — complete and verbatim:

```tsx
// md:fn describeError
export function describeError(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}
```

**What it does** — Turns a caught value into a displayable string. A `catch` binding is
`unknown` under `strict`, and JavaScript permits throwing anything, so a bare
`error.message` neither compiles nor is safe. `Error` instances yield their message —
which for a `DaemonError` is the daemon's own wording, more specific than any status text
the client could synthesize — and everything else is stringified.

Exported rather than private so it can be unit-tested and reused when a second component
needs to render a failure; it is the kind of helper that otherwise gets reimplemented
slightly differently at each call site.

**Dependencies** —
- `Error` (global) — the `instanceof` test; expects: `DaemonError` extends it, which is
  what routes daemon failures down the message branch rather than through `String()`.

**Used by** — the fetch effect in `App`, to fill the error banner.

**Repeated context** — `DaemonError` carries `status` and `url` beyond its message. This
helper deliberately drops them: they belong in a log line, not in a user-facing string.

---

## fn matchesQuery

**Identification** — exported function
`export function matchesQuery(note: Note, query: string): boolean`; marker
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

**What it does** — Decides whether a note survives the search box. An empty or whitespace-only
query matches everything, so clearing the box restores the full list without a separate branch.

**This is client-side filtering over the page already in memory, and that is a real limitation.**
The daemon exposes `/search`, and `src/api/notes.ts` already wraps it. This function searches the
50 notes the first request returned, so a match on note 51 is invisible and the user is told
nothing. It is deliberate for now — it makes the search box responsive with no request per
keystroke and no debounce decision — but it is a placeholder for `/search`, not a design.

Case folding is `toLowerCase` on both sides, which is adequate for Spanish and English and wrong
for locales where case folding is not one-to-one. It also does not strip accents, so `cafe` does
not find `café`. Both are the kind of thing that a real search endpoint gets right and a
substring test does not, which is the second argument for moving to `/search`.

Exported so the predicate can be unit-tested without rendering.

**Dependencies** —
- `../api/types` via `Note` — expects: `title` and `body` are always strings, possibly empty,
  never `null`. A serialized `Option<String>` on either would throw here.

**Used by** — the `useMemo` in `App` that produces the visible list.

**Repeated context** — nothing mechanical connects `src/api/types.ts` to `keeplin-core`, so a
field renamed upstream compiles cleanly here and fails at runtime. This function touching two
fields directly makes it one of the places that would break first.

---

## fn App

**Identification** — exported component `export function App(): ReactElement`; marker
`// md:fn App`.

**Code** — complete and verbatim:

```tsx
// md:fn App
export function App(): ReactElement {
  const [notes, setNotes] = useState<Note[]>([]);
  const [status, setStatus] = useState<ChangeStreamStatus>("connecting");
  const [error, setError] = useState<string | undefined>(undefined);
  const [revision, setRevision] = useState(0);
  const [query, setQuery] = useState("");
  const [view, setView] = useState<string>(VIEWS[0]);

  useEffect(() => {
    const controller = new AbortController();
    listNotes(DAEMON, { page_size: 50 }, controller.signal)
      .then((page) => {
        setNotes(page.items);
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

  const visible = useMemo(
    () => notes.filter((note) => matchesQuery(note, query)),
    [notes, query],
  );

  return (
    <div className={styles.shell}>
      <header className={styles.topbar}>
        <span className={styles.brand}>Keeplin</span>
        <input
          aria-label="Buscar"
          className={styles.search}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Buscar en las notas"
          type="search"
          value={query}
        />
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
            onClick={() => setView(name)}
            type="button"
          >
            {name}
          </button>
        ))}
      </nav>
      <main className={styles.main}>
        <div className={styles.composer}>
          <Composer
            onCreate={(draft) => {
              createNote(DAEMON, draft)
                .then(() => setRevision((current) => current + 1))
                .catch((cause: unknown) => setError(describeError(cause)));
            }}
          />
        </div>
        {error !== undefined && <p className={styles.error}>{error}</p>}
        {visible.length === 0 ? (
          <p className={styles.empty}>Nada que mostrar todavía.</p>
        ) : (
          <NoteGrid notes={visible} />
        )}
      </main>
    </div>
  );
}
```

**What it does** — Owns the shell, the application's state, and the two effects that keep it
in step with the daemon.

State: `notes` (the current page), `status` (feed connection state), `error` (the last failure
message, or `undefined`), `revision` (a monotonic counter that exists only to retrigger the
fetch), `query` (the search box) and `view` (the selected drawer entry).

**The fetch effect**, keyed on `[revision]`. It creates an `AbortController`, calls `listNotes`,
and stores the page's `items`, clearing any previous error. Its cleanup aborts the controller,
which is what prevents a resolved response from calling `setState` on an unmounted component. The
`catch` checks `controller.signal.aborted` first and stays silent when true: an abort is the
expected outcome of unmounting or of the next revision starting, and surfacing it as an error
banner would flash a spurious failure on every change. Only a genuine failure reaches `setError`.

**The change-feed effect**, keyed on `[]` — it opens once and lives for the component's lifetime.
`openChangeStream` returns its disposer, and returning it directly from the effect makes cleanup
exactly right by construction. `onFrame` ignores its argument and increments `revision` through
the functional updater form, so two frames arriving in the same tick both count; reading
`revision` from the closure would lose one and, worse, would force `revision` into the dependency
array and reopen the socket on every change.

Note the asymmetry: **every** frame triggers a refetch, including a `ResyncHint`. That is correct
here rather than lazy — a resync hint means local state is unreliable, and a full refetch is
precisely the required response. `isResyncHint` becomes necessary only once the component applies
frames incrementally.

**The visible list** is a `useMemo` over `notes` and `query`. The memo is not a performance
reflex: without it the filtered array would be a new identity on every render, which is exactly
the kind of prop that makes a future `memo()` on `NoteGrid` useless. It is cheap and it keeps
that door open.

**Creating a note does not optimistically insert it.** `onCreate` calls `createNote` and, on
success, bumps `revision`; the note appears when the refetch returns it. The change feed would
have triggered that refetch anyway, so the bump only removes the round-trip's worth of latency.
The rule this preserves is that the list on screen is always the daemon's, never a client guess —
which matters because the feed is lossy and a guess has no way to be corrected. A failure goes to
the same error line as a failed fetch: the composer is never told, by design.

### The render is the shared shell of ADR 0003

Three fixed regions and one content slot:

- **The top bar** — brand, search box, and a status badge carrying `data-status` so
  `App.module.css` styles the three connection states through attribute selectors rather than
  conditional class names in the component.
- **The primary drawer** — one button per `VIEWS` entry, marked with `aria-current` when
  selected. `aria-current` is the state, and CSS reads it directly; there is no parallel
  `isActive` class that could disagree with what a screen reader is told.
- **The content region** — the composer, the error line when present, and either the empty
  message or `NoteGrid`.

The drawer is a `<nav aria-label="Vistas">` and the content a `<main>`, so the regions are
navigable landmarks rather than anonymous boxes.

**What is deliberately absent.** There is no mode switch, no second drawer and no panes: those
are what ADR 0003 proposes and the maintainer has not yet accepted. What is here is the shared
base plus grid mode, built so the decision can be reviewed against working code rather than in
the abstract — the same route ADR 0001 took.

Below 40rem the drawer is hidden by a media query rather than made collapsible. That is a
placeholder, not a small-screen design: it keeps the layout usable on a narrow window without
inventing a navigation pattern that the panes mode may well contradict.

**Dependencies** —
- `useState`, `useEffect`, `useMemo` (React) — expects: effects run after commit and their
  cleanups run before the next run and on unmount, twice under Strict Mode.
- `listNotes` — expects: resolves to a page whose `items` is a `Note[]`, and rejects with
  `DaemonError` on any non-2xx.
- `createNote` — expects: resolves once the daemon has accepted the note; the caller refetches
  rather than trusting the returned body.
- `openChangeStream` — expects: returns a disposer that is safe to call twice, and reports status
  transitions through `onStatus`.
- `NoteGrid`, `Composer` — expect: they own their own regions and reach for nothing global.

**Used by** — `src/main.tsx`, which renders it into the DOM inside `StrictMode`.

**Repeated context** — the change feed is lossy: frames are invalidation signals, never deltas.
Every request is abortable and an abort is never surfaced as an error. All styling resolves
through `--kp-*` tokens.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally. Download or generate the graph for this exact
commit before refreshing EXTRACTED relationships; local Graphify is never required to use
this companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `App` — defined here; the shell and the root of the render tree (INFERRED)
- `describeError` — defined here; the shared failure-formatting helper (INFERRED)
- `matchesQuery` — defined here; the client-side search predicate (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/api/config.ts` — resolves the daemon endpoint (INFERRED)
- `src/api/notes.ts` — reads the note list and creates notes (INFERRED)
- `src/api/events.ts` — subscribes to the change feed (INFERRED)
- `src/api/types.ts` — supplies the `Note` shape (INFERRED)
- `src/components/NoteGrid.tsx` — the content region of grid mode (INFERRED)
- `src/components/Composer.tsx` — the note-creation affordance (INFERRED)
- `src/env.d.ts` — types `import.meta.env` and the CSS Module import (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/main.tsx` — renders `App` into the DOM (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- `DAEMON` is resolved once at module scope; a per-render config would reopen the socket
  on every render.
- The daemon is same-origin by default, because `keeplin-daemon` sends no CORS headers.
- Change frames are invalidation signals, never deltas to apply.
- Every in-flight request is abortable, and an abort is never surfaced as an error.
- The change-feed effect has an empty dependency array and returns its disposer directly.
- All styling resolves through `App.module.css` and the `--kp-*` tokens; no inline styles
  and no literal colour values.
- Both effects are correct under Strict Mode double-invocation.
- The shell owns the top bar and the primary drawer; a view mode owns only its content
  region. Grid mode is the only mode implemented — ADR 0003 proposes the second.
- Creating a note does not optimistically insert it. The change feed drives the refetch, so
  the list shown is always the daemon's, never a client guess.
- Search filters the page already in memory; it is not `/search` and does not claim to be.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `DAEMON` constant | `// md:DAEMON` |
| 3 | `VIEWS` constant | `// md:VIEWS` |
| 4 | `describeError` function | `// md:fn describeError` |
| 5 | `matchesQuery` function | `// md:fn matchesQuery` |
| 6 | `App` component | `// md:fn App` |
