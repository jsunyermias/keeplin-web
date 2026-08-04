# `src/App.tsx` — the application shell and the first vertical slice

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
import { useEffect, useState } from "react";
import type { ReactElement } from "react";

import { loadDaemonConfig } from "./api/config";
import type { ChangeStreamStatus } from "./api/events";
import { openChangeStream } from "./api/events";
import { listNotes } from "./api/notes";
import type { Note } from "./api/types";
import styles from "./App.module.css";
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

  return (
    <div className={styles.shell}>
      <header className={styles.header}>
        <h1 className={styles.title}>Keeplin</h1>
        <p className={styles.endpoint}>{DAEMON.baseUrl}</p>
        <span className={styles.status} data-status={status}>
          {status}
        </span>
      </header>
      <main className={styles.main}>
        {error !== undefined && <p className={styles.error}>{error}</p>}
        <ul className={styles.notes}>
          {notes.map((note) => (
            <li className={styles.note} key={note.id}>
              <span className={styles.noteTitle}>{note.title}</span>
              <time className={styles.noteDate} dateTime={note.updated_at}>
                {note.updated_at}
              </time>
            </li>
          ))}
        </ul>
      </main>
    </div>
  );
}
```

**What it does** — Holds four pieces of state and runs two effects.

State: `notes` (the current page), `status` (feed connection state), `error` (the last
failure message, or `undefined`), and `revision` (a monotonic counter that exists only to
retrigger the fetch).

**The fetch effect**, keyed on `[revision]`. It creates an `AbortController`, calls
`listNotes`, and stores the page's `items`, clearing any previous error. Its cleanup
aborts the controller, which is what prevents a resolved response from calling `setState`
on an unmounted component. The `catch` checks `controller.signal.aborted` first and stays
silent when true: an abort is the expected outcome of unmounting or of the next revision
starting, and surfacing it as an error banner would flash a spurious failure on every
change. Only a genuine failure reaches `setError`.

**The change-feed effect**, keyed on `[]` — it opens once and lives for the component's
lifetime. `openChangeStream` returns its disposer, and returning it directly from the
effect makes cleanup exactly right by construction. `onFrame` ignores its argument and
increments `revision` through the functional updater form, so two frames arriving in the
same tick both count; reading `revision` from the closure would lose one and, worse, would
force `revision` into the dependency array and reopen the socket on every change.

Note the asymmetry: **every** frame triggers a refetch, including a `ResyncHint`. That is
correct here rather than lazy — a resync hint means local state is unreliable, and a full
refetch is precisely the required response. `isResyncHint` becomes necessary only once the
component applies frames incrementally.

**Render.** A header with the title, the configured endpoint and a status badge carrying
`data-status`, so `App.module.css` styles the three states through attribute selectors
rather than through conditional class names in the component. Then the error banner, when
present, and the note list. Each `<li>` is keyed by `note.id` — the daemon's stable
identifier, never the array index, so React's reconciliation survives reordering.
`updated_at` is rendered inside a `<time dateTime={…}>`: the raw RFC 3339 string is not a
friendly display format, but the element carries the machine-readable value correctly and
is the right place for formatting to be added later.

**Dependencies** —
- `useState` — the four state cells; expects: the functional updater form
  (`setRevision((current) => current + 1)`) sees the latest value, which is what makes the
  empty dependency array on the feed effect correct.
- `useEffect` — mount and revision effects; expects: the returned function runs on unmount
  and before each re-run, which both cleanups rely on.
- `listNotes` (from `./api/notes`) — the REST read; expects: it honours the `AbortSignal`
  and rejects with `DaemonError` on any non-2xx.
- `openChangeStream` (from `./api/events`) — the live feed; expects: the returned disposer
  permanently stops reconnection, which is what makes it safe to return as effect cleanup
  under Strict Mode's double-invocation.
- `describeError` — failure formatting; expects: it is total and never throws.
- `DAEMON` — the endpoint; expects: a stable module-level identity, so the feed effect is
  not torn down on re-render.
- `styles` (from `./App.module.css`) — scoped class names; expects: each key read exists,
  since a typo yields `undefined` and an unstyled element rather than an error.
- `AbortController` (WHATWG, global) — cancellation; expects: `signal.aborted` is `true`
  inside the rejection handler after `abort()`, which is what suppresses the spurious
  error.

**Used by** — `src/main.tsx`.

**Repeated context** — React 18+ Strict Mode mounts effects twice in development. Both
effects are written to survive it: the fetch aborts and refetches, and the change stream's
`stopped` latch guarantees the first disposer stops its socket for good rather than letting
it reconnect behind the second.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally. Download or generate the graph for this exact
commit before refreshing EXTRACTED relationships; local Graphify is never required to use
this companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `App` — defined here; the single component and the root of the render tree (INFERRED)
- `describeError` — defined here; the shared failure-formatting helper (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/api/config.ts` — resolves the daemon endpoint (INFERRED)
- `src/api/notes.ts` — reads the note list (INFERRED)
- `src/api/events.ts` — subscribes to the change feed (INFERRED)
- `src/api/types.ts` — supplies the `Note` shape (INFERRED)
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
- List items are keyed by `note.id`, never by array index.
- All styling resolves through `App.module.css` and the `--kp-*` tokens; no inline styles
  and no literal colour values.
- Both effects are correct under Strict Mode double-invocation.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `DAEMON` constant | `// md:DAEMON` |
| 3 | `describeError` function | `// md:fn describeError` |
| 4 | `App` component | `// md:fn App` |
