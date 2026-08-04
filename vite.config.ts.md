# `vite.config.ts` — build, dev server and test runner configuration

Self-contained companion for `vite.config.ts`. It documents **every code block of the
source file, in source order, with its complete code embedded** — a reader with only this
file must be able to understand and modify the module without opening anything else, so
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

```ts
// md:Overview
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

import { DEFAULT_DAEMON_URL } from "./src/api/config";
```

**What it does** — Configures the three tools that share one pipeline: the production
build, the development server and the Vitest runner. Because it is a `.ts` file it is a
supported source under this repository's companion contract, so it carries markers and is
mechanically verified like any other module — unlike `package.json` or `tsconfig.json`,
which are documented by convention (see `docs/templates/config-file.md`).

**Why `defineConfig` comes from `vitest/config` and not from `vite`.** Vite's own
`defineConfig` types a config object with no `test` key: adding one is a compile error.
`vitest/config` re-exports the same function with the config type widened to include
Vitest's options, which is what allows a single file to configure both. Importing from
`vite` here is the most likely accidental change to this file, and it fails at
`npm run typecheck` rather than silently dropping the test configuration.

**Why this file imports from `src/`.** `DEFAULT_DAEMON_URL` is the daemon's default
address, and it is needed in two places: the browser bundle documents it, and this config
needs it as the dev-proxy target. Importing it keeps one spelling. The import is safe only
because `src/api/config.ts` imports nothing and uses only `URL`, which exists in Node as
well as the browser — adding a browser-only dependency to that module would break this
config at load time.

**Dependencies** —
- `@vitejs/plugin-react` — React Fast Refresh in development and the automatic JSX runtime
  in the build; expects: it pairs with `"jsx": "react-jsx"` in `tsconfig.json`. The two
  must agree — the plugin transforms JSX, and TypeScript only type-checks it.
- `defineConfig` (from `vitest/config`) — identity function that supplies the config type;
  expects: its parameter type includes the `test` field, which is the whole reason for the
  import path.
- `DEFAULT_DAEMON_URL` (from `./src/api/config`) — the default proxy target; expects: an
  absolute `http:`/`https:` URL, and that the module stays free of browser-only globals.

**Used by** — `vite` (dev server, build, preview) and `vitest` (test run), both of which
load this file automatically.

**Repeated context** — this file is type-checked: `tsconfig.json` lists it in `include`
alongside `src`, so a configuration error surfaces in `npm run typecheck` and in CI, not
only when a command is run.

---

## DAEMON_ROUTES

**Identification** — module-level constant `const DAEMON_ROUTES`; marker
`// md:DAEMON_ROUTES`.

**Code** — complete and verbatim:

```ts
// md:DAEMON_ROUTES
const DAEMON_ROUTES =
  "^/(health|ready|metrics|notes|notebooks|tags|contacts|events|todos|profile|resources|search|links|aliases|sync|history|ws)([/?]|$)";
```

**What it does** — The regular expression selecting which request paths the dev server
forwards to the daemon rather than serving from `src/`. Vite treats a proxy key beginning
with `^` as a `RegExp`, so one entry replaces seventeen literal prefixes.

The list mirrors `keeplin-daemon`'s router, whose routes are mounted at the **root** — the
daemon has no `/api` prefix to key on, so the prefixes must be enumerated. A route added to
the daemon and not added here is served by Vite instead, and the symptom is an HTTP 404 or,
worse, the SPA fallback returning `index.html` where JSON was expected.

**The trailing `([/?]|$)` is load-bearing.** Vite matches the key against `req.url`, which
**includes the query string**: the application's first request is `/notes?page_size=50`.
An anchor of `(/|$)` alone does not match that — the character after `notes` is `?` — so
the request falls through to the static server. During bootstrap this reproduced exactly:
`curl` returned 200 because Vite's SPA fallback served `index.html` to a request accepting
`*/*`, while the browser, which sends `Accept: application/json`, got a 404 and an empty
note list. The alternation admits a sub-path, a query string, or the bare prefix.

**Dependencies** — none.

**Used by** — the `server.proxy` key in the exported config.

**Repeated context** — this is a **development-only** mechanism. `vite preview` and a
production deployment do not proxy: there, the built assets and the daemon must be served
from one origin by something else, because `keeplin-daemon` sends no CORS headers.

---

## config

**Identification** — default export
`export default defineConfig({ … })`; marker `// md:config`.

**Code** — complete and verbatim:

```ts
// md:config
export default defineConfig({
  plugins: [react()],
  build: {
    outDir: "dist",
    sourcemap: true,
    target: "es2022",
  },
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      [DAEMON_ROUTES]: {
        target: process.env.KEEPLIN_DAEMON_URL ?? DEFAULT_DAEMON_URL,
        ws: true,
      },
    },
  },
  test: {
    environment: "node",
    include: ["src/**/*.test.ts", "src/**/*.test.tsx"],
    reporters: ["default"],
  },
});
```

**What it does** — One configuration object with four sections.

**`plugins`** — React support, as described above.

**`build`** — output to `dist/` (the directory `.gitignore`, `.prettierignore` and
`.graphifyignore` all exclude, and the one CI publishes). `sourcemap: true` is on for
production because this is a self-hosted application whose users report bugs against the
build they run; a stack trace into minified output is not actionable, and the maps are
separate files that a browser fetches only when devtools are open. `target: "es2022"`
matches `tsconfig.json`'s `target`, so the type checker and the bundler agree on which
syntax may be emitted untranspiled — a mismatch would let TypeScript accept syntax the
bundler then downlevels or vice versa.

**`server`** — port 5173 with `strictPort: true`, plus the daemon proxy. The strict flag is
load-bearing: without it Vite silently moves to the next free port when 5173 is taken, and
the developer ends up looking at a second, stale instance while editing the first. Failing
to start is the more honest outcome.

The proxy is what makes development work at all. `keeplin-daemon` sends no CORS headers, so
a browser on `:5173` cannot call `:8080` directly — every request is blocked before it
reaches the daemon. Forwarding the daemon's routes through the dev server makes them
same-origin, which is also why `App.tsx` defaults its base URL to `window.location.origin`.
`ws: true` extends the same treatment to the `/ws` change feed, whose upgrade request would
otherwise be served as a static path.

The target is `KEEPLIN_DAEMON_URL` when set, falling back to `DEFAULT_DAEMON_URL`. Note the
missing `VITE_` prefix: this variable is read by the config in **Node**, at dev-server
startup, and is never inlined into the bundle — so unlike the `VITE_` variables it is not
public. A developer whose daemon listens elsewhere sets it and changes nothing else.

**`test`** — Vitest. `environment: "node"` rather than `jsdom` because every unit under
test is deliberately DOM-free: `config.ts`, `http.ts` and `events.ts` use only `URL`,
`fetch`, `Headers`, `Response`, `TextEncoder` and `WebSocket`, all of which Node provides.
Avoiding `jsdom` keeps a heavy dependency out of the tree and keeps test startup fast.
Adding a component test would require changing this line to `jsdom` and adding
`@testing-library/react` — a real decision, not a default. The `include` globs cover
`.test.ts` and `.test.tsx` under `src` only, so nothing in `scripts/` or `dist/` is
collected; the Python tooling tests run separately under `npm run check:tooling`.

**Dependencies** —
- `defineConfig` — supplies the config type; expects: it returns its argument unchanged, so
  the exported value is exactly this object.
- `react()` — the plugin instance; expects: default options are correct for a standard
  React 19 project with the automatic JSX runtime.

**Used by** — `vite`, `vite build`, `vite preview` and `vitest`.

**Repeated context** — `dist/` is generated output. It is never committed, never linted and
never part of the Graphify corpus; all three ignore files state this independently.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally. Download or generate the graph for this exact
commit before refreshing EXTRACTED relationships; local Graphify is never required to use
this companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- none — the module exports only a configuration object, referenced by tooling rather than
  by source (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/api/config.ts` — supplies `DEFAULT_DAEMON_URL`, the default proxy target (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- none — Vite and Vitest load this file by convention, not by import (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- `defineConfig` is imported from `vitest/config`, never from `vite`; the `test` section
  does not type-check otherwise.
- `build.target` and `tsconfig.json`'s `compilerOptions.target` name the same ECMAScript
  version.
- The dev server fails rather than silently changing port.
- Tests run under the `node` environment: no unit under test may depend on the DOM.
- The proxy key must tolerate a query string; `(/|$)` alone silently misroutes `/notes?…`.
- `DAEMON_ROUTES` mirrors `keeplin-daemon`'s root-mounted routes; a route added there and
  not here is served by Vite instead of the daemon.
- The proxy is development-only; production requires one origin for assets and daemon.
- Test globs cover `src` only; `scripts/` tooling is tested by `npm run check:tooling`.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `DAEMON_ROUTES` constant | `// md:DAEMON_ROUTES` |
| 3 | default-exported config object | `// md:config` |
