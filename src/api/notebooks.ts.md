# `src/api/notebooks.ts` — the daemon's notebook endpoints

Self-contained companion for `src/api/notebooks.ts`. It documents **every code block of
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
import type { DaemonConfig } from "./config";
import { request } from "./http";
import type { Note, Notebook, Page, Pagination, Uuid } from "./types";
```

**What it does** — One exported function per notebook-related daemon route, following
exactly the conventions `notes.ts` establishes: `config` first, route parameters next,
payload after, optional `AbortSignal` last; plain functions rather than a class; no state,
no caching, no logic beyond naming a route.

**What a notebook is.** A flat titled container for notes — no nesting and no parent
pointer, so the model is a single level, not a tree. A note that belongs to no notebook
carries the nil UUID (`INBOX_NOTEBOOK_ID`) rather than `null`, because the daemon's
`de_notebook_id` deserializer maps both a missing key and an explicit null to
`Uuid::nil()`. There is no `Notebook` row for that id: it is a sentinel, so
`getNotebook(config, INBOX_NOTEBOOK_ID)` is a 404 by design and the inbox must be
rendered as a special case rather than fetched.

**Dependencies** —
- `DaemonConfig` (type-only import from `./config`) — endpoint and credentials; expects:
  `baseUrl` is already normalized.
- `request` (value import from `./http`) — the transport; expects: it throws `DaemonError`
  on any non-2xx and resolves `undefined` for a 204, which is what types `deleteNotebook`
  as `Promise<void>`.
- `Note`, `Notebook`, `Page`, `Pagination`, `Uuid` (type-only imports from `./types`) — the
  wire contract; expects: field-for-field fidelity with `keeplin-core`.

**Used by** — no call site yet. The module is the notebook half of the API surface this
scaffolding exists to establish.

**Repeated context** — `verbatimModuleSyntax` is enabled, so type-only imports must be
written `import type`.

---

## fn listNotebooks

**Identification** — exported function
`export function listNotebooks(config: DaemonConfig, page?: Pagination, signal?: AbortSignal): Promise<Page<Notebook>>`;
marker `// md:fn listNotebooks`.

**Code** — complete and verbatim:

```ts
// md:fn listNotebooks
export function listNotebooks(
  config: DaemonConfig,
  page: Pagination = {},
  signal?: AbortSignal,
): Promise<Page<Notebook>> {
  return request<Page<Notebook>>(config, "/notebooks", {
    query: { page_size: page.page_size, page_token: page.page_token },
    signal,
  });
}
```

**What it does** — `GET /notebooks`, paginated exactly as `listNotes` is: `page` defaults
to `{}`, the two paging fields are named individually rather than spread, and `undefined`
values are dropped by `buildUrl`. `next_page_token` is absent (not `null`) on the last
page.

**Dependencies** —
- `request` — transport; expects: it drops `undefined` query values via `buildUrl`.
- `Page`, `Notebook`, `Pagination` — response and request shapes; expects:
  `next_page_token` is omitted on the final page.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — the page token is opaque: do not parse, compare or construct it.

---

## fn getNotebook

**Identification** — exported function
`export function getNotebook(config: DaemonConfig, id: Uuid, signal?: AbortSignal): Promise<Notebook>`;
marker `// md:fn getNotebook`.

**Code** — complete and verbatim:

```ts
// md:fn getNotebook
export function getNotebook(
  config: DaemonConfig,
  id: Uuid,
  signal?: AbortSignal,
): Promise<Notebook> {
  return request<Notebook>(config, `/notebooks/${id}`, { signal });
}
```

**What it does** — `GET /notebooks/:id`. Rejects with status 404 when the notebook does not
exist or has been soft-deleted; the daemon's `read_live_notebook` treats a tombstoned
notebook as absent.

**Dependencies** —
- `request` — transport; expects: 404 becomes a thrown `DaemonError`, never a `null`
  result.
- `Notebook`, `Uuid` — response and parameter shapes.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — passing `INBOX_NOTEBOOK_ID` here is always a 404: the inbox is a
sentinel id with no stored row.

---

## fn createNotebook

**Identification** — exported function
`export function createNotebook(config: DaemonConfig, title: string, signal?: AbortSignal): Promise<Notebook>`;
marker `// md:fn createNotebook`.

**Code** — complete and verbatim:

```ts
// md:fn createNotebook
export function createNotebook(
  config: DaemonConfig,
  title: string,
  signal?: AbortSignal,
): Promise<Notebook> {
  return request<Notebook>(config, "/notebooks", {
    method: "POST",
    body: { title },
    signal,
  });
}
```

**What it does** — `POST /notebooks`. The daemon's handler deserializes a `TitleOnly` body
— a single `title` field — and builds the notebook itself, assigning id, both timestamps
and an empty version vector. The signature takes a bare `string` rather than an options
object because the request body genuinely has one field; wrapping it into
`{ title }` happens at the call to `request`, so the shape of the body is visible in one
place.

Returns the created notebook, which is the only way to learn the assigned id.

**Dependencies** —
- `request` — transport; expects: it sets `Content-Type: application/json` because a body
  is present.
- `Notebook` — response shape.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — an `alias` cannot be set at creation. It is assigned afterwards
through `PUT /notebooks/:id/alias`, which this module does not yet cover.

---

## fn updateNotebook

**Identification** — exported function
`export function updateNotebook(config: DaemonConfig, notebook: Notebook, signal?: AbortSignal): Promise<Notebook>`;
marker `// md:fn updateNotebook`.

**Code** — complete and verbatim:

```ts
// md:fn updateNotebook
export function updateNotebook(
  config: DaemonConfig,
  notebook: Notebook,
  signal?: AbortSignal,
): Promise<Notebook> {
  return request<Notebook>(config, `/notebooks/${notebook.id}`, {
    method: "PUT",
    body: notebook,
    signal,
  });
}
```

**What it does** — `PUT /notebooks/:id` with the **whole** notebook. As with `updateNote`
this is a replacement, not a patch: the daemon overrides `id` from the path and
`updated_at` from its own clock and stores the rest as sent. Read, modify, write — and
echo `vv` and `last_writer` unchanged, since they are the daemon's conflict-resolution
metadata.

The id comes from `notebook.id` rather than a separate parameter, so path and body cannot
disagree.

**Dependencies** —
- `request` — transport; expects: `JSON.stringify` preserves `null` fields, which the
  daemon needs to distinguish from absent ones.
- `Notebook` — the full replacement body; expects: every field present, `vv` untouched.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — `Notebook` has no optional members precisely so a partial object
cannot type-check here.

---

## fn deleteNotebook

**Identification** — exported function
`export function deleteNotebook(config: DaemonConfig, id: Uuid, signal?: AbortSignal): Promise<void>`;
marker `// md:fn deleteNotebook`.

**Code** — complete and verbatim:

```ts
// md:fn deleteNotebook
export function deleteNotebook(
  config: DaemonConfig,
  id: Uuid,
  signal?: AbortSignal,
): Promise<void> {
  return request<void>(config, `/notebooks/${id}`, {
    method: "DELETE",
    signal,
  });
}
```

**What it does** — `DELETE /notebooks/:id`. A tombstone, as everywhere in Keeplin: the
daemon sets `deleted_at` and broadcasts a `notebook_delete` change.

**The consequence for notes.** Deleting a notebook does not delete the notes inside it,
and the daemon emits no `note_update` frames for them. Local state that indexes notes by
notebook must be rebuilt after this call — a listener applying only the broadcast frames
would keep showing notes filed under a notebook that no longer exists.

Typed `Promise<void>` because the response carries no body.

**Dependencies** —
- `request` — transport; expects: it returns `undefined` for an empty or 204 response.
- `Uuid` — the parameter shape.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — a tombstone is authoritative. Drop the notebook from local state on
success rather than refetching to confirm.

---

## fn listNotesInNotebook

**Identification** — exported function
`export function listNotesInNotebook(config: DaemonConfig, id: Uuid, signal?: AbortSignal): Promise<Note[]>`;
marker `// md:fn listNotesInNotebook`.

**Code** — complete and verbatim:

```ts
// md:fn listNotesInNotebook
export function listNotesInNotebook(
  config: DaemonConfig,
  id: Uuid,
  signal?: AbortSignal,
): Promise<Note[]> {
  return request<Note[]>(config, `/notebooks/${id}/notes`, { signal });
}
```

**What it does** — `GET /notebooks/:id/notes`. Returns a **bare array**, not a
`Page<Note>`: this route is not paginated, unlike `GET /notes`. The asymmetry is a
property of the daemon's API and the return type states it rather than hiding it behind a
synthetic envelope.

Note that this returns `Note` values, not `Notebook` values — it is the one function in
this module whose element type comes from the other entity, which is why `Note` appears in
the imports.

**Dependencies** —
- `request` — transport.
- `Note`, `Uuid` — response element and parameter shapes.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — an unpaginated route can return an unbounded array. Acceptable for
a single-user local daemon; a UI rendering it should still virtualize.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally. Download or generate the graph for this exact
commit before refreshing EXTRACTED relationships; local Graphify is never required to use
this companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `listNotebooks` — defined here; the notebook list surface (INFERRED)
- `listNotesInNotebook` — defined here; the one function crossing into `Note` (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/api/http.ts` — supplies `request`, the single transport entry point (INFERRED)
- `src/api/config.ts` — supplies `DaemonConfig` (INFERRED)
- `src/api/types.ts` — supplies every request and response shape (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- none yet — the module is API surface established by this scaffolding (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- Every function takes `DaemonConfig` first and an optional `AbortSignal` last.
- No function inspects an HTTP status; a rejection is the only failure signal.
- `updateNotebook` sends a complete `Notebook`; there is no partial-update path.
- Notebooks are flat: there is no parent pointer and no nesting.
- `INBOX_NOTEBOOK_ID` is a sentinel with no stored row; fetching it is a 404.
- `listNotebooks` is paginated; `listNotesInNotebook` is not.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `listNotebooks` function | `// md:fn listNotebooks` |
| 3 | `getNotebook` function | `// md:fn getNotebook` |
| 4 | `createNotebook` function | `// md:fn createNotebook` |
| 5 | `updateNotebook` function | `// md:fn updateNotebook` |
| 6 | `deleteNotebook` function | `// md:fn deleteNotebook` |
| 7 | `listNotesInNotebook` function | `// md:fn listNotesInNotebook` |
