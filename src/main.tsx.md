# `src/main.tsx` — the browser entry point

Self-contained companion for `src/main.tsx`. It documents **every code block of the source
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
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./App";
import "./styles/tokens.css";
import "./styles/global.css";
```

**What it does** — The module `index.html` loads through
`<script type="module" src="/src/main.tsx">`, and therefore the root of the whole module
graph: Vite starts here when it builds, so anything not reachable from this file is not in
the bundle.

It does exactly two things — pull the stylesheets into the graph, and mount `App` — and
holds no application logic, so there is one obvious place to look for "what happens at
startup".

**Import order is meaningful here.** The two CSS imports are side-effect-only: nothing is
read from them, and their sole purpose is to make Vite include the files and emit them
into `dist/assets/`. `tokens.css` precedes `global.css` because `global.css` consumes the
`--kp-*` custom properties `tokens.css` defines. CSS custom properties resolve at use time
rather than at parse time, so the cascade would in fact tolerate the reverse order — the
ordering is stated to document the dependency, and reversing it would misinform the next
reader.

**Dependencies** —
- `StrictMode` (from `react`) — development-only double-invocation of effects and renders;
  expects: it is a no-op in a production build, so it costs nothing at runtime.
- `createRoot` (from `react-dom/client`) — React 19's concurrent root API; expects: it
  attaches to an existing element and does not create one.
- `App` (from `./App`) — the root component.
- `./styles/tokens.css`, `./styles/global.css` — design tokens and element defaults, typed
  by the `declare module "*.css"` shorthand in `src/env.d.ts`.

**Used by** — `index.html`, as the module entry; Vite, as the build's root.

**Repeated context** — `verbatimModuleSyntax` is enabled. Every import here is a value
import, so none carries the `type` modifier.

---

## bootstrap

**Identification** — module-level statement group: the mount sequence. Marker
`// md:bootstrap`. Under RULE 5 these statements are one inseparable block — the null
check exists only to guard the `createRoot` call, and splitting them would document a
single operation as two.

**Code** — complete and verbatim:

```tsx
// md:bootstrap
const container = document.getElementById("root");
if (container === null) {
  throw new Error("index.html is missing the #root mount point");
}
createRoot(container).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
```

**What it does** — Finds `#root`, refuses to continue without it, and renders `App` inside
`StrictMode`.

**Why the explicit null check.** `getElementById` returns `HTMLElement | null`, and the
common scaffold writes `document.getElementById("root")!` to silence it. The non-null
assertion would turn a missing mount point into React's opaque "Target container is not a
DOM element", thrown from inside the library. The explicit check names the actual fault —
`index.html` lost its `#root` div — at the place it can be diagnosed. It also means no
`!` assertion is needed, which matters because the assertion operator is the kind of local
convenience that spreads.

The comparison is `=== null` rather than a falsy test: `getElementById` returns either an
element or `null`, never `undefined` or `""`, so the strict form says exactly what is being
tested.

**Why `StrictMode`.** It double-invokes effects and renders in development to surface
missing cleanup. That is precisely the class of bug this application is exposed to: `App`
opens a WebSocket and issues abortable fetches. The change stream's `stopped` latch and the
fetch effect's `AbortController` are both written to survive it, and Strict Mode is what
exercises those paths on every development page load rather than only in production.

**Dependencies** —
- `document.getElementById` (DOM, global) — locates the mount point; expects: it returns
  `null` (not a throw) when the element is absent, which is what the check tests.
- `createRoot` (from `react-dom/client`) — creates the React root; expects: it accepts a
  non-null `Element` and that `render` is safe to call once immediately after.
- `StrictMode`, `App` — the rendered tree.
- `Error` (global) — the startup failure; expects: an uncaught throw here aborts module
  evaluation, leaving a blank page with a precise console message rather than a
  half-mounted app.

**Used by** — nothing: this is a top-level side effect, the end of the call chain.

**Repeated context** — the element id `root` appears in exactly two places, `index.html`
and this file, with no mechanical link between them. Renaming it in one is a runtime
failure, not a compile error — which is the reason this block throws a message that names
`index.html` explicitly.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally. Download or generate the graph for this exact
commit before refreshing EXTRACTED relationships; local Graphify is never required to use
this companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- none — the module exports nothing; it is a leaf entry point (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/App.tsx` — the root component (INFERRED)
- `src/env.d.ts` — types the side-effect CSS imports (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- none — `index.html` references it as a script source, not as a module import (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- This is the module graph's root: unreachable code is unbundled code.
- A missing `#root` element throws a message naming `index.html`; no non-null assertion.
- `tokens.css` is imported before `global.css`.
- `App` is always rendered inside `StrictMode`.
- The file holds no application logic beyond mounting.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | mount sequence | `// md:bootstrap` |
