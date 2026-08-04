# `src/api/notes.ts` — the daemon's note endpoints

Self-contained companion for `src/api/notes.ts`. It documents **every code block of the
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
import { request } from "./http";
import type {
  CreateNote,
  Note,
  Page,
  Pagination,
  SearchParams,
  Tag,
  Uuid,
} from "./types";
```

**What it does** — One exported function per note-related daemon route. The module holds
no state, opens no connection and contains no business logic: it is the typed surface over
`request`, and its whole job is that a caller never writes a URL string or a method name
by hand.

**Why functions and not a class.** Every function takes `config` as its first parameter
rather than closing over an injected client. Three consequences, all deliberate: unused
endpoints are tree-shaken out of the production bundle; a test can point one call at a
stub daemon without constructing anything; and under this repository's RULE 6 a
twelve-method class would have to be documented member-by-member as a container, while
flat functions are twelve independent leaf blocks that can be read in isolation.

**The shared shape.** Every function follows the same four-part form — `config` first,
route parameters next, then the payload, then an optional `AbortSignal` last. Each returns
`request<T>(…)` directly rather than `await`ing it, because there is nothing to do with the
result: the extra `async` frame would only obscure the stack trace of a rejection.

`signal` is threaded through every function without exception. A React effect that
unmounts mid-request aborts it, which is what stops a resolved response from calling
`setState` on a dead component.

**Dependencies** —
- `DaemonConfig` (type-only import from `./config`) — endpoint and credentials; expects:
  `baseUrl` is already normalized.
- `request` (value import from `./http`) — the transport; expects: it throws `DaemonError`
  on any non-2xx, so none of these functions inspect a status code, and it resolves
  `undefined` for a 204 so `deleteNote` can be typed `Promise<void>`.
- `CreateNote`, `Note`, `Page`, `Pagination`, `SearchParams`, `Tag`, `Uuid` (type-only
  imports from `./types`) — the wire contract; expects: field-for-field fidelity with
  `keeplin-core`. A drift is invisible to the compiler and surfaces as `undefined` at
  runtime.

**Used by** — `App.tsx` (`listNotes`). The remaining functions are the API surface this
scaffolding exists to establish and have no call site yet.

**Repeated context** — `verbatimModuleSyntax` is enabled, so type-only imports must be
written `import type`; mixing a type into a value import is a compile error.

---

## fn listNotes

**Identification** — exported function
`export function listNotes(config: DaemonConfig, page?: Pagination, signal?: AbortSignal): Promise<Page<Note>>`;
marker `// md:fn listNotes`.

**Code** — complete and verbatim:

```ts
// md:fn listNotes
export function listNotes(
  config: DaemonConfig,
  page: Pagination = {},
  signal?: AbortSignal,
): Promise<Page<Note>> {
  return request<Page<Note>>(config, "/notes", {
    query: { page_size: page.page_size, page_token: page.page_token },
    signal,
  });
}
```

**What it does** — `GET /notes`, paginated. `page` defaults to `{}`, which sends no query
parameters and lets the daemon apply its own defaults. The two fields are named
individually rather than spread so that only the paging parameters can reach the query
string — a caller passing an object with extra keys cannot smuggle them onto the URL.

`undefined` values are dropped by `buildUrl`, so `{}` and `{ page_size: undefined }` are
the same request.

Returns a `Page<Note>`: read `items` for the slice and `next_page_token` for the
continuation. The token is **absent**, not `null`, on the last page, so
`next_page_token === undefined` is the termination test.

**Dependencies** —
- `request` — transport; expects: it drops `undefined` query values via `buildUrl`.
- `Page`, `Note`, `Pagination` — response and request shapes; expects: `next_page_token`
  is omitted (not null) on the final page.

**Used by** — `App.tsx`, to populate the note list.

**Repeated context** — the page token is opaque: do not parse, compare or construct it.

---

## fn getNote

**Identification** — exported function
`export function getNote(config: DaemonConfig, id: Uuid, signal?: AbortSignal): Promise<Note>`;
marker `// md:fn getNote`.

**Code** — complete and verbatim:

```ts
// md:fn getNote
export function getNote(
  config: DaemonConfig,
  id: Uuid,
  signal?: AbortSignal,
): Promise<Note> {
  return request<Note>(config, `/notes/${id}`, { signal });
}
```

**What it does** — `GET /notes/:id`. Rejects with a `DaemonError` carrying status 404 when
the note does not exist **or** has been soft-deleted: the daemon's `read_live_note` treats
a tombstoned note as absent, so a client cannot read a deleted note back.

**Dependencies** —
- `request` — transport; expects: 404 becomes a thrown `DaemonError`, never a `null`
  result.
- `Note`, `Uuid` — response and parameter shapes; expects: the wire encodings documented
  in `types.ts.md`.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — the id is interpolated into a template literal. Every `Uuid` in this
repository comes from the daemon, so it is already a well-formed UUID; a user-supplied
string would need encoding before reaching a path segment.

---

## fn createNote

**Identification** — exported function
`export function createNote(config: DaemonConfig, input: CreateNote, signal?: AbortSignal): Promise<Note>`;
marker `// md:fn createNote`.

**Code** — complete and verbatim:

```ts
// md:fn createNote
export function createNote(
  config: DaemonConfig,
  input: CreateNote,
  signal?: AbortSignal,
): Promise<Note> {
  return request<Note>(config, "/notes", {
    method: "POST",
    body: input,
    signal,
  });
}
```

**What it does** — `POST /notes`. Takes a `CreateNote`, **not** a `Note`: the daemon
assigns the id, both timestamps, the version vector and the `sort_key` computed by
`ordering::place_new_note`. Returns the created note as the daemon stored it, which is the
only way to learn the assigned id.

Rejects with status 422 when the body fails `format::check_body` — the daemon's body-format
limits are enforced server-side, and this client does not pre-validate them.

**Dependencies** —
- `request` — transport; expects: it sets `Content-Type: application/json` because a body
  is present.
- `CreateNote`, `Note` — request and response shapes; expects: `CreateNote` stays a strict
  subset, so adding a required field to `Note` does not silently become a required field
  here.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — the create and update shapes are deliberately different types. Do
not unify them.

---

## fn updateNote

**Identification** — exported function
`export function updateNote(config: DaemonConfig, note: Note, signal?: AbortSignal): Promise<Note>`;
marker `// md:fn updateNote`.

**Code** — complete and verbatim:

```ts
// md:fn updateNote
export function updateNote(
  config: DaemonConfig,
  note: Note,
  signal?: AbortSignal,
): Promise<Note> {
  return request<Note>(config, `/notes/${note.id}`, {
    method: "PUT",
    body: note,
    signal,
  });
}
```

**What it does** — `PUT /notes/:id` with the **whole** note. This is a replacement, not a
patch: the daemon deserializes the body into a full `Note`, overrides `id` from the path
and `updated_at` from its own clock, reconciles a notebook move through
`ordering::reconcile_notebook_move`, and stores the rest as sent.

Two consequences that matter:

- **Read, modify, write.** Sending a partially-populated object clears the omitted fields.
  TypeScript enforces this — `Note` has no optional members — which is the main reason the
  interface is declared without them.
- **Echo `vv` and `last_writer` unchanged.** They are the daemon's conflict-resolution
  metadata. Rewriting them corrupts merge behaviour with no error on either side.

The id comes from `note.id`, not a separate parameter, so the path and body can never
disagree.

**Dependencies** —
- `request` — transport; expects: it serializes the body with `JSON.stringify`, preserving
  `null` fields (which the daemon needs to distinguish from absent ones).
- `Note` — the full replacement body; expects: every field present, `vv` untouched.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — `is_pinned`, `is_starred` and `sort_key` are not honoured here.
They have dedicated endpoints; changing them in a `PUT` body is silently ignored.

---

## fn deleteNote

**Identification** — exported function
`export function deleteNote(config: DaemonConfig, id: Uuid, signal?: AbortSignal): Promise<void>`;
marker `// md:fn deleteNote`.

**Code** — complete and verbatim:

```ts
// md:fn deleteNote
export function deleteNote(
  config: DaemonConfig,
  id: Uuid,
  signal?: AbortSignal,
): Promise<void> {
  return request<void>(config, `/notes/${id}`, { method: "DELETE", signal });
}
```

**What it does** — `DELETE /notes/:id`. The delete is a **tombstone**: the daemon sets
`deleted_at` and broadcasts a `note_delete` change so peers can order the deletion against
concurrent edits. The note stops being readable through `getNote` but is not erased.

Typed `Promise<void>` because the response carries no body. `request` handles that by
returning `undefined as T`; the cast is localized there and not repeated here.

**Dependencies** —
- `request` — transport; expects: it returns `undefined` for an empty or 204 response
  rather than attempting to parse an empty body.
- `Uuid` — the parameter shape.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — a tombstone is authoritative. Drop the note from local state on
success; do not refetch to confirm, because the refetch is a 404 by design.

---

## fn listStarredNotes

**Identification** — exported function
`export function listStarredNotes(config: DaemonConfig, signal?: AbortSignal): Promise<Note[]>`;
marker `// md:fn listStarredNotes`.

**Code** — complete and verbatim:

```ts
// md:fn listStarredNotes
export function listStarredNotes(
  config: DaemonConfig,
  signal?: AbortSignal,
): Promise<Note[]> {
  return request<Note[]>(config, "/notes/starred", { signal });
}
```

**What it does** — `GET /notes/starred`. Returns a **bare array**, not a `Page<Note>`: the
daemon does not paginate this route. That asymmetry with `listNotes` is a property of the
daemon's API, not an oversight here, and the return type states it.

The route is registered after `/notes/:id` in the daemon's router but matches first because
`starred` is a literal segment; there is no risk of it being read as a note id.

**Dependencies** —
- `request` — transport.
- `Note` — the element type of the response array.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — an unpaginated route can return an unbounded array. For a
single-user local daemon that is acceptable; a UI that renders it should still virtualize.

---

## fn searchNotes

**Identification** — exported function
`export function searchNotes(config: DaemonConfig, params: SearchParams, signal?: AbortSignal): Promise<Note[]>`;
marker `// md:fn searchNotes`.

**Code** — complete and verbatim:

```ts
// md:fn searchNotes
export function searchNotes(
  config: DaemonConfig,
  params: SearchParams,
  signal?: AbortSignal,
): Promise<Note[]> {
  return request<Note[]>(config, "/search", { query: { ...params }, signal });
}
```

**What it does** — `GET /search` with every provided filter as a query parameter. `params`
is spread into the query bag so an absent filter is simply absent — `buildUrl` drops
`undefined` values — while an explicit `false` is sent as `"false"`, which the daemon
distinguishes from "unset".

**The failure mode that matters.** When the daemon has no search index configured, this
route answers `503` with the plain-text body `search unavailable` — not a JSON error
envelope. `readErrorMessage` falls back to raw text, so the thrown `DaemonError` carries
`status === 503` and that message. A UI must distinguish it from an empty result set:
"search is not available on this daemon" and "nothing matched" are different statements,
and only the status code separates them.

**Dependencies** —
- `request` — transport; expects: `buildUrl` percent-encodes the free-text `q`, so a term
  containing `&` or `#` cannot inject an extra parameter.
- `SearchParams` — the filter shape; expects: its field names match the daemon's
  `SearchParams` deserializer exactly, since they become query keys verbatim.
- `Note` — the element type of the response array.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — the spread is safe because `SearchParams` has no nested objects;
every value is a scalar that `String()` renders faithfully.

---

## fn listNoteTags

**Identification** — exported function
`export function listNoteTags(config: DaemonConfig, id: Uuid, signal?: AbortSignal): Promise<Tag[]>`;
marker `// md:fn listNoteTags`.

**Code** — complete and verbatim:

```ts
// md:fn listNoteTags
export function listNoteTags(
  config: DaemonConfig,
  id: Uuid,
  signal?: AbortSignal,
): Promise<Tag[]> {
  return request<Tag[]>(config, `/notes/${id}/tags`, { signal });
}
```

**What it does** — `GET /notes/:id/tags`. Returns the tags attached to one note.
Tag membership is a separate entity on the wire (`NoteTagChange`), not a field of `Note`,
which is why it needs its own request rather than being read off a note already in hand.

**Dependencies** —
- `request` — transport.
- `Tag`, `Uuid` — response element and parameter shapes.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — tag changes arrive on the change feed as `note_tag_add` /
`note_tag_remove`, never as a `note_update`. A listener watching only `note_*` misses them.

---

## fn setNoteStarred

**Identification** — exported function
`export function setNoteStarred(config: DaemonConfig, id: Uuid, starred: boolean, signal?: AbortSignal): Promise<Note>`;
marker `// md:fn setNoteStarred`.

**Code** — complete and verbatim:

```ts
// md:fn setNoteStarred
export function setNoteStarred(
  config: DaemonConfig,
  id: Uuid,
  starred: boolean,
  signal?: AbortSignal,
): Promise<Note> {
  return request<Note>(config, `/notes/${id}/star`, {
    method: starred ? "POST" : "DELETE",
    signal,
  });
}
```

**What it does** — `POST /notes/:id/star` to star, `DELETE /notes/:id/star` to unstar. The
daemon models the flag as a sub-resource — creating it stars, removing it unstars — so a
boolean parameter maps to a method choice rather than a request body. Collapsing the two
routes behind one boolean keeps that encoding out of every call site.

Returns the updated `Note`, so a caller can replace its local copy without a refetch.

**Dependencies** —
- `request` — transport; expects: no `Content-Type` is set, since there is no body.
- `Note`, `Uuid` — response and parameter shapes.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — writing `is_starred` through `updateNote` does nothing. This is the
only route that changes it.

---

## fn setNotePinned

**Identification** — exported function
`export function setNotePinned(config: DaemonConfig, id: Uuid, pinned: boolean, signal?: AbortSignal): Promise<Note>`;
marker `// md:fn setNotePinned`.

**Code** — complete and verbatim:

```ts
// md:fn setNotePinned
export function setNotePinned(
  config: DaemonConfig,
  id: Uuid,
  pinned: boolean,
  signal?: AbortSignal,
): Promise<Note> {
  return request<Note>(config, `/notes/${id}/pin`, {
    method: pinned ? "POST" : "DELETE",
    signal,
  });
}
```

**What it does** — `POST /notes/:id/pin` to pin, `DELETE /notes/:id/pin` to unpin. Same
sub-resource encoding as `setNoteStarred`, applied to the independent `is_pinned` flag: a
note may be pinned, starred, both or neither, and the two routes never interact.

Returns the updated `Note`.

**Dependencies** —
- `request` — transport; expects: no `Content-Type` is set, since there is no body.
- `Note`, `Uuid` — response and parameter shapes.

**Used by** — no call site yet; part of the API surface this scaffolding establishes.

**Repeated context** — writing `is_pinned` through `updateNote` does nothing. This is the
only route that changes it.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally. Download or generate the graph for this exact
commit before refreshing EXTRACTED relationships; local Graphify is never required to use
this companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `listNotes` — defined here; the only endpoint with a current call site (INFERRED)
- `updateNote` — defined here; the whole-object write path (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/api/http.ts` — supplies `request`, the single transport entry point (INFERRED)
- `src/api/config.ts` — supplies `DaemonConfig` (INFERRED)
- `src/api/types.ts` — supplies every request and response shape (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/App.tsx` — calls `listNotes` (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- Every function takes `DaemonConfig` first and an optional `AbortSignal` last.
- No function inspects an HTTP status; a rejection is the only failure signal.
- `updateNote` sends a complete `Note`; there is no partial-update path.
- `is_pinned`, `is_starred` and `sort_key` change only through their dedicated routes.
- `listNotes` is paginated; `listStarredNotes` and `searchNotes` are not.
- This module holds no state and caches nothing.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `listNotes` function | `// md:fn listNotes` |
| 3 | `getNote` function | `// md:fn getNote` |
| 4 | `createNote` function | `// md:fn createNote` |
| 5 | `updateNote` function | `// md:fn updateNote` |
| 6 | `deleteNote` function | `// md:fn deleteNote` |
| 7 | `listStarredNotes` function | `// md:fn listStarredNotes` |
| 8 | `searchNotes` function | `// md:fn searchNotes` |
| 9 | `listNoteTags` function | `// md:fn listNoteTags` |
| 10 | `setNoteStarred` function | `// md:fn setNoteStarred` |
| 11 | `setNotePinned` function | `// md:fn setNotePinned` |
