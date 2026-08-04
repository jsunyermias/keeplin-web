# Architecture

How `keeplin-web` is put together, and why. This document is part of the Graphify corpus
(`.graphifyignore` retains it), so it is written to be read on its own.

## Position in the Keeplin system

```
┌──────────────┐   REST + /ws    ┌────────────────┐
│ keeplin-web  │ ───────────────>│ keeplin-daemon │
│  (this repo) │<─────────────── │   (local)      │
└──────────────┘   Change frames └────────┬───────┘
                                          │ depends on
                                          v
                                   ┌──────────────┐
                                   │ keeplin-core │  ← owns every wire type
                                   └──────────────┘
                                          ^
                                          │ pinned revision
                                   ┌──────────────┐
                                   │ keeplin-srv  │  ← NOT a target of this repo
                                   └──────────────┘
```

`keeplin-web` is a control surface for **one local daemon**. It is not a client for
`keeplin-srv`: that server has a different authentication model, a sharing model and the
collaborative editing protocol, and needs its own frontend.

`keeplin-core` owns every shared type. This repository mirrors those shapes in TypeScript
and never originates a change to one.

## The same-origin constraint

`keeplin-daemon` sends **no CORS headers**: it has no `CorsLayer` and does not depend on
`tower-http`. A browser served from any other origin therefore has every request to the
daemon blocked by the browser itself, `fetch` rejecting before the daemon is reached.

That single fact determines the deployment model:

```
development                          production
┌──────────────┐                     ┌──────────────────────────┐
│ browser :5173│                     │ browser                  │
└──────┬───────┘                     └───────────┬──────────────┘
       │ same-origin                             │ same-origin
┌──────┴───────┐                     ┌───────────┴──────────────┐
│ vite dev srv │                     │ reverse proxy            │
│  server.proxy│                     ├────────────┬─────────────┤
└──────┬───────┘                     │ dist/      │ daemon      │
       │                             └────────────┴─────────────┘
┌──────┴───────┐
│ daemon :8080 │
└──────────────┘
```

`loadDaemonConfig` therefore defaults its base URL to the **origin that served the page**
rather than to a fixed address, so neither arrangement needs configuration.
`VITE_KEEPLIN_DAEMON_URL` overrides it for the case where something in front of the daemon
supplies the missing headers.

In development, `vite.config.ts` proxies the daemon's route prefixes — enumerated in
`DAEMON_ROUTES`, because the daemon mounts its routes at the root and offers no `/api`
prefix to key on — with `ws: true` so the `/ws` upgrade is forwarded too.

One trap is worth recording, because it cost a debugging cycle during bootstrap: Vite
matches a proxy key against `req.url`, **including the query string**. A pattern anchored
with `(/|$)` does not match `/notes?page_size=50`, and the request falls through to the
static server. `curl` reports 200 for it — Vite's SPA fallback serves `index.html` to a
request accepting `*/*` — while the browser, which sends `Accept: application/json`, gets a
404 and an empty list. The pattern must admit `?`.

Adding CORS to the daemon would remove the constraint, but that is a change in
`jsunyermias/keeplin` and a security-relevant one: it would need an ADR there, not here.

## Layers

```
                    ┌──────────────────────────────┐
  render            │  App.tsx  +  *.module.css    │
                    └──────────────┬───────────────┘
                                   │
                    ┌──────────────┴───────────────┐
  endpoints         │   notes.ts    notebooks.ts   │
                    └──────────────┬───────────────┘
                                   │
       ┌───────────────────────────┼───────────────────────────┐
       │                           │                           │
┌──────┴──────┐            ┌───────┴───────┐          ┌────────┴────────┐
│  http.ts    │            │   events.ts   │          │    types.ts     │
│ only fetch  │            │ only WebSocket│          │ imports nothing │
└──────┬──────┘            └───────┬───────┘          └─────────────────┘
       │                           │
       └───────────┬───────────────┘
                   │
            ┌──────┴──────┐
            │  config.ts  │  only reader of import.meta.env
            └─────────────┘
```

Each boundary is singular on purpose:

- **`config.ts`** is the only module that reads `import.meta.env`, so the configuration
  surface is one file wide. It defaults the base URL to the serving origin, validates it,
  and throws at module load on a bad one — a misconfiguration fails at startup with a
  precise message rather than as a stream of failed requests.
- **`http.ts`** is the only module that calls `fetch`. Every request therefore carries the
  same headers, and every non-2xx becomes the same thrown error.
- **`events.ts`** is the only module that constructs a `WebSocket`.
- **`types.ts`** imports nothing, which is what lets every other module depend on it
  without any possibility of a cycle.

## The error model

`http.ts` throws `DaemonError` for every non-2xx response, carrying the status, the URL and
the daemon's own message. A resolved promise from any API function means the daemon
returned success — there is no result object a caller can forget to check.

The distinction that matters: **a `DaemonError` means the daemon answered and said no.** A
network failure, a DNS failure or an `AbortSignal` firing rejects with `fetch`'s own
`TypeError`/`AbortError` instead, deliberately unwrapped. "The daemon is unreachable" and
"the daemon refused" are different conditions and the UI shows different things for each.

Error messages come from the daemon where possible. `keeplin-daemon` renders every
`ApiError` as `{"error": "…"}`, but not every failure reaches that renderer — `GET /search`
answers `503` with the bare text `search unavailable` when no index is configured. So
`readErrorMessage` tries the JSON envelope, then falls back to raw text, then to
`statusText`.

## The change feed, and why it is lossy

`GET /ws` is a one-way broadcast: the daemon writes serialized `Change` values, the client
reads, and anything the client sends is ignored.

Two facts make it lossy, and both come from the daemon's implementation:

1. The broadcast channel **drops** events for a receiver that falls behind, sending
   `{"type":"resync"}` instead.
2. Nothing that happens while the socket is down is replayed.

Therefore: **frames are invalidation signals, not deltas.** `App` bumps a revision counter
on every frame and refetches. A component that applied frames incrementally would diverge
from the daemon silently, with no error anywhere — which is why this is stated as an
invariant in `AGENTS.md` rather than left as a coding preference.

`events.ts` reconnects with capped exponential backoff (1s doubling to 30s), resetting the
delay **on open** rather than on close, so a connection that succeeds and immediately drops
still backs off across repeated failures.

Known limitation: a browser `WebSocket` constructor takes no headers, so HTTP Basic
credentials cannot be attached to the handshake. Against an authenticated daemon the socket
connects only if the browser replays a cached credential for the origin. Recorded in
`SECURITY.md`.

## The wire contract

`src/api/types.ts` is a **hand-written** mirror of `keeplin-core`'s serialized shapes.
Nothing mechanical connects the two: a field renamed in `keeplin-core` compiles cleanly
here and reads `undefined` at runtime. That asymmetry is the largest correctness risk in
the repository.

Four mapping rules, applied without exception:

| Rust | TypeScript | Why |
|---|---|---|
| `Uuid` | `string` | JSON carries the hyphenated form |
| `DateTime<Utc>` | `string` | RFC 3339; never a `Date` |
| serialized `Option<T>` | `T \| null` | `serde` emits `null` |
| `skip_serializing_if = "Option::is_none"` | `?: T` | the key is genuinely absent |

The last two are **not** interchangeable. `Note.deleted_at` is always present and may be
`null`; `NoteLink.target_note_id` may be missing entirely; `Page.next_page_token` is absent
on the final page, so `=== undefined` is the correct end-of-list test and a `null` check
alone would loop forever. `exactOptionalPropertyTypes` in `tsconfig.json` is enabled
precisely to keep the two forms distinct.

Field names stay `snake_case`, matching `serde`'s default field naming — no `rename_all` is
applied to `Note`, `Notebook`, `Tag` or `Resource`. Note the inconsistency within the wire
format itself: fieldless enums such as `LinkSource` serialize PascalCase (`"Content"`),
while the internally-tagged `Change` uses `snake_case` discriminants under
`#[serde(tag = "op", rename_all = "snake_case")]`. Neither convention can be inferred from
the other.

`docs/cross-repo-contracts.txt` pins `sync-change-envelope`, the one identifier this
repository declares. It must agree with the file of the same name in
`jsunyermias/keeplin`; `./scripts/context-pack manifest --check` fails on drift in either
direction, and a **new** identifier requires a coordinated pull request there.

## Whole-object writes

`PUT /notes/:id` and `PUT /notebooks/:id` **replace** rather than patch. The daemon
deserializes a complete entity, overrides `id` from the path and `updated_at` from its own
clock, and stores the rest as sent.

Consequences:

- Read, modify, write. A partially-populated object clears the omitted fields. `Note` and
  `Notebook` are declared with no optional members so TypeScript enforces this.
- `vv` and `last_writer` are the daemon's conflict-resolution metadata and are echoed back
  unmodified. Rewriting them corrupts merge behaviour with no error on either side.
- `is_pinned`, `is_starred` and `sort_key` are **not** honoured in a `PUT` body. Each has a
  dedicated route, and the daemon models the flags as sub-resources — `POST` to set,
  `DELETE` to clear — which is why `setNoteStarred` takes a boolean and maps it to a method.

## Styling

CSS Modules with design tokens; no utility-class framework and no component library.

- `src/styles/tokens.css` declares every colour, space, radius and type step as a `--kp-*`
  custom property, with a `prefers-color-scheme` block for dark mode. A theme change is a
  token override, never a component rewrite.
- `src/styles/global.css` styles bare elements only — resets, `color-scheme`, focus rings
  and a `prefers-reduced-motion` block.
- A component's styles live in a sibling `.module.css`, and every value resolves through a
  token. No literal colours, no inline styles.

State that affects appearance is expressed as a data attribute styled by an attribute
selector (`.status[data-status="open"]`) rather than as conditional class names in the
component — so the component says *what* is true and the stylesheet decides how it looks.
The coupling has no compile-time link: renaming a `ChangeStreamStatus` member silently
drops the matching rule.

Known gap: `declare module "*.module.css"` types class names as `Record<string, string>`,
so `styles.typo` is `undefined` at runtime rather than a compile error. A generator would
close this; it has not been added.

## The documentation contract

Every `.ts`/`.tsx` file has a companion at `<path>.md` embedding each block's code verbatim.
Sources carry no comments but `// md:` markers. `scripts/check-docs.sh` verifies structure
and byte-exact fidelity repo-wide and fails CI on drift.

The tooling is a port of `jsunyermias/keeplin`'s, with the Rust grammar replaced by a
TypeScript one and the companion path appending `.md` rather than replacing the suffix
(because `Foo.ts` and `Foo.tsx` may coexist). It uses only the Python standard library, so
the check runs on a clean checkout with nothing installed.

The decision, its alternatives, its residual risks and its rollback plan are in
[ADR 0001](docs/adr/0001-companion-contract-for-typescript.md).

## Deliberate absences

Each of these is a decision not yet made, not an oversight:

- **No router.** One component today; routing is architecture every later component
  inherits, and needs an ADR.
- **No data-fetching library.** Two `useEffect`s with explicit `AbortController` cleanup
  make the real requirements legible to whoever writes that ADR. The invalidation semantics
  are already correct; only the granularity is coarse.
- **No state manager.** Nothing yet has state worth sharing.
- **No ESLint.** Prettier and `tsc` (with six strictness options beyond `strict`) are
  configured; a lint config is its own change.
- **No component tests.** Vitest runs under `node`, which is correct for the DOM-free units
  that exist. A component test needs `jsdom` and a testing library.
- **No client-side persistence.** Any storage is an ADR-level decision under the privacy
  and retention rule.
- **No production deployment recipe.** The same-origin requirement is documented but no
  reverse-proxy configuration is shipped; that depends on the operator's environment.
