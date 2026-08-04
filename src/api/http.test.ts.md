# `src/api/http.test.ts` — the transport boundary's unit tests

Self-contained companion for `src/api/http.test.ts`. It documents **every code block of
the source file, in source order, with its complete code embedded** — a reader with only
this file must be able to understand and modify the module without opening anything else,
so project-wide conventions are deliberately re-explained here (hyper-redundancy is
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
import { expect, test } from "vitest";

import type { DaemonConfig } from "./config";
import { basicAuthHeader, buildUrl, readErrorMessage } from "./http";
```

**What it does** — Unit tests for the three pure functions of `http.ts`: `buildUrl`,
`basicAuthHeader` and `readErrorMessage`. It is the reference for how a test file is
written in this repository.

**Why these three and not `request`.** `http.ts` is deliberately split so its decision
rules — URL assembly, credential encoding, error extraction — are pure functions of their
inputs, testable with no network, no fake server and no mock of `fetch`. `request` itself
is the thin remainder that wires them together; testing it would exercise `fetch`, which
is integration surface rather than unit surface. The split is the reason this file needs
no test double at all.

**Structural rules that follow from the companion contract.** Tests use top-level
`test(...)` calls rather than a `describe` block: a `describe` is a CONTAINER under RULE 6
and would force every test to become a `>`-nested sub-block, its own marker path and its
own sub-section, for no navigational gain in a flat file. Each `test(...)` is therefore one
independent leaf block.

Test names are `snake_case` sentences that state the asserted rule, matching the
convention in `jsunyermias/keeplin` where `#[test] fn` names read the same way. A failing
test then names the broken invariant in the output without anyone opening the file.

`Response` is used as a real object, constructed in the test, rather than mocked: it is a
WHATWG global available in the `node` Vitest environment, and the real one has the
body-consumed-once semantics that `readErrorMessage` must respect.

**Dependencies** —
- `expect`, `test` (from `vitest`) — the runner API; expects: `test` registers a top-level
  case and `expect(...).resolves` awaits a promise before asserting.
- `DaemonConfig` (type-only import from `./config`) — the shape of the shared fixture.
- `basicAuthHeader`, `buildUrl`, `readErrorMessage` (from `./http`) — the units under
  test; expects: they remain exported, since testing through `request` would defeat the
  split described above.

**Used by** — `npm test` (Vitest), whose `include` glob in `vite.config.ts` matches
`src/**/*.test.ts`.

**Repeated context** — Vitest runs under the `node` environment for this repository, so
there is no DOM. Every function tested here is DOM-free by design; a test needing a DOM
would need the environment changed in `vite.config.ts` first.

---

## CONFIG

**Identification** — module-level constant `const CONFIG: DaemonConfig`; marker
`// md:CONFIG`.

**Code** — complete and verbatim:

```ts
// md:CONFIG
const CONFIG: DaemonConfig = { baseUrl: "http://127.0.0.1:8080" };
```

**What it does** — The shared fixture: a minimal daemon config with no credentials.
Declared without `username`/`password` so it doubles as the negative case for
`basicAuthHeader`, and spread with overrides (`{ ...CONFIG, username: "alice" }`) wherever
a test needs credentials. One fixture, varied per test, rather than a fixture per test.

Not exported: the file has no importers, and exporting test fixtures invites reuse that
couples unrelated tests.

**Dependencies** —
- `DaemonConfig` — the annotation; expects: `username` and `password` remain optional, so
  a config literal without them type-checks.

**Used by** — all six tests in this file.

**Repeated context** — the base URL is `127.0.0.1`, matching `DEFAULT_DAEMON_URL`, so the
expected URLs in the assertions read like real ones.

---

## fn build_url_joins_path_without_duplicating_separators

**Identification** — top-level Vitest case; marker
`// md:fn build_url_joins_path_without_duplicating_separators`.

**Code** — complete and verbatim:

```ts
// md:fn build_url_joins_path_without_duplicating_separators
test("build_url_joins_path_without_duplicating_separators", () => {
  expect(buildUrl(CONFIG.baseUrl, "/notes")).toBe("http://127.0.0.1:8080/notes");
  expect(buildUrl("http://127.0.0.1:8080/", "notes")).toBe(
    "http://127.0.0.1:8080/notes",
  );
});
```

**What it does** — Pins the slash-handling contract from both directions: a leading slash
on the path and a trailing slash on the base must each produce exactly one separator. The
two assertions are the two ways the naive implementation breaks — `http://host//notes`
from a trailing-slash base, and a discarded mount prefix from an absolute path — and
either would 404 against a real daemon while looking correct in a code review.

**Dependencies** —
- `buildUrl` — the unit under test; expects: it strips leading slashes from the path and
  normalizes the base through `normalizeBaseUrl`.

**Used by** — the Vitest suite.

**Repeated context** — none.

---

## fn build_url_drops_undefined_query_values

**Identification** — top-level Vitest case; marker
`// md:fn build_url_drops_undefined_query_values`.

**Code** — complete and verbatim:

```ts
// md:fn build_url_drops_undefined_query_values
test("build_url_drops_undefined_query_values", () => {
  const url = buildUrl(CONFIG.baseUrl, "/notes", {
    page_size: 25,
    page_token: undefined,
  });
  expect(url).toBe("http://127.0.0.1:8080/notes?page_size=25");
});
```

**What it does** — Pins the behaviour every caller in `notes.ts` and `notebooks.ts` relies
on: an `undefined` query value produces no parameter at all, not `page_token=undefined`.
Without this rule each call site would need a conditional per optional field, and the
literal string `"undefined"` would reach the daemon as a page token.

The assertion checks the whole URL rather than just the absence of the key, so it also
pins that the surviving parameter is rendered as `page_size=25` and that no stray `?` or
`&` is emitted.

**Dependencies** —
- `buildUrl` — the unit under test; expects: it skips `undefined` and `null` values and
  `String()`s everything else, so `false` would still be sent.

**Used by** — the Vitest suite.

**Repeated context** — `null` is dropped by the same rule but is not asserted here; the
type admits it because spread filter objects may carry it.

---

## fn basic_auth_header_is_absent_without_both_credentials

**Identification** — top-level Vitest case; marker
`// md:fn basic_auth_header_is_absent_without_both_credentials`.

**Code** — complete and verbatim:

```ts
// md:fn basic_auth_header_is_absent_without_both_credentials
test("basic_auth_header_is_absent_without_both_credentials", () => {
  expect(basicAuthHeader(CONFIG)).toBeUndefined();
  expect(basicAuthHeader({ ...CONFIG, username: "alice" })).toBeUndefined();
  expect(
    basicAuthHeader({ ...CONFIG, username: "alice", password: "s3cr3t" }),
  ).toBe("Basic YWxpY2U6czNjcjN0");
});
```

**What it does** — Pins the all-or-nothing credential rule across all three states: no
credentials, username only, and both. The middle case is the one that matters — a
half-configured client must send **no** header rather than a partial one, which is what
keeps it in agreement with the daemon's `auth_mw`, which enforces authentication only when
configured with both.

The third assertion pins the exact Base64 of `alice:s3cr3t`, so an encoding change is
caught here rather than as a 401 against a real daemon.

**Dependencies** —
- `basicAuthHeader` — the unit under test; expects: it returns `undefined` (not `""`) when
  either credential is missing, which is what `requestHeaders` tests for.

**Used by** — the Vitest suite.

**Repeated context** — `loadDaemonConfig` maps an empty-string environment variable to
`undefined`, so `""` never reaches this function in production.

---

## fn basic_auth_header_encodes_non_ascii_credentials_as_utf8

**Identification** — top-level Vitest case; marker
`// md:fn basic_auth_header_encodes_non_ascii_credentials_as_utf8`.

**Code** — complete and verbatim:

```ts
// md:fn basic_auth_header_encodes_non_ascii_credentials_as_utf8
test("basic_auth_header_encodes_non_ascii_credentials_as_utf8", () => {
  const header = basicAuthHeader({
    ...CONFIG,
    username: "josé",
    password: "s3cr3t",
  });
  expect(header).toBe("Basic am9zw6k6czNjcjN0");
});
```

**What it does** — The regression test for the single most likely bug in `basicAuthHeader`.
`btoa("josé:s3cr3t")` throws `InvalidCharacterError`, because `btoa` accepts only code
points ≤ U+00FF: a naive implementation crashes outright for any user whose credentials
contain a non-ASCII character, and never for the author testing with ASCII.

The expected value `am9zw6k6czNjcjN0` is the Base64 of the **UTF-8 bytes** of
`josé:s3cr3t`, in which `é` is the two bytes `C3 A9`. A Latin-1 encoding would produce a
different, shorter string, so the assertion distinguishes the two encodings rather than
merely proving no exception was thrown. This is also what the daemon's `verify_basic`
expects after its own Base64 decode.

**Dependencies** —
- `basicAuthHeader` — the unit under test; expects: it encodes through `TextEncoder`
  before `btoa`, never passing the raw string.

**Used by** — the Vitest suite.

**Repeated context** — none.

---

## fn read_error_message_prefers_the_daemon_error_field

**Identification** — top-level async Vitest case; marker
`// md:fn read_error_message_prefers_the_daemon_error_field`.

**Code** — complete and verbatim:

```ts
// md:fn read_error_message_prefers_the_daemon_error_field
test("read_error_message_prefers_the_daemon_error_field", async () => {
  const response = new Response(JSON.stringify({ error: "not found" }), {
    status: 404,
  });
  await expect(readErrorMessage(response)).resolves.toBe("not found");
});
```

**What it does** — Pins the primary path: a body matching the daemon's
`{"error": "<message>"}` envelope yields the message alone, not the JSON text and not the
status. This is what makes a `DaemonError` readable — the daemon's wording is more
specific than anything the client could infer from a status code.

Uses a real `Response` rather than a stub so the assertion exercises the same
body-consumed-once stream semantics as production.

**Dependencies** —
- `readErrorMessage` — the unit under test; expects: it validates the parsed shape at
  runtime before reading `.error`.
- `Response` (WHATWG, global) — the fixture; expects: it accepts a string body and a
  status in its init.

**Used by** — the Vitest suite.

**Repeated context** — the daemon renders every `ApiError` through this envelope, so this
is the common case, not the exception.

---

## fn read_error_message_falls_back_to_the_raw_body

**Identification** — top-level async Vitest case; marker
`// md:fn read_error_message_falls_back_to_the_raw_body`.

**Code** — complete and verbatim:

```ts
// md:fn read_error_message_falls_back_to_the_raw_body
test("read_error_message_falls_back_to_the_raw_body", async () => {
  const response = new Response("search unavailable", { status: 503 });
  await expect(readErrorMessage(response)).resolves.toBe("search unavailable");
});
```

**What it does** — Pins the fallback path with the exact case it exists for: `GET /search`
answering `503` with the plain-text body `search unavailable` when the daemon has no search
index configured. That response never reaches the daemon's `ApiError` renderer, so it has
no JSON envelope, and a JSON-only implementation would surface an empty message for a
condition the user needs explained.

Asserting the message rather than just "did not throw" is what keeps the fallback useful
rather than merely safe.

**Dependencies** —
- `readErrorMessage` — the unit under test; expects: `JSON.parse` throwing routes to the
  raw-text branch rather than propagating.
- `Response` (WHATWG, global) — the fixture.

**Used by** — the Vitest suite.

**Repeated context** — a 503 from `/search` is a normal deployment state, not a fault: the
UI must distinguish it from an empty result set.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally. Download or generate the graph for this exact
commit before refreshing EXTRACTED relationships; local Graphify is never required to use
this companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- none — a test file defines no symbol other repositories or modules reference (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/api/http.ts` — the module under test (INFERRED)
- `src/api/config.ts` — supplies the `DaemonConfig` fixture type (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- none — test files are entry points, never imported (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- Tests are top-level `test(...)` calls; no `describe` container.
- Test names are `snake_case` sentences stating the asserted rule.
- No mock of `fetch` and no fake server: only pure functions are tested here.
- `Response` fixtures are real WHATWG objects.
- The file runs under the `node` Vitest environment; nothing here may touch the DOM.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `CONFIG` fixture | `// md:CONFIG` |
| 3 | URL separator test | `// md:fn build_url_joins_path_without_duplicating_separators` |
| 4 | undefined-query test | `// md:fn build_url_drops_undefined_query_values` |
| 5 | credential presence test | `// md:fn basic_auth_header_is_absent_without_both_credentials` |
| 6 | UTF-8 credential test | `// md:fn basic_auth_header_encodes_non_ascii_credentials_as_utf8` |
| 7 | JSON error-field test | `// md:fn read_error_message_prefers_the_daemon_error_field` |
| 8 | raw-body fallback test | `// md:fn read_error_message_falls_back_to_the_raw_body` |
