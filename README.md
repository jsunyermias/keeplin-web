# keeplin-web

Web frontend for [`keeplin-daemon`](https://github.com/jsunyermias/keeplin) — the local,
self-hosted half of the Keeplin notes system.

> **Pre-release scaffolding.** This repository currently establishes structure, tooling and
> the documentation contract. The UI is a single vertical slice — configuration → REST →
> live change feed → styled render — that exists to prove the layers work end to end. It is
> not a usable notes application yet. See [Status](#status).

## What this is, and what it is not

`keeplin-web` is a **control surface for one local daemon**. It speaks the daemon's REST
API and subscribes to its `/ws` change feed.

It deliberately does **not**:

- target [`keeplin-srv`](https://github.com/jsunyermias/keeplin), the multi-user
  Axum/PostgreSQL server — that needs a different authentication model, a sharing model and
  the collaborative editing protocol, and belongs in its own frontend;
- implement `keeplin-core::collab::protocol`. The daemon's `/ws` is a **one-way broadcast**
  of `Change` values; presence and cursors against the local daemon are plain REST.

Reaching for a `keeplin-srv` concept here is a scope error, not a missing feature.

## Requirements

- Node 22 or newer (Vite 7 requires 20.19+/22.12+)
- Python 3.11 or newer, for the documentation tooling — standard library only, nothing to
  install
- A running `keeplin-daemon`

## Quick start

```bash
npm ci
cp .env.example .env.local     # optional: only if your daemon is not on :8080
npm run dev
```

The dev server binds port 5173 with `strictPort`, so it fails rather than silently moving
to another port and showing you a stale second instance.

## The daemon must be same-origin

`keeplin-daemon` sends **no CORS headers** — it has no `CorsLayer` and does not depend on
`tower-http`. A browser served from any other origin therefore has every request to it
blocked before the daemon is ever reached.

This shapes the whole deployment model:

- **Development** — `npm run dev` proxies the daemon's route prefixes through the Vite dev
  server, so the browser only ever talks to `localhost:5173`. Set `KEEPLIN_DAEMON_URL` if
  your daemon listens somewhere other than `http://127.0.0.1:8080`.
- **Production** — serve the contents of `dist/` and the daemon from **one origin**, behind
  a reverse proxy. The application defaults its base URL to whatever origin served it, so
  this needs no configuration.
- **Cross-origin** — possible only if something in front of the daemon adds the CORS
  headers the daemon does not. Adding them to the daemon itself is a change in
  `jsunyermias/keeplin`, and a security-relevant one that would need an ADR there.

## Configuration

In the ordinary case, none of this is needed.

Browser configuration is **build-time**, read from `VITE_`-prefixed variables by
`src/api/config.ts` — the only module that touches `import.meta.env`.

| Variable | Default | Purpose |
|---|---|---|
| `VITE_KEEPLIN_DAEMON_URL` | the serving origin | Override the daemon base URL; `http:`/`https:` only |
| `VITE_KEEPLIN_DAEMON_USERNAME` | unset | HTTP Basic username |
| `VITE_KEEPLIN_DAEMON_PASSWORD` | unset | HTTP Basic password |

One variable is read in Node rather than in the browser, and is therefore **not** inlined
into the bundle:

| Variable | Default | Purpose |
|---|---|---|
| `KEEPLIN_DAEMON_URL` | `http://127.0.0.1:8080` | `npm run dev` proxy target |

Credentials are all-or-nothing: with only one set, no `Authorization` header is sent at
all, matching the daemon's own middleware. An empty value is treated as unset.

> **These values are public.** Vite inlines `VITE_`-prefixed variables into the shipped
> bundle, where anyone who can fetch the JavaScript can read them. They are for a local,
> single-user daemon on a trusted machine. See [`SECURITY.md`](SECURITY.md).

Changing configuration requires a rebuild — the values are literals in the bundle, not
runtime lookups.

## Commands

| Command | What it does |
|---|---|
| `npm run dev` | Dev server with Fast Refresh |
| `npm run build` | Type-check, then bundle to `dist/` |
| `npm run preview` | Serve the built bundle |
| `npm run typecheck` | `tsc --noEmit` |
| `npm test` | Vitest, once |
| `npm run test:watch` | Vitest, watching |
| `npm run format` / `format:check` | Prettier |
| `npm run check:docs` | The documentation contract, repo-wide |
| `npm run check:tooling` | Unit tests for the documentation tooling itself |

`npm run dev`, `npm test` and `vite build` do **not** type-check — esbuild strips types
without checking them. `npm run build` chains `typecheck` first for that reason.

## Layout

```
src/
  api/
    config.ts      endpoint + credentials; the only reader of import.meta.env
    http.ts        the only module that calls fetch
    types.ts       hand-written mirror of keeplin-core's serialized shapes
    notes.ts       note endpoints
    notebooks.ts   notebook endpoints
    events.ts      the /ws change feed, with capped exponential backoff
  styles/
    tokens.css     every colour, space, radius and type step
    global.css     element defaults and resets
  App.tsx          the single component: the vertical slice
  main.tsx         browser entry point
  env.d.ts         ambient declarations for the Vite environment
docs/
  adr/             architecture decision records
  templates/       the companion contract
scripts/           companion verification and context-pack tooling
```

## Architecture in one paragraph

`config.ts` resolves and validates the daemon endpoint once, at module load, defaulting to
the origin that served the page. `http.ts` is
the single HTTP boundary: every request carries the same headers and every non-2xx becomes
a thrown `DaemonError`, so no caller inspects a status code inline. `notes.ts` and
`notebooks.ts` are thin typed wrappers over it — plain functions, not classes, so unused
endpoints tree-shake away. `events.ts` owns the only `WebSocket` and reconnects with capped
exponential backoff. `types.ts` states the wire contract and imports nothing, so no module
can create a cycle through it.

The one behavioural rule worth internalising: **the change feed is lossy by design**. The
daemon drops events for a receiver that falls behind and replays nothing that occurred
while the socket was down. Frames are therefore treated as invalidation signals that
trigger a refetch, never as deltas to apply. Code that applies them incrementally will
silently diverge from the daemon.

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the full picture.

## Documentation contract

Every `.ts` and `.tsx` file has a companion `.md` at the same path plus `.md`
(`src/api/http.ts` → `src/api/http.ts.md`) that embeds each block's code **verbatim** and
explains it. The source itself carries no comments other than `// md:` block markers — all
explanation lives in the companion.

This is enforced, not aspirational: `npm run check:docs` verifies structure and byte-exact
fences and fails CI on any drift. After editing a source file, run
`./scripts/sync-companion-code` to repair fences, then re-read the prose — the tool
synchronizes code, never explanations.

The contract is `docs/templates/source-module.md`; the decision behind it, including the
complete list of differences from the Rust repositories' version, is
[ADR 0001](docs/adr/0001-companion-contract-for-typescript.md).

## Status

**Present:** project structure, build/test/format pipeline, the full API layer for notes and
notebooks, the change-feed client with reconnection, design tokens and global styles, the
documentation contract with its tooling and tests, CI, and the governance documents.

**Absent, and deliberately so** — each is a decision rather than a default, and several
need an ADR first:

- a production deployment recipe: `dist/` and the daemon need one origin, and this
  repository ships no reverse-proxy configuration to achieve it

- routing, and any component beyond `App`
- a note editor, and the client-side handling of `Bookmark`/`NoteLink`
- ESLint (Prettier and `tsc` are configured; a lint config is its own change)
- component tests — Vitest runs under the `node` environment, so `jsdom` and a testing
  library would be needed
- a data-fetching/caching layer; today `App` refetches on every change frame
- endpoints beyond notes and notebooks: tags, resources, search UI, history, sync
- offline support or any client-side persistence

## Contributing

Read [`AGENTS.md`](AGENTS.md) first — it is the canonical contract for humans and agents
alike. [`CONTRIBUTING.md`](CONTRIBUTING.md) covers the pull-request flow.

## License

AGPL-3.0-or-later. See [`LICENSE`](LICENSE).
