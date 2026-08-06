# `src/components/NoteGrid.test.ts` — unit tests for the pinned/unpinned split

Self-contained companion for `src/components/NoteGrid.test.ts`. It documents **every code block
of the source file, in source order, with its complete code embedded** — a reader with only this
file must be able to understand and modify the module without opening anything else, so
project-wide conventions are deliberately re-explained here (hyper-redundancy is intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here; grep it
in either direction. Each block section covers, in this fixed order: **Identification**,
**Code**, **What it does**, **Dependencies**, **Used by**, **Repeated context**.

---

## Overview

**Identification** — file-level block: the imports. Marker `// md:Overview`.

**Code** — complete and verbatim:

```ts
// md:Overview
import { expect, test } from "vitest";

import type { Note } from "../api/types";
import { INBOX_NOTEBOOK_ID } from "../api/types";
import { partitionByPin } from "./NoteGrid";
```

**What it does** — brings in the runner API, the wire shape the fixture must satisfy, a real
notebook identifier and the single unit under test.

**Why only `partitionByPin` and not `NoteGrid`.** `NoteGrid` is a component, and exercising it
means rendering into a DOM that `vite.config.ts` does not provide — `environment: "node"`. Giving
this repository one means adding `jsdom` or `happy-dom` and a component-testing library, which is
a tooling decision for the maintainer, not a side effect of wanting assertions. `partitionByPin`
is exported from `NoteGrid.tsx` for exactly this reason: it holds the only behaviour in the file
worth pinning, and it is pure.

The `Note` import is **type-only** and `INBOX_NOTEBOOK_ID` is a value import, so they are two
statements rather than one mixed one. `verbatimModuleSyntax` makes that distinction load-bearing
rather than stylistic.

**Dependencies** —
- `expect`, `test` (from `vitest`) — the runner API; expects: `test` registers a top-level case.
- `Note` (type-only, from `../api/types`) — expects: every required field is listed in the
  fixture, so adding a field to the wire type breaks this file at compile time rather than at run
  time. That is the intended failure.
- `INBOX_NOTEBOOK_ID` (from `../api/types`) — a real UUID constant rather than an invented one.
- `partitionByPin` (from `./NoteGrid`) — the unit under test.

**Used by** — every block below.

**Repeated context** — importing `./NoteGrid` also pulls in two CSS Modules and `./NoteCard`.
Vitest does not process CSS by default, so those imports resolve to proxies and cost nothing;
that is why a test file may import a `.tsx` module without a DOM.

---

## fn note

**Identification** — local helper `note(id: string, pinned: boolean): Note`. Marker `// md:fn note`.

**Code** — complete and verbatim:

```ts
// md:fn note
function note(id: string, pinned: boolean): Note {
  return {
    id,
    title: id,
    body: "",
    notebook_id: INBOX_NOTEBOOK_ID,
    is_todo: false,
    todo_due: null,
    todo_completed: null,
    created_at: "2026-08-05T09:00:00Z",
    updated_at: "2026-08-05T09:00:00Z",
    deleted_at: null,
    alias: null,
    bookmarks: [],
    links: [],
    vv: {},
    last_writer: "test",
    is_pinned: pinned,
    is_starred: false,
    sort_key: 0,
  };
}
```

**What it does** — builds a complete `Note` from the only two fields these tests care about.

**It is spelled out in full, with no cast and no `Partial<Note>`.** A `as Note` cast would make
the fixture compile forever, including after `keeplin-core` adds a field this frontend must
mirror. Written out, adding a required field to `src/api/types.ts` fails `npm run typecheck` here
and someone has to decide what the new field's test value is. The verbosity is the mechanism.

`title` is set to `id` so a failing assertion names the note that moved rather than reporting two
indistinguishable objects.

The parameter is `pinned`, not `is_pinned`: it is a local argument, and only the wire field keeps
the `snake_case` that `serde` emits.

**Dependencies** — `Note` and `INBOX_NOTEBOOK_ID` from `../api/types`.

**Used by** — all three test cases below.

**Repeated context** — timestamps are strings on the wire, never `Date`. `sort_key` exists and is
the daemon's business; nothing in this repository sorts by it.

---

## fn partition_by_pin_preserves_the_daemon_order_within_each_group

**Identification** — top-level `test(...)` case. Marker
`// md:fn partition_by_pin_preserves_the_daemon_order_within_each_group`.

**Code** — complete and verbatim:

```ts
// md:fn partition_by_pin_preserves_the_daemon_order_within_each_group
test("partition_by_pin_preserves_the_daemon_order_within_each_group", () => {
  const { pinned, rest } = partitionByPin([
    note("a", false),
    note("b", true),
    note("c", false),
    note("d", true),
  ]);
  expect(pinned.map((entry) => entry.id)).toEqual(["b", "d"]);
  expect(rest.map((entry) => entry.id)).toEqual(["a", "c"]);
});
```

**What it does** — pins both halves of the contract at once: which group each note lands in, and
that the daemon's relative order survives inside each group.

The input **interleaves** pinned and unpinned notes rather than grouping them. A fixture ordered
`[pinned, pinned, rest, rest]` would pass even for an implementation that sorted, reversed or
partitioned by index, so it would assert almost nothing. Interleaving is what makes the assertion
discriminating.

Identifiers are compared, not note objects: `toEqual` on the objects would still pass, but a
failure would print four full `Note` records to find one swapped letter.

**Dependencies** — `partitionByPin`; expects: it filters twice over the input, so within-group
order is the input order.

**Used by** — nothing; test cases are leaves.

**Repeated context** — ordering is the daemon's decision. `NoteGrid.tsx` never sorts, and this
test is what stops someone from adding a sort there "to make pinned notes tidier".

---

## fn partition_by_pin_places_every_note_in_exactly_one_group

**Identification** — top-level `test(...)` case. Marker
`// md:fn partition_by_pin_places_every_note_in_exactly_one_group`.

**Code** — complete and verbatim:

```ts
// md:fn partition_by_pin_places_every_note_in_exactly_one_group
test("partition_by_pin_places_every_note_in_exactly_one_group", () => {
  const notes = [note("a", true), note("b", false), note("c", true)];
  const { pinned, rest } = partitionByPin(notes);
  expect(pinned.length + rest.length).toBe(notes.length);
  expect([...pinned, ...rest].map((entry) => entry.id).sort()).toEqual([
    "a",
    "b",
    "c",
  ]);
});
```

**What it does** — states the conservation invariant directly: nothing is dropped and nothing is
duplicated.

The count assertion alone would not do it — dropping `a` and duplicating `c` keeps the total at
three. Collecting the identifiers and sorting them catches that, and sorting is what makes the
assertion independent of the ordering the previous test already covers. The two tests overlap in
inputs on purpose and fail for different reasons: one for a misplaced note, one for a lost one.

This is the invariant a reader of `NoteGrid.tsx` is asked to check at a glance, because the two
filter predicates are literal negations of each other. This file checks it mechanically instead.

**Dependencies** — `partitionByPin`; expects: `is_pinned` is a plain boolean, so the two
predicates genuinely partition rather than leaving a third case.

**Used by** — nothing; test cases are leaves.

**Repeated context** — a note lost between the two groups would simply vanish from the screen
with no error anywhere, which is why this is asserted rather than reasoned about.

---

## fn partition_by_pin_returns_two_empty_groups_for_an_empty_page

**Identification** — top-level `test(...)` case. Marker
`// md:fn partition_by_pin_returns_two_empty_groups_for_an_empty_page`.

**Code** — complete and verbatim:

```ts
// md:fn partition_by_pin_returns_two_empty_groups_for_an_empty_page
test("partition_by_pin_returns_two_empty_groups_for_an_empty_page", () => {
  expect(partitionByPin([])).toEqual({ pinned: [], rest: [] });
});
```

**What it does** — pins the empty case, which is a real state and not a theoretical one: it is
what a first run against a fresh daemon returns, and what a search that matches nothing produces.

It asserts the whole returned object rather than two lengths, so an implementation that returned
`undefined` for one group — plausible from a `reduce` with a wrong seed — fails here instead of
throwing further up in `NoteGrid`.

**Dependencies** — `partitionByPin`; expects: both keys are always present, even when empty.

**Used by** — nothing; test cases are leaves.

**Repeated context** — `src/App.tsx` renders an explicit empty state before it reaches the grid,
so this path is not what the user normally sees; it still must not throw.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2; CI
publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the same
ignored `graphify-out/` layout locally. Download or generate the graph for this exact commit
before refreshing EXTRACTED relationships; local Graphify is never required to use this
companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- none — a test file defines no symbol other modules reference (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/components/NoteGrid.tsx` — the module under test (INFERRED)
- `src/api/types.ts` — supplies the `Note` shape and `INBOX_NOTEBOOK_ID` (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- none — test files are entry points, never imported (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- Tests are top-level `test(...)` calls; no `describe` container.
- Test names are `snake_case` sentences stating the asserted rule.
- The fixture is a complete `Note`, never a cast or a `Partial`, so wire-type growth breaks
  compilation here.
- Group membership is asserted from an interleaved input, never a pre-grouped one.
- The file runs under the `node` Vitest environment; nothing here may touch the DOM.
- The component itself is not rendered here, and this file does not claim it is covered.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `note` fixture builder | `// md:fn note` |
| 3 | within-group order test | `// md:fn partition_by_pin_preserves_the_daemon_order_within_each_group` |
| 4 | conservation test | `// md:fn partition_by_pin_places_every_note_in_exactly_one_group` |
| 5 | empty-page test | `// md:fn partition_by_pin_returns_two_empty_groups_for_an_empty_page` |
