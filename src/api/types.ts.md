# `src/api/types.ts` — the daemon's JSON wire shapes, mirrored in TypeScript

Self-contained companion for `src/api/types.ts`. It documents **every code block of the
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
first marker in the source is `// md:Uuid`. What follows is the module-level orientation
that an `Overview` block would otherwise carry.

`types.ts` is the single place where this repository states what the Keeplin daemon puts
on the wire. It is **types only**: it compiles to almost nothing, performs no I/O, and
imports nothing, which is what lets every other module depend on it without creating a
cycle. Every field name is `snake_case` because these shapes are produced by `serde` in
`keeplin-core`, and `serde` uses the Rust field names verbatim — no `rename_all` is
applied to `Note`, `Notebook`, `Tag` or `Resource`. Renaming a field to `camelCase` here
would compile cleanly and then silently read `undefined` at runtime, which is the single
most likely way for this file to be wrong.

The mapping from Rust to TypeScript follows four fixed rules, applied without exception:

| Rust | TypeScript | Why |
|---|---|---|
| `Uuid` | `string` | JSON carries the hyphenated form |
| `DateTime<Utc>` | `string` | RFC 3339, never a `Date` — parsing is the caller's choice |
| `Option<T>` on a serialized field | `T \| null` | `serde` emits `null`, not an absent key |
| `#[serde(skip_serializing_if = "Option::is_none")]` | `field?: T` | the key really can be absent |

The distinction in the last two rows is load-bearing: `Note.deleted_at` is always present
and may be `null`, whereas `NoteLink.target_note_id` may be missing entirely. Collapsing
them into one form makes `exactOptionalPropertyTypes` reject correct code, or lets
incorrect code through.

---

## Uuid

**Identification** — exported type alias `export type Uuid = string`; marker `// md:Uuid`.

**What it does** — Names the string form of a `uuid::Uuid` as it appears in JSON: 36
characters, lowercase hexadecimal, hyphenated. The alias buys no validation — it is
documentation at the type level, so a signature reads `id: Uuid` rather than `id: string`
and a reader knows which strings are interchangeable.

**Code** — complete and verbatim:

```ts
// md:Uuid
export type Uuid = string;
```

**Dependencies** — none.

**Used by** — every entity type in this module; every `id` parameter in `notes.ts` and
`notebooks.ts`.

**Repeated context** — the daemon never emits a braced or uppercase UUID; do not
normalize on the client.

---

## Timestamp

**Identification** — exported type alias `export type Timestamp = string`; marker
`// md:Timestamp`.

**Code** — complete and verbatim:

```ts
// md:Timestamp
export type Timestamp = string;
```

**What it does** — Names the string form of a `chrono::DateTime<Utc>`: RFC 3339 with a
`Z` offset, as produced by `chrono`'s `Serialize`. Deliberately **not** `Date`. JSON has
no date type, so a `Date` here would be a lie about what `JSON.parse` returns, and every
round-trip through `updateNote` would have to re-serialize it. Callers that need calendar
arithmetic construct a `Date` at the point of use.

**Dependencies** — none.

**Used by** — `Note`, `Notebook`, `Tag`, `Resource`, `Deletion`, `NoteTagChange`,
`CreateNote`, `SearchParams`.

**Repeated context** — comparing two `Timestamp` values lexicographically is a correct
chronological comparison **only** because the daemon always emits the same UTC
`Z`-suffixed format; that is a property of the producer, not of the type.

---

## VersionVector

**Identification** — exported type alias
`export type VersionVector = Record<string, number>`; marker `// md:VersionVector`.

**Code** — complete and verbatim:

```ts
// md:VersionVector
export type VersionVector = Record<string, number>;
```

**What it does** — Mirrors `keeplin_core::storage::note_log::VersionVector`, which is a
`BTreeMap<String, u64>`: device identifier to that device's monotonic counter. Serializes
as a plain JSON object. The client treats it as opaque — it is carried back unmodified in
`updateNote` so the daemon can resolve concurrent edits. Rewriting, truncating or
dropping keys on the client would corrupt conflict resolution silently, with no type
error and no HTTP error.

**Dependencies** — none.

**Used by** — `Note`, `Notebook`, `Tag`, `Resource`, `Deletion`, `NoteTagChange`.

**Repeated context** — `u64` exceeds `Number.MAX_SAFE_INTEGER`. Real counters are edit
counts and will not approach 2^53, but any client-side arithmetic on these values is
unsafe by construction; there is none, and there should be none.

---

## LinkSource

**Identification** — exported union type
`export type LinkSource = "Content" | "Manual"`; marker `// md:LinkSource`.

**Code** — complete and verbatim:

```ts
// md:LinkSource
export type LinkSource = "Content" | "Manual";
```

**What it does** — Mirrors `keeplin_core::links::LinkSource`, a fieldless Rust enum.
`serde` serializes such an enum as the bare variant name in PascalCase, so the strings
are `"Content"` and `"Manual"` — not lowercase. `Content` means the link was derived from
the note body; `Manual` means a caller added it explicitly through
`POST /notes/:id/links`.

**Dependencies** — none.

**Used by** — `NoteLink.source`.

**Repeated context** — fieldless Rust enums serialize PascalCase; internally tagged enums
(`Change`) use whatever `rename_all` their `#[serde(tag = …)]` attribute specifies. The
two conventions differ inside the same wire format, so neither can be assumed from the
other.

---

## Bookmark

**Identification** — exported interface `Bookmark`; marker `// md:Bookmark`.

**Code** — complete and verbatim:

```ts
// md:Bookmark
export interface Bookmark {
  number: number;
  text: string;
  alias: string;
}
```

**What it does** — Mirrors `keeplin_core::links::Bookmark`: a numbered anchor inside a
note body, carrying the anchor text and the alias it resolves to. `number` is a Rust
`u32` and is 1-based in practice. The client renders these; it never synthesizes them,
because the daemon derives them from the body on write.

**Dependencies** — none.

**Used by** — `Note.bookmarks`.

**Repeated context** — none.

---

## NoteLink

**Identification** — exported interface `NoteLink`; marker `// md:NoteLink`.

**Code** — complete and verbatim:

```ts
// md:NoteLink
export interface NoteLink {
  source: LinkSource;
  raw: string;
  target_note_id?: Uuid;
}
```

**What it does** — Mirrors `keeplin_core::links::NoteLink`: one outbound reference from a
note. `raw` is the reference exactly as written; `target_note_id` is the resolved note, if
resolution succeeded. `target_note_id` is declared **optional rather than nullable**
because the Rust field carries `#[serde(skip_serializing_if = "Option::is_none")]`: an
unresolved link omits the key entirely rather than sending `null`. Declaring it
`Uuid | null` would make `"target_note_id" in link` the only correct emptiness test while
the type claimed otherwise.

**Dependencies** —
- `LinkSource` — classifies where the link came from; expects: the PascalCase variant
  strings the daemon emits.
- `Uuid` — the resolved target; expects: hyphenated lowercase form.

**Used by** — `Note.links`.

**Repeated context** — an unresolved link is a normal state, not an error: aliases resolve
lazily and a note may reference a target that does not exist yet.

---

## Note

**Identification** — exported interface `Note`; marker `// md:Note`.

**Code** — complete and verbatim:

```ts
// md:Note
export interface Note {
  id: Uuid;
  title: string;
  body: string;
  notebook_id: Uuid;
  is_todo: boolean;
  todo_due: Timestamp | null;
  todo_completed: Timestamp | null;
  created_at: Timestamp;
  updated_at: Timestamp;
  deleted_at: Timestamp | null;
  alias: string | null;
  bookmarks: Bookmark[];
  links: NoteLink[];
  vv: VersionVector;
  last_writer: string;
  is_pinned: boolean;
  is_starred: boolean;
  sort_key: number;
}
```

**What it does** — Mirrors `keeplin_core::models::Note`, the daemon's primary entity and
the exact JSON body that `PUT /notes/:id` expects back. Every field is present in the
response, so none is declared optional; the nullable ones are `T | null`.

Field semantics that are not obvious from the names:

- `notebook_id` — the nil UUID (`INBOX_NOTEBOOK_ID`) means "the inbox". The daemon
  deserializes a missing or null value to nil, so a note is never notebook-less.
- `is_todo` / `todo_due` / `todo_completed` — a note is a to-do when `is_todo` is true;
  `todo_completed` is the completion instant, so `todo_completed !== null` is "done".
- `vv` / `last_writer` — conflict-resolution metadata. Carry them back unmodified.
- `sort_key` — the manual ordering position within a notebook, changed only through
  `PUT /notes/:id/sort-key`, never by writing the whole note.
- `is_pinned` / `is_starred` — changed only through their dedicated endpoints; the daemon
  ignores them on a plain update.

**Dependencies** —
- `Uuid`, `Timestamp`, `VersionVector` — field types; expects: the wire encodings
  documented in their own blocks.
- `Bookmark`, `NoteLink` — derived body metadata; expects: the daemon recomputes both on
  write, so a client-supplied value is discarded rather than honoured.

**Used by** — `Change` (`note_create`, `note_update`); `listNotes`, `getNote`,
`createNote`, `updateNote`, `listStarredNotes`, `searchNotes`, `setNoteStarred`,
`setNotePinned` in `notes.ts`; `listNotesInNotebook` in `notebooks.ts`; `App`.

**Repeated context** — `PUT /notes/:id` takes a **whole** `Note`, not a patch. Read,
modify, write. Sending a partially-populated object clears the omitted fields, and
nothing on either side reports it.

---

## Notebook

**Identification** — exported interface `Notebook`; marker `// md:Notebook`.

**Code** — complete and verbatim:

```ts
// md:Notebook
export interface Notebook {
  id: Uuid;
  title: string;
  created_at: Timestamp;
  updated_at: Timestamp;
  deleted_at: Timestamp | null;
  alias: string | null;
  vv: VersionVector;
  last_writer: string;
}
```

**What it does** — Mirrors `keeplin_core::models::Notebook`. A flat titled container for
notes: no nesting, no parent pointer. `alias` is the optional human-readable identifier
used by `/links/resolve`, and is `string | null` because `serde` emits it as `null` when
unset.

**Dependencies** —
- `Uuid`, `Timestamp`, `VersionVector` — field types; expects: the wire encodings
  documented in their own blocks.

**Used by** — `Change` (`notebook_create`, `notebook_update`); `listNotebooks`,
`getNotebook`, `createNotebook`, `updateNotebook` in `notebooks.ts`.

**Repeated context** — as with `Note`, `PUT /notebooks/:id` is a whole-object write.

---

## Tag

**Identification** — exported interface `Tag`; marker `// md:Tag`.

**Code** — complete and verbatim:

```ts
// md:Tag
export interface Tag {
  id: Uuid;
  title: string;
  created_at: Timestamp;
  updated_at: Timestamp;
  deleted_at: Timestamp | null;
  vv: VersionVector;
  last_writer: string;
  system: boolean;
}
```

**What it does** — Mirrors `keeplin_core::models::Tag`. `system` marks a tag the daemon
maintains itself; the UI must not offer to rename or delete one, since the daemon rejects
the attempt rather than silently ignoring it.

**Dependencies** —
- `Uuid`, `Timestamp`, `VersionVector` — field types; expects: the wire encodings
  documented in their own blocks.

**Used by** — `Change` (`tag_create`, `tag_update`); `listNoteTags` in `notes.ts`.

**Repeated context** — none.

---

## Resource

**Identification** — exported interface `Resource`; marker `// md:Resource`.

**Code** — complete and verbatim:

```ts
// md:Resource
export interface Resource {
  id: Uuid;
  note_id: Uuid;
  title: string;
  mime_type: string;
  file_name: string;
  size: number;
  duration_ms: number | null;
  dimensions: [number, number] | null;
  created_at: Timestamp;
  deleted_at: Timestamp | null;
  vv: VersionVector;
  last_writer: string;
}
```

**What it does** — Mirrors `keeplin_core::models::Resource`: metadata for a binary
attachment, never the bytes. `size` and `duration_ms` are Rust `u64`; `dimensions` is a
Rust tuple `(u32, u32)` and `serde` encodes a tuple as a **two-element JSON array**, which
is why it is typed `[number, number] | null` rather than an object. The bytes live behind
`GET /resources/:id/data`.

`note_id` defaults on the daemon side to the sentinel `SYSTEM_RESOURCE_NOTE_ID`
(`00000000-0000-0000-0000-000000000001`) for resources not attached to any note; that
sentinel is one greater than `INBOX_NOTEBOOK_ID` and the two are unrelated namespaces.

**Dependencies** —
- `Uuid`, `Timestamp`, `VersionVector` — field types; expects: the wire encodings
  documented in their own blocks.

**Used by** — `Change` (`resource_create`).

**Repeated context** — `size` is a `u64`. Files large enough to exceed
`Number.MAX_SAFE_INTEGER` are not reachable through this API, but the type is nominally
lossy and must not be used for arithmetic that assumes exactness.

---

## INBOX_NOTEBOOK_ID

**Identification** — exported constant
`export const INBOX_NOTEBOOK_ID: Uuid`; marker `// md:INBOX_NOTEBOOK_ID`.

**Code** — complete and verbatim:

```ts
// md:INBOX_NOTEBOOK_ID
export const INBOX_NOTEBOOK_ID: Uuid = "00000000-0000-0000-0000-000000000000";
```

**What it does** — Names the nil UUID that `Note.notebook_id` carries when a note is not
filed in any notebook. The daemon's `de_notebook_id` deserializer maps both a missing key
and an explicit null to `Uuid::nil()`, so "in the inbox" is always this exact value and
never `null` or `undefined`. Comparing against a hand-written zero string elsewhere would
work until someone reformatted it; this constant is the single spelling.

**Dependencies** —
- `Uuid` — the alias this constant is annotated with; expects: nothing at runtime.

**Used by** — reserved for the notebook filter in the note list; no current call site.

**Repeated context** — there is no `Notebook` row with this id. It is a sentinel, so
`getNotebook(config, INBOX_NOTEBOOK_ID)` is a 404 by design.

---

## Page

**Identification** — exported generic interface `Page<T>`; marker `// md:Page`.

**Code** — complete and verbatim:

```ts
// md:Page
export interface Page<T> {
  items: T[];
  next_page_token?: string;
}
```

**What it does** — Mirrors the daemon's `Page<T>` envelope: the current slice plus an
opaque continuation token. `next_page_token` is **optional rather than nullable** because
the Rust field carries `#[serde(skip_serializing_if = "Option::is_none")]` — the last page
omits the key. `next_page_token === undefined` is therefore the correct end-of-list test,
and a `null` check alone would loop forever.

**Dependencies** — none.

**Used by** — `listNotes` in `notes.ts`; `listNotebooks` in `notebooks.ts`.

**Repeated context** — the token is opaque. Do not parse, compare or construct it.

---

## Pagination

**Identification** — exported interface `Pagination`; marker `// md:Pagination`.

**Code** — complete and verbatim:

```ts
// md:Pagination
export interface Pagination {
  page_size?: number | undefined;
  page_token?: string | undefined;
}
```

**What it does** — The request half of the paging protocol, sent as query parameters.
Both fields are declared `?: T | undefined` rather than plain `?: T` so that a caller may
pass an explicitly-`undefined` value through — required under
`exactOptionalPropertyTypes`, which this repository enables. `listNotes` forwards both
straight into the query builder, which drops `undefined` values, so an empty object means
"daemon defaults".

**Dependencies** — none.

**Used by** — `listNotes` in `notes.ts`; `listNotebooks` in `notebooks.ts`.

**Repeated context** — `exactOptionalPropertyTypes` distinguishes "absent" from "present
and undefined". Interfaces whose values are forwarded rather than read must spell
`| undefined` explicitly.

---

## CreateNote

**Identification** — exported interface `CreateNote`; marker `// md:CreateNote`.

**Code** — complete and verbatim:

```ts
// md:CreateNote
export interface CreateNote {
  title: string;
  body?: string;
  notebook_id?: Uuid;
  is_todo?: boolean;
  todo_due?: Timestamp | null;
}
```

**What it does** — Mirrors the daemon's `CreateNote` request body, which is **not** a
`Note`: only `title` is required, everything else has a `#[serde(default)]`. The daemon
constructs the rest — id, timestamps, version vector, and the `sort_key` computed by
`ordering::place_new_note`. Attempting to create a note by POSTing a full `Note` would
have those fields ignored, not honoured.

**Dependencies** —
- `Uuid`, `Timestamp` — field types; expects: the wire encodings documented in their own
  blocks.

**Used by** — `createNote` in `notes.ts`.

**Repeated context** — the create and update shapes are deliberately different types.
Do not unify them.

---

## SearchParams

**Identification** — exported interface `SearchParams`; marker `// md:SearchParams`.

**Code** — complete and verbatim:

```ts
// md:SearchParams
export interface SearchParams {
  q?: string;
  notebook?: Uuid;
  todo?: boolean;
  open?: boolean;
  starred?: boolean;
  pinned?: boolean;
  due_after?: Timestamp;
  due_before?: Timestamp;
  updated_after?: Timestamp;
  updated_before?: Timestamp;
  limit?: number;
}
```

**What it does** — The query string accepted by `GET /search`. Every field is optional and
every field is a filter: omitting one widens the result set. `q` is the free-text term;
`open` narrows `todo` to incomplete items; the four timestamp bounds are inclusive
half-open ranges applied to `todo_due` and `updated_at` respectively.

`GET /search` answers `503 Service Unavailable` when the daemon was built or configured
without its search index. That is a normal deployment state, not a fault, and the UI must
distinguish it from "no results".

**Dependencies** —
- `Uuid`, `Timestamp` — field types; expects: the wire encodings documented in their own
  blocks.

**Used by** — `searchNotes` in `notes.ts`.

**Repeated context** — this interface is spread into the query builder, which drops
`undefined` values, so an absent filter never reaches the daemon as an empty parameter.

---

## Deletion

**Identification** — exported interface `Deletion`; marker `// md:Deletion`.

**Code** — complete and verbatim:

```ts
// md:Deletion
export interface Deletion {
  id: Uuid;
  deleted_at: Timestamp;
  vv: VersionVector;
  last_writer: string;
}
```

**What it does** — The payload shared by every `*_delete` variant of `Change`. Keeplin
deletes are **tombstones**, not removals: the daemon broadcasts the id, the deletion
instant and the conflict-resolution metadata so peers can order the delete against
concurrent edits. Factoring the shape out of `Change` keeps the five delete variants from
drifting apart field by field.

**Dependencies** —
- `Uuid`, `Timestamp`, `VersionVector` — field types; expects: the wire encodings
  documented in their own blocks.

**Used by** — `Change`.

**Repeated context** — a tombstone is authoritative. On receiving one, drop the entity
from local state rather than refetching it; the refetch would 404.

---

## NoteTagChange

**Identification** — exported interface `NoteTagChange`; marker `// md:NoteTagChange`.

**Code** — complete and verbatim:

```ts
// md:NoteTagChange
export interface NoteTagChange {
  note_id: Uuid;
  tag_id: Uuid;
  updated_at: Timestamp;
  vv: VersionVector;
  last_writer: string;
}
```

**What it does** — The payload shared by the `note_tag_add` and `note_tag_remove` variants
of `Change`: which note, which tag, when, and the conflict-resolution metadata. The
note–tag relation is its own entity on the wire, so tagging a note does not produce a
`note_update` frame and a listener that watches only `note_*` will miss tag changes.

**Dependencies** —
- `Uuid`, `Timestamp`, `VersionVector` — field types; expects: the wire encodings
  documented in their own blocks.

**Used by** — `Change`.

**Repeated context** — none.

---

## Change

**Identification** — exported discriminated union `Change`; marker `// md:Change`.

**Code** — complete and verbatim:

```ts
// md:Change
export type Change =
  | ({ op: "note_create" } & { note: Note })
  | ({ op: "note_update" } & { note: Note })
  | ({ op: "note_delete" } & Deletion)
  | ({ op: "notebook_create" } & { notebook: Notebook })
  | ({ op: "notebook_update" } & { notebook: Notebook })
  | ({ op: "notebook_delete" } & Deletion)
  | ({ op: "tag_create" } & { tag: Tag })
  | ({ op: "tag_update" } & { tag: Tag })
  | ({ op: "tag_delete" } & Deletion)
  | ({ op: "note_tag_add" } & NoteTagChange)
  | ({ op: "note_tag_remove" } & NoteTagChange)
  | ({ op: "resource_create" } & { resource: Resource; data?: number[] })
  | ({ op: "resource_delete" } & Deletion);
```

**What it does** — Mirrors `keeplin_core::models::Change`, the event the daemon broadcasts
over `GET /ws` and accepts in a `POST /sync` batch. This is the repository's single most
compatibility-sensitive type: it is an internally-tagged `serde` enum
(`#[serde(tag = "op", rename_all = "snake_case")]`), so each frame is a flat JSON object
whose `op` key selects the variant and whose remaining keys are the variant's fields.

The union is written as `{ op: "…" } & Payload` intersections rather than inline object
literals so the shared `Deletion` and `NoteTagChange` payloads appear once. TypeScript
narrows on `op` exactly as it would for inline members, so `switch (change.op)` is
exhaustive and a newly-added daemon variant surfaces as a compile error at every
`switch` that lacks a `default`.

Two details are easy to get wrong. First, the daemon accepts `"create"`, `"update"` and
`"delete"` as `#[serde(alias)]`es for the three note variants when **reading**, but always
**writes** the `note_*` spellings; the aliases are a compatibility ramp for older clients
and are deliberately absent here. Second, `resource_create` may carry the file bytes
inline as `data`, a `Vec<u8>` that `serde_json` encodes as an array of numbers — it is
omitted when absent, so it is optional, and it can be very large.

**Dependencies** —
- `Note`, `Notebook`, `Tag`, `Resource` — entity payloads; expects: the field-for-field
  mirror documented in each block. A drift here is invisible to the compiler and shows up
  as `undefined` at runtime.
- `Deletion`, `NoteTagChange` — shared payloads; expects: the daemon keeps every
  `*_delete` variant field-identical, which is what makes one shared shape correct.
- `Uuid` — inside the shared payloads; expects: hyphenated lowercase form.

**Used by** — `ChangeOp`; `StreamFrame`; the change-feed listener in `events.ts`.

**Repeated context** — this type is one half of the `sync-change-envelope` cross-repo
contract. It is owned by `keeplin-core`; this file only mirrors it. Changing it here
without a matching change there is a silent break — see **Cross-repo contracts** below.

---

## ChangeOp

**Identification** — exported type alias `export type ChangeOp = Change["op"]`; marker
`// md:ChangeOp`.

**Code** — complete and verbatim:

```ts
// md:ChangeOp
export type ChangeOp = Change["op"];
```

**What it does** — The union of every discriminant string, derived from `Change` rather
than restated. Because it is derived, a variant added to `Change` widens `ChangeOp`
automatically and a hand-maintained lookup table keyed by `ChangeOp` becomes a compile
error until the new key is added — which is the point.

**Dependencies** —
- `Change` — the union it indexes; expects: `op` remains the discriminant key.

**Used by** — reserved for op-keyed dispatch tables; no current call site.

**Repeated context** — none.

---

## ResyncHint

**Identification** — exported interface `ResyncHint`; marker `// md:ResyncHint`.

**Code** — complete and verbatim:

```ts
// md:ResyncHint
export interface ResyncHint {
  type: "resync";
}
```

**What it does** — The out-of-band frame `{"type":"resync"}` that the daemon sends when a
socket falls too far behind and its broadcast receiver lags: the daemon has **dropped**
events it can no longer replay. It is not a `Change` and carries no `op` key, which is why
`StreamFrame` is a union rather than `Change` alone.

Receiving one means local state is now unreliable and must be refetched from scratch.
Ignoring it leaves the UI permanently stale with no error anywhere.

**Dependencies** — none.

**Used by** — `StreamFrame`; `isResyncHint`.

**Repeated context** — the daemon writes this frame from a hardcoded string literal on the
lag path, so it has no `op` key and never will.

---

## StreamFrame

**Identification** — exported union type
`export type StreamFrame = Change | ResyncHint`; marker `// md:StreamFrame`.

**Code** — complete and verbatim:

```ts
// md:StreamFrame
export type StreamFrame = Change | ResyncHint;
```

**What it does** — Everything that can arrive on the `/ws` socket. The two members are
distinguished by different key names (`op` versus `type`) rather than by a shared
discriminant, so TypeScript cannot narrow the union with a plain `switch`; `isResyncHint`
exists to do it.

**Dependencies** —
- `Change`, `ResyncHint` — the two frame families; expects: they stay structurally
  disjoint, i.e. no future `Change` variant gains a `type` key.

**Used by** — `isResyncHint`; `parseFrame` and `ChangeStreamHandlers.onFrame` in
`events.ts`.

**Repeated context** — none.

---

## fn isResyncHint

**Identification** — exported type guard
`export function isResyncHint(frame: StreamFrame): frame is ResyncHint`; marker
`// md:fn isResyncHint`.

**Code** — complete and verbatim:

```ts
// md:fn isResyncHint
export function isResyncHint(frame: StreamFrame): frame is ResyncHint {
  return "type" in frame && frame.type === "resync";
}
```

**What it does** — Narrows a `StreamFrame` to the resync hint. The `"type" in frame` test
comes first because `Change` has no `type` property at all: reading `frame.type` directly
would not compile, and testing only `frame.type === "resync"` would be an unsound
assertion. Total — returns `false` for every `Change`, never throws.

**Dependencies** —
- `StreamFrame`, `ResyncHint` — the input union and the narrowed target; expects: the two
  stay structurally disjoint, which is what makes the `in` test sufficient.

**Used by** — the change-feed consumer, to force a full refetch instead of applying an
incremental update.

**Repeated context** — this is the only place a `StreamFrame` may be narrowed; do not
inline the `in` test at call sites, or a future third frame family will need fixing in
many places instead of one.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally. Download or generate the graph for this exact
commit before refreshing EXTRACTED relationships; local Graphify is never required to use
this companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `Note` — defined here; referenced by `notes.ts`, `notebooks.ts`, `App.tsx` (INFERRED)
- `Change` — defined here; the discriminated union `events.ts` transports (INFERRED)
- `StreamFrame` — defined here; the frame union `parseFrame` returns (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- none — this module imports nothing, by design (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/api/notes.ts` — note endpoints; wire contract for request and response bodies (INFERRED)
- `src/api/notebooks.ts` — notebook endpoints; wire contract for request and response bodies (INFERRED)
- `src/api/events.ts` — change feed; consumes `StreamFrame` (INFERRED)
- `src/App.tsx` — renders `Note` values (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- Field names are `snake_case`, matching `serde`'s default field naming in `keeplin-core`.
- A serialized `Option<T>` is `T | null`; a field with `skip_serializing_if` is `?: T`.
  The two are not interchangeable.
- `Change` is internally tagged on `op` with `rename_all = "snake_case"`.
- `VersionVector` is opaque to the client and is echoed back unmodified.
- This module imports nothing, so no other module can create a cycle through it.

**Cross-repo contracts**

- `sync-change-envelope` — consumes the `Change` model owned by
  `keeplin-core::models::Change`. This repository mirrors the shape; it never defines it.
  A variant added, renamed or retired in `keeplin-core` must be mirrored here in the same
  logical change, because nothing mechanical connects the two sides.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | `Uuid` alias | `// md:Uuid` |
| 2 | `Timestamp` alias | `// md:Timestamp` |
| 3 | `VersionVector` alias | `// md:VersionVector` |
| 4 | `LinkSource` union | `// md:LinkSource` |
| 5 | `Bookmark` interface | `// md:Bookmark` |
| 6 | `NoteLink` interface | `// md:NoteLink` |
| 7 | `Note` interface | `// md:Note` |
| 8 | `Notebook` interface | `// md:Notebook` |
| 9 | `Tag` interface | `// md:Tag` |
| 10 | `Resource` interface | `// md:Resource` |
| 11 | `INBOX_NOTEBOOK_ID` constant | `// md:INBOX_NOTEBOOK_ID` |
| 12 | `Page<T>` interface | `// md:Page` |
| 13 | `Pagination` interface | `// md:Pagination` |
| 14 | `CreateNote` interface | `// md:CreateNote` |
| 15 | `SearchParams` interface | `// md:SearchParams` |
| 16 | `Deletion` interface | `// md:Deletion` |
| 17 | `NoteTagChange` interface | `// md:NoteTagChange` |
| 18 | `Change` union | `// md:Change` |
| 19 | `ChangeOp` alias | `// md:ChangeOp` |
| 20 | `ResyncHint` interface | `// md:ResyncHint` |
| 21 | `StreamFrame` union | `// md:StreamFrame` |
| 22 | `isResyncHint` type guard | `// md:fn isResyncHint` |
