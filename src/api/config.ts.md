# `src/api/config.ts` — where the daemon is and how we authenticate to it

Self-contained companion for `src/api/config.ts`. It documents **every code block of the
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

This module has no imports, so it has no `// md:Overview` block and no fence here; the
first marker in the source is `// md:DaemonConfig`. What follows is the module-level
orientation that an `Overview` block would otherwise carry.

`config.ts` answers two questions for the rest of the application: *which daemon* and
*with what credentials*. It is the only module that reads `import.meta.env`, so the
build-time configuration surface is one file wide rather than scattered across call sites,
and it is the only module that normalizes URLs, so `http.ts` and `events.ts` can assume a
clean base.

**The daemon is same-origin by default, and that is a hard constraint rather than a
preference.** `keeplin-daemon` sends no CORS headers — it does not depend on
`tower-http` and has no `CorsLayer` — so a browser served from any other origin has
**every** request to it blocked, `fetch` rejecting with a `TypeError` before the daemon is
ever reached. The application therefore defaults its base URL to the page's own origin;
`vite.config.ts` proxies the daemon's route prefixes in development, and a production
deployment puts the built assets and the daemon behind one origin. Setting
`VITE_KEEPLIN_DAEMON_URL` to a cross-origin address only works if something in front of
the daemon adds the CORS headers it does not.

The module is deliberately I/O-free and DOM-free — it uses only `URL`, which exists in
both the browser and Node — so it is unit-testable under the `node` Vitest environment
without a DOM shim.

**Security posture, stated once and relied on everywhere.** `VITE_`-prefixed variables are
inlined into the production bundle by Vite: anything placed there is **public**, readable
by anyone who can fetch the JavaScript. `VITE_KEEPLIN_DAEMON_PASSWORD` therefore exists
only for a local, single-user, self-hosted daemon on a trusted machine, which is precisely
the deployment `keeplin-daemon` targets. It must never carry a credential that protects
anything reachable from another host. `SECURITY.md` states the same rule and is the
canonical version.

---

## DaemonConfig

**Identification** — exported interface `DaemonConfig`; marker `// md:DaemonConfig`.

**Code** — complete and verbatim:

```ts
// md:DaemonConfig
export interface DaemonConfig {
  baseUrl: string;
  username?: string | undefined;
  password?: string | undefined;
}
```

**What it does** — The resolved endpoint: a normalized base URL plus optional HTTP Basic
credentials. Both credential fields are declared `?: string | undefined` rather than
`?: string` because `loadDaemonConfig` assigns them from possibly-`undefined` expressions
and this repository enables `exactOptionalPropertyTypes`, under which "absent" and
"present and undefined" are different types. Without the explicit `| undefined` the
assignment in `loadDaemonConfig` does not compile.

Credentials are all-or-nothing by contract: `basicAuthHeader` sends a header only when
both are present, matching the daemon's `auth_mw`, which enforces authentication only when
it was configured with both a username and a password.

**Dependencies** — none.

**Used by** — `loadDaemonConfig` (constructs it); `request`, `buildUrl` and
`basicAuthHeader` in `http.ts`; `openChangeStream` in `events.ts`; `App.tsx` via the
module-level `DAEMON` constant.

**Repeated context** — this object is passed explicitly to every API function rather than
held in a module-level singleton, so tests can point one call at a stub daemon without
mutating global state.

---

## DEFAULT_DAEMON_URL

**Identification** — exported constant `export const DEFAULT_DAEMON_URL`; marker
`// md:DEFAULT_DAEMON_URL`.

**Code** — complete and verbatim:

```ts
// md:DEFAULT_DAEMON_URL
export const DEFAULT_DAEMON_URL = "http://127.0.0.1:8080";
```

**What it does** — The address `keeplin-daemon` listens on out of the box. It is
`127.0.0.1` rather than `localhost` on purpose: `localhost` may resolve to `::1` first, and
a daemon bound only to the IPv4 loopback then refuses the connection with an error that
looks like "the daemon is not running".

It is **not** the application's default base URL — that is the page origin, because the
daemon sends no CORS headers. This constant is the *development proxy target*:
`vite.config.ts` imports it and forwards the daemon's route prefixes there unless
`KEEPLIN_DAEMON_URL` overrides it. Exporting it from this module rather than restating the
literal in the Vite config keeps one spelling of the daemon's default address.

**Dependencies** — none.

**Used by** — `vite.config.ts`, as the default `server.proxy` target.

**Repeated context** — `vite.config.ts` is a Node module, but this file is imported by both
it and the browser bundle. That works only because this module imports nothing and uses
only `URL`, which exists in both runtimes; adding a browser-only dependency here would
break the Vite config.

---

## fn normalizeBaseUrl

**Identification** — exported function
`export function normalizeBaseUrl(raw: string): string`; marker
`// md:fn normalizeBaseUrl`.

**Code** — complete and verbatim:

```ts
// md:fn normalizeBaseUrl
export function normalizeBaseUrl(raw: string): string {
  const trimmed = raw.trim();
  if (trimmed === "") {
    throw new Error("daemon base URL is empty");
  }
  const parsed = new URL(trimmed);
  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    throw new Error(
      `daemon base URL must be http or https, got ${parsed.protocol}`,
    );
  }
  return parsed.origin + parsed.pathname.replace(/\/+$/, "");
}
```

**What it does** — Turns a hand-written base URL into the exact form the rest of the
module relies on, or throws. It trims surrounding whitespace, rejects the empty string,
parses with `URL` (which throws `TypeError` on anything unparseable), rejects any scheme
other than `http:`/`https:`, and returns origin plus path with every trailing slash
removed.

Three deliberate choices:

- **Fail loudly, at startup.** A misconfigured endpoint throws while the module
  initializes rather than producing a confusing 404 on the first request.
- **Reject non-HTTP schemes explicitly.** `URL` happily parses `file:` and `javascript:`.
  Passing either to `fetch` fails obscurely; passing a `javascript:` URL anywhere near a
  navigation is an injection vector. The allowlist is two entries and is checked here so
  no other module has to.
- **Strip trailing slashes.** `buildUrl` and `webSocketUrl` both append exactly one `/`
  before resolving a relative path. Without stripping, a base of `http://host/` yields
  `http://host//notes`, which the daemon's router does not match.

**Dependencies** —
- `URL` (WHATWG, global) — parsing and validation; expects: it throws `TypeError` on an
  unparseable input (that throw is the validation), exposes `protocol` with the trailing
  colon, and `origin` excludes any path.
- `String.prototype.replace` with `/\/+$/` — removes one or more trailing slashes;
  expects: anchored at end of string, so an interior `//` in a mount path is preserved.

**Used by** — `webSocketUrl`; `loadDaemonConfig`; `buildUrl` in `http.ts`.

**Repeated context** — every URL used by this application passes through here exactly
once. Do not re-normalize a value that came out of it.

---

## fn webSocketUrl

**Identification** — exported function
`export function webSocketUrl(baseUrl: string, path: string): string`; marker
`// md:fn webSocketUrl`.

**Code** — complete and verbatim:

```ts
// md:fn webSocketUrl
export function webSocketUrl(baseUrl: string, path: string): string {
  const url = new URL(path.replace(/^\/+/, ""), normalizeBaseUrl(baseUrl) + "/");
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  return url.toString();
}
```

**What it does** — Derives the WebSocket URL for a daemon path from the HTTP base URL, so
the endpoint is configured once rather than twice. It resolves `path` against the
normalized base (stripping leading slashes so the path is treated as relative and does not
discard a mount prefix), then swaps the scheme: `https:` becomes `wss:`, everything else
becomes `ws:`.

The scheme swap is written as an explicit `https:` test rather than a string transform so
that the secure case must be matched exactly. A "starts with https" or "append s" style
transform silently downgrades to plaintext on any input it fails to recognize; this form
can only ever fail in the safe direction for the two schemes `normalizeBaseUrl` admits.

**Dependencies** —
- `normalizeBaseUrl` — validates and cleans the base; expects: it throws on a non-HTTP
  scheme, which is what guarantees the `ws:` fallback is only ever reached for `http:`.
- `URL` (WHATWG, global) — relative resolution and scheme mutation; expects: assigning
  `protocol` rewrites the serialization, and `toString()` returns the full URL.

**Used by** — `openChangeStream` in `events.ts`, to build the `/ws` endpoint.

**Repeated context** — the daemon serves `/ws` on the same origin and port as the REST
API; there is no separate WebSocket port to configure.

---

## fn loadDaemonConfig

**Identification** — exported function
`export function loadDaemonConfig(env: ImportMetaEnv, origin: string): DaemonConfig`;
marker `// md:fn loadDaemonConfig`.

**Code** — complete and verbatim:

```ts
// md:fn loadDaemonConfig
export function loadDaemonConfig(env: ImportMetaEnv, origin: string): DaemonConfig {
  return {
    baseUrl: normalizeBaseUrl(env.VITE_KEEPLIN_DAEMON_URL || origin),
    username: env.VITE_KEEPLIN_DAEMON_USERNAME || undefined,
    password: env.VITE_KEEPLIN_DAEMON_PASSWORD || undefined,
  };
}
```

**What it does** — Reads the three `VITE_KEEPLIN_DAEMON_*` variables and produces a
validated `DaemonConfig`.

**The base URL defaults to `origin`, not to `DEFAULT_DAEMON_URL`.** The caller passes the
page's own origin, so with no configuration the application talks to whatever served it —
the Vite dev server, which proxies the daemon's routes, or in production the reverse proxy
serving both the assets and the daemon. This is what makes the default deployment work at
all: `keeplin-daemon` sends no CORS headers, so a cross-origin default would have every
request blocked by the browser before the daemon was ever reached.
`VITE_KEEPLIN_DAEMON_URL` overrides it for the case where something in front of the daemon
supplies those headers.

The resolved URL is normalized, so an invalid value throws here, during module
initialization, rather than producing a stream of confusing failures later.

All three fallbacks use `||` rather than `??`, for the same reason in each case: Vite
supplies the **empty string** for a variable declared but left blank in a `.env` file.
`??` preserves `""`, which for the URL would make `normalizeBaseUrl` throw "daemon base URL
is empty" on an ordinary blank entry, and for the credentials would produce the header
`Basic OnNlY3JldA==` — a 401 that looks like a wrong password rather than a missing one.

Both `env` and `origin` are parameters rather than direct reads of `import.meta.env` and
`window.location`, so the function is testable with neither a Vite build nor a DOM.

**Dependencies** —
- `normalizeBaseUrl` — validates the resolved URL; expects: it throws rather than returning
  a fallback, so a typo cannot silently point the app at the wrong host.
- `ImportMetaEnv` (from `src/env.d.ts`) — the shape of the environment; expects: the three
  `VITE_KEEPLIN_DAEMON_*` keys stay in sync with `.env.example` and with this function.
  A key renamed in one place and not the other reads `undefined` and falls back silently.
- `origin` (parameter) — the same-origin default; expects: an absolute `http:`/`https:`
  origin, since it is passed straight to `normalizeBaseUrl`. `window.location.origin`
  satisfies this in every browser context.

**Used by** — `App.tsx`, once, to build the module-level `DAEMON` constant.

**Repeated context** — Vite only exposes variables prefixed `VITE_`. Adding a key without
that prefix yields `undefined` at runtime with no build error.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally. Download or generate the graph for this exact
commit before refreshing EXTRACTED relationships; local Graphify is never required to use
this companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `DaemonConfig` — defined here; threaded through every API call (INFERRED)
- `normalizeBaseUrl` — defined here; the single URL validation point (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/env.d.ts` — declares `ImportMetaEnv`, the parameter type of `loadDaemonConfig` (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/api/http.ts` — takes `DaemonConfig`; calls `normalizeBaseUrl` (INFERRED)
- `src/api/events.ts` — takes `DaemonConfig`; calls `webSocketUrl` (INFERRED)
- `src/api/notes.ts` — takes `DaemonConfig` on every endpoint function (INFERRED)
- `src/api/notebooks.ts` — takes `DaemonConfig` on every endpoint function (INFERRED)
- `src/App.tsx` — calls `loadDaemonConfig` once (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- Only `http:` and `https:` base URLs are accepted; every other scheme throws.
- A normalized base URL never ends in `/`.
- HTTP Basic credentials are all-or-nothing: a username without a password sends no
  `Authorization` header at all.
- An empty-string environment variable is treated as unset, not as an empty credential.
- `VITE_`-prefixed values are public: they are inlined into the shipped bundle.
- This is the only module that reads `import.meta.env`.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | `DaemonConfig` interface | `// md:DaemonConfig` |
| 2 | `DEFAULT_DAEMON_URL` constant | `// md:DEFAULT_DAEMON_URL` |
| 3 | `normalizeBaseUrl` function | `// md:fn normalizeBaseUrl` |
| 4 | `webSocketUrl` function | `// md:fn webSocketUrl` |
| 5 | `loadDaemonConfig` function | `// md:fn loadDaemonConfig` |
