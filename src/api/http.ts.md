# `src/api/http.ts` — the only module that calls `fetch`

Self-contained companion for `src/api/http.ts`. It documents **every code block of the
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
import type { DaemonConfig } from "./config";
import { normalizeBaseUrl } from "./config";
```

**What it does** — `http.ts` is the single HTTP boundary of the application: it is the
only module that calls `fetch`, so every request carries the same headers, every non-2xx
response becomes the same error type, and there is exactly one place to change if the
transport ever does.

The load-bearing mechanism is a small decorator stack around one `fetch` call, and each
layer is a separately testable function rather than a private step:

```
buildUrl        base + path + query, undefined values dropped
requestHeaders  Accept, conditional Authorization, conditional Content-Type
request         fetch -> status check -> body decode
readErrorMessage  non-2xx body -> human-readable message
```

Splitting it this way is why `http.test.ts` can assert the URL, header and error-message
rules without a network stub or a fake server.

**Error model.** Every non-2xx response becomes a thrown `DaemonError` carrying the status,
the URL and the daemon's own message. Callers therefore never inspect a status code inline:
they `catch` and read `.status` when they need to distinguish 404 from 503. A resolved
promise from any function here means the daemon returned success — there is no
`{ ok, value }` result type to forget to check.

**Dependencies** —
- `DaemonConfig` (type-only import from `./config`) — the endpoint and credentials
  threaded through every function; expects: `baseUrl` is already normalized, i.e. it has
  no trailing slash, since `buildUrl` appends exactly one.
- `normalizeBaseUrl` (value import from `./config`) — re-normalizes defensively in
  `buildUrl`; expects: it is idempotent, so passing an already-normalized base is a no-op
  rather than a corruption.

**Used by** — `notes.ts` and `notebooks.ts` (every endpoint function calls `request`);
`http.test.ts` (`buildUrl`, `basicAuthHeader`, `readErrorMessage`).

**Repeated context** — `verbatimModuleSyntax` is enabled, so a type-only import must be
written `import type`. Mixing a type into a value import is a compile error, not a style
preference.

---

## DaemonErrorBody

**Identification** — exported interface `DaemonErrorBody`; marker `// md:DaemonErrorBody`.

**Code** — complete and verbatim:

```ts
// md:DaemonErrorBody
export interface DaemonErrorBody {
  error: string;
}
```

**What it does** — The JSON error envelope the daemon emits. `keeplin-daemon`'s
`impl IntoResponse for ApiError` renders every failure as `{"error": "<message>"}`, so
this one-field shape covers 400, 404, 409, 413, 422 and 500 alike. It is a *description*
of what the daemon sends, not a guarantee: `readErrorMessage` validates the shape at
runtime before trusting it.

**Dependencies** — none.

**Used by** — `readErrorMessage`, as the cast target after its runtime shape check.

**Repeated context** — not every daemon failure has this shape. Endpoints that fail before
reaching the handler — `/search` answering `503` with the bare text `search unavailable`,
or a reverse proxy returning HTML — do not. That is exactly why `readErrorMessage` falls
back to raw text.

---

## DaemonError

**Identification** — exported class `DaemonError extends Error`, documented as a single
leaf block under RULE 6 (two fields and a constructor); marker `// md:DaemonError`.

**Code** — complete and verbatim:

```ts
// md:DaemonError
export class DaemonError extends Error {
  readonly status: number;
  readonly url: string;

  constructor(status: number, url: string, message: string) {
    super(message);
    this.name = "DaemonError";
    this.status = status;
    this.url = url;
  }
}
```

**What it does** — The one error type this module throws for a non-2xx response. It
carries `status` so callers can branch (404 "gone" versus 503 "search index disabled"),
and `url` so a log line identifies the request without the caller re-deriving it.

`name` is assigned explicitly in the constructor because subclassing a built-in does not
set it: without the assignment every instance reports `"Error"`, and log output loses the
distinction between a daemon failure and a programming bug. Note that `instanceof
DaemonError` is what callers should test — `name` is for humans.

A thrown `DaemonError` means *the daemon answered and said no*. A network failure,
a DNS failure or an `AbortSignal` firing rejects with `TypeError` or `AbortError` from
`fetch` instead, and those are deliberately not wrapped: "the daemon is unreachable" and
"the daemon refused" are different conditions and the UI shows different things for each.

**Dependencies** —
- `Error` (global) — base class; expects: standard `message` handling via `super`, and
  that `name` is writable on the instance.

**Used by** — thrown by `request`; caught by `App.tsx` through `describeError`.

**Repeated context** — `erasableSyntaxOnly` is enabled in `tsconfig.json`, which forbids
TypeScript's constructor parameter properties (`constructor(readonly status: number)`).
The fields are declared and assigned explicitly for that reason; it is not redundancy that
can be tidied away.

---

## QueryValue

**Identification** — exported union type `QueryValue`; marker `// md:QueryValue`.

**Code** — complete and verbatim:

```ts
// md:QueryValue
export type QueryValue = string | number | boolean | undefined | null;
```

**What it does** — What a query-string parameter may be before serialization. `undefined`
and `null` are members of the union rather than errors because callers spread optional
filter objects (`SearchParams`, `Pagination`) straight into the query; `buildUrl` drops
both. Admitting them here is what lets a caller write `{ page_size: page.page_size }`
without a guard at every site.

**Dependencies** — none.

**Used by** — `Query`.

**Repeated context** — none.

---

## Query

**Identification** — exported type alias `Query`; marker `// md:Query`.

**Code** — complete and verbatim:

```ts
// md:Query
export type Query = Record<string, QueryValue>;
```

**What it does** — A bag of query parameters: string keys to `QueryValue`. Named
separately from its use sites so `buildUrl` and `RequestOptions` state the same type
rather than two structurally-identical inline ones.

**Dependencies** —
- `QueryValue` — the value type; expects: it keeps admitting `undefined`, which is what
  makes spreading optional objects safe.

**Used by** — `buildUrl`; `RequestOptions.query`.

**Repeated context** — none.

---

## fn buildUrl

**Identification** — exported function
`export function buildUrl(baseUrl: string, path: string, query?: Query): string`; marker
`// md:fn buildUrl`.

**Code** — complete and verbatim:

```ts
// md:fn buildUrl
export function buildUrl(baseUrl: string, path: string, query?: Query): string {
  const url = new URL(path.replace(/^\/+/, ""), normalizeBaseUrl(baseUrl) + "/");
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value !== undefined && value !== null) {
      url.searchParams.set(key, String(value));
    }
  }
  return url.toString();
}
```

**What it does** — Assembles the absolute request URL. It strips leading slashes from
`path` and appends a single trailing slash to the normalized base before resolving, so the
path is treated as **relative**: `new URL("/notes", "http://h/keeplin")` would discard the
`/keeplin` mount prefix, while `new URL("notes", "http://h/keeplin/")` preserves it. That
is the whole reason for the two slash manipulations, and removing either breaks a
mounted-path deployment while leaving the root deployment working.

Each query entry is set through `URLSearchParams`, so values are percent-encoded — a note
title with `&` or `#` in a search term cannot inject an extra parameter. Entries whose
value is `undefined` or `null` are skipped, which is what lets callers spread partially
populated filter objects. Every other value goes through `String()`, so `false` is sent as
`"false"` rather than being dropped — the daemon distinguishes an absent boolean filter
from an explicitly false one.

**Dependencies** —
- `normalizeBaseUrl` (from `./config`) — validates and cleans the base; expects: it throws
  on a non-HTTP scheme and guarantees no trailing slash, which the appended `"/"` relies
  on.
- `URL` / `URLSearchParams` (WHATWG, globals) — resolution and encoding; expects:
  `searchParams.set` percent-encodes both key and value, and `toString()` reflects the
  mutation.
- `Object.entries` — iteration over the query bag; expects: own enumerable string keys
  only, so a prototype-polluted object cannot smuggle in a parameter.

**Used by** — `request`; `http.test.ts` (two tests).

**Repeated context** — the daemon's routes are mounted under the base URL, so every path
passed here is daemon-relative (`/notes`, `/notebooks/:id/notes`) and never absolute.

---

## fn basicAuthHeader

**Identification** — exported function
`export function basicAuthHeader(config: DaemonConfig): string | undefined`; marker
`// md:fn basicAuthHeader`.

**Code** — complete and verbatim:

```ts
// md:fn basicAuthHeader
export function basicAuthHeader(config: DaemonConfig): string | undefined {
  if (config.username === undefined || config.password === undefined) {
    return undefined;
  }
  const bytes = new TextEncoder().encode(`${config.username}:${config.password}`);
  let binary = "";
  for (const byte of bytes) {
    binary += String.fromCharCode(byte);
  }
  return `Basic ${btoa(binary)}`;
}
```

**What it does** — Builds the HTTP Basic `Authorization` header value, or returns
`undefined` when either credential is missing. Returning `undefined` rather than an empty
string is what lets `requestHeaders` decide by presence and never set an empty header.

The encoding is the load-bearing part. `btoa` throws `InvalidCharacterError` on any code
point above U+00FF, so `btoa("josé:pw")` fails outright — a user whose password contains a
non-ASCII character would see an unhandled exception instead of a request. The function
therefore encodes to UTF-8 bytes with `TextEncoder` first, then widens each byte to a
Latin-1 character before `btoa`, which is the standard UTF-8-safe Base64 idiom and matches
what the daemon's `verify_basic` expects after its own Base64 decode. `http.test.ts`
covers this with a non-ASCII username specifically.

The byte loop is written explicitly rather than as
`String.fromCharCode(...bytes)`, because the spread form passes one argument per byte and
overflows the call stack on a long credential.

Both credentials must be present. This mirrors the daemon's `auth_mw`, which enforces
authentication only when configured with both, so a half-configured client and a
half-configured daemon agree on "no authentication" instead of disagreeing.

**Dependencies** —
- `DaemonConfig` — the credential source; expects: `username`/`password` are `undefined`
  (never `""`) when unset, which `loadDaemonConfig` guarantees by using `||`.
- `TextEncoder` (global) — UTF-8 encoding; expects: `encode` returns a `Uint8Array` of
  UTF-8 bytes.
- `btoa` (global) — Base64; expects: it accepts only code points ≤ U+00FF, which is why
  the byte-widening loop exists.

**Used by** — `requestHeaders`; `http.test.ts` (two tests).

**Repeated context** — HTTP Basic is credentials in cleartext, protected only by the
transport. Over plain `http:` to `127.0.0.1` that is acceptable; over anything else it is
not. See `SECURITY.md`.

---

## fn requestHeaders

**Identification** — exported function
`export function requestHeaders(config: DaemonConfig, hasBody: boolean): Headers`; marker
`// md:fn requestHeaders`.

**Code** — complete and verbatim:

```ts
// md:fn requestHeaders
export function requestHeaders(config: DaemonConfig, hasBody: boolean): Headers {
  const headers = new Headers({ Accept: "application/json" });
  const authorization = basicAuthHeader(config);
  if (authorization !== undefined) {
    headers.set("Authorization", authorization);
  }
  if (hasBody) {
    headers.set("Content-Type", "application/json");
  }
  return headers;
}
```

**What it does** — Builds the header set for one request. `Accept: application/json` is
always sent. `Authorization` is set only when `basicAuthHeader` produced a value, so an
unauthenticated daemon receives no header rather than an empty one. `Content-Type:
application/json` is set only when there is a body, because sending it on a GET makes some
proxies expect a body and is meaningless to the daemon.

`hasBody` is a parameter rather than something derived from the config so this function
stays a pure function of its inputs and can be reasoned about without reading `request`.

**Dependencies** —
- `basicAuthHeader` — supplies the credential header; expects: `undefined` when
  unconfigured, which is what the presence test relies on.
- `Headers` (WHATWG, global) — header container; expects: `set` replaces rather than
  appends, so no header can be duplicated.

**Used by** — `request`.

**Repeated context** — none.

---

## fn readErrorMessage

**Identification** — exported async function
`export async function readErrorMessage(response: Response): Promise<string>`; marker
`// md:fn readErrorMessage`.

**Code** — complete and verbatim:

```ts
// md:fn readErrorMessage
export async function readErrorMessage(response: Response): Promise<string> {
  const text = await response.text();
  if (text === "") {
    return response.statusText || `HTTP ${response.status}`;
  }
  try {
    const parsed: unknown = JSON.parse(text);
    if (
      typeof parsed === "object" &&
      parsed !== null &&
      typeof (parsed as DaemonErrorBody).error === "string"
    ) {
      return (parsed as DaemonErrorBody).error;
    }
  } catch {
    return text;
  }
  return text;
}
```

**What it does** — Extracts the most useful human-readable message from a failed response,
and is total: it never throws, whatever the body contains.

The precedence is deliberate:

1. **Empty body** — fall back to `statusText`, or a synthesized `HTTP <status>` when even
   that is empty (HTTP/2 carries no reason phrase, so `statusText` is routinely `""`).
2. **JSON with a string `error` field** — the daemon's own message, e.g. `"not found"`.
   The shape is checked at runtime (`typeof parsed === "object"`, non-`null`, `error` is a
   string) because a JSON body is not proof of the expected shape, and `parsed` is typed
   `unknown` so the check cannot be skipped by accident.
3. **Anything else** — the raw text. This covers `/search` answering `503` with the plain
   string `search unavailable`, and a reverse proxy returning an HTML error page.

`response.text()` is read exactly once and reused, because a `Response` body is a stream
that can only be consumed once; calling `.json()` after `.text()` would throw
`TypeError: body used already`.

The `catch` returns the raw text rather than rethrowing: a non-JSON body is an expected
input here, not an exception.

**Dependencies** —
- `Response.text` (WHATWG, global) — reads the body; expects: it resolves to `""` for an
  empty body rather than rejecting, and may only be called once per response.
- `JSON.parse` — structural decode; expects: it throws `SyntaxError` on non-JSON, which is
  the branch that produces the raw-text fallback.
- `DaemonErrorBody` — the cast target after the runtime check; expects: nothing at
  runtime, since the check is what makes the cast sound.

**Used by** — `request`, to fill the `DaemonError` message; `http.test.ts` (two tests).

**Repeated context** — never surface a raw status code to the user when the daemon
supplied a message; its wording is more specific than anything the client can infer.

---

## RequestOptions

**Identification** — exported interface `RequestOptions`; marker `// md:RequestOptions`.

**Code** — complete and verbatim:

```ts
// md:RequestOptions
export interface RequestOptions {
  method?: string | undefined;
  query?: Query | undefined;
  body?: unknown;
  signal?: AbortSignal | undefined;
}
```

**What it does** — The per-request knobs: HTTP method (default `GET`), query parameters,
a JSON-serializable body, and an `AbortSignal`.

`method`, `query` and `signal` are declared `?: T | undefined` rather than `?: T` because
callers in `notes.ts` and `notebooks.ts` forward possibly-`undefined` values directly
(`{ signal }` where `signal?: AbortSignal`). Under `exactOptionalPropertyTypes`, plain
`?: T` rejects that assignment. `body` is exempt because its type is already `unknown`,
which includes `undefined`.

`body` is `unknown` rather than a JSON-shaped type so callers pass domain objects without
casting; `request` serializes with `JSON.stringify`, and a value it cannot serialize
(a function, a `BigInt`) is a programming error that surfaces immediately.

**Dependencies** —
- `Query` — the query bag type; expects: `undefined` values are dropped downstream.
- `AbortSignal` (WHATWG, global) — cancellation; expects: `fetch` rejects with an
  `AbortError` when it fires, which is what `App.tsx` filters on.

**Used by** — `request`; every endpoint function in `notes.ts` and `notebooks.ts`.

**Repeated context** — `exactOptionalPropertyTypes` distinguishes "absent" from "present
and undefined"; interfaces whose values are forwarded rather than read must spell
`| undefined` explicitly.

---

## fn request

**Identification** — exported generic async function
`export async function request<T>(config: DaemonConfig, path: string, options?: RequestOptions): Promise<T>`;
marker `// md:fn request`.

**Code** — complete and verbatim:

```ts
// md:fn request
export async function request<T>(
  config: DaemonConfig,
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const url = buildUrl(config.baseUrl, path, options.query);
  const init: RequestInit = {
    method: options.method ?? "GET",
    headers: requestHeaders(config, options.body !== undefined),
  };
  if (options.body !== undefined) {
    init.body = JSON.stringify(options.body);
  }
  if (options.signal !== undefined) {
    init.signal = options.signal;
  }
  const response = await fetch(url, init);
  if (!response.ok) {
    throw new DaemonError(response.status, url, await readErrorMessage(response));
  }
  if (response.status === 204) {
    return undefined as T;
  }
  const text = await response.text();
  return (text === "" ? undefined : JSON.parse(text)) as T;
}
```

**What it does** — Performs one HTTP request against the daemon and decodes the response.
The sequence is: build the URL, build the headers, add body and signal **only when
present**, `fetch`, throw `DaemonError` on any non-2xx, then decode.

The `RequestInit` is assembled with conditional assignment rather than an object literal
containing `body: undefined`. Under `exactOptionalPropertyTypes` the literal form does not
type-check against the DOM's `RequestInit`, whose `body` is `BodyInit | null` with no
`undefined` member. The conditional form is the fix, not a stylistic choice.

Two response shapes are handled beyond the ordinary one: `204 No Content` returns early,
and an empty 200 body decodes to `undefined`. Both produce `undefined as T`, which is a
deliberate unsound cast at exactly two points: the caller's `T` is `void` for
`deleteNote`, and every other caller targets an endpoint that always returns a body. It is
localized here so no call site has to think about it.

`T` is supplied by the caller and never verified. `request<Note>(…)` does not validate that
the daemon returned a `Note`; a wire drift is caught by the tests in
`jsunyermias/keeplin`, not by this function. That is the trade-off of a hand-mirrored
contract and is why `types.ts` documents the mapping rules so precisely.

**Dependencies** —
- `buildUrl` — the request URL; expects: it percent-encodes query values and preserves a
  mounted base path.
- `requestHeaders` — the header set; expects: it omits `Authorization` when unconfigured
  and sets `Content-Type` only when told there is a body.
- `readErrorMessage` — the failure message; expects: it is total and consumes the body
  exactly once, so the body must not have been read before this call.
- `DaemonError` — the thrown failure; expects: it records status and URL for the caller.
- `fetch` (WHATWG, global) — transport; expects: `response.ok` is true for 2xx only, and
  rejection (rather than a non-ok response) signals a network or abort failure.
- `JSON.stringify` / `JSON.parse` — body encode/decode; expects: `stringify` throws on
  cyclic input, surfacing a programming error at the call site.

**Used by** — every endpoint function in `notes.ts` and `notebooks.ts`.

**Repeated context** — this is the only `fetch` call in the repository. A new endpoint
goes through `request`; it does not call `fetch` itself.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally. Download or generate the graph for this exact
commit before refreshing EXTRACTED relationships; local Graphify is never required to use
this companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `request` — defined here; the single transport entry point (INFERRED)
- `DaemonError` — defined here; the error type every caller catches (INFERRED)
- `buildUrl` — defined here; the single URL assembly point (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/api/config.ts` — supplies `DaemonConfig` and `normalizeBaseUrl` (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/api/notes.ts` — calls `request` for every note endpoint (INFERRED)
- `src/api/notebooks.ts` — calls `request` for every notebook endpoint (INFERRED)
- `src/api/http.test.ts` — exercises `buildUrl`, `basicAuthHeader`, `readErrorMessage` (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- This is the only module in the repository that calls `fetch`.
- Every non-2xx response becomes a thrown `DaemonError`; success is the only resolved
  outcome.
- A network failure or an abort rejects with the original `fetch` error, never a
  `DaemonError`.
- `Authorization` is sent only when both credentials are configured.
- `Content-Type: application/json` is sent only when the request has a body.
- A response body is read exactly once.
- Credentials are Base64-encoded from UTF-8 bytes, never passed to `btoa` directly.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `DaemonErrorBody` interface | `// md:DaemonErrorBody` |
| 3 | `DaemonError` class | `// md:DaemonError` |
| 4 | `QueryValue` union | `// md:QueryValue` |
| 5 | `Query` alias | `// md:Query` |
| 6 | `buildUrl` function | `// md:fn buildUrl` |
| 7 | `basicAuthHeader` function | `// md:fn basicAuthHeader` |
| 8 | `requestHeaders` function | `// md:fn requestHeaders` |
| 9 | `readErrorMessage` function | `// md:fn readErrorMessage` |
| 10 | `RequestOptions` interface | `// md:RequestOptions` |
| 11 | `request` function | `// md:fn request` |
