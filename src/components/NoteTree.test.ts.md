# `src/components/NoteTree.test.ts` — unit tests for the tree's grouping rule

Self-contained companion for `src/components/NoteTree.test.ts`. It documents **every code block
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

import type { Note, Notebook } from "../api/types";
import { groupByNotebook } from "./NoteTree";
```

**What it does** — brings in the runner API, the two wire shapes the fixtures build, and the
single unit under test.

**Why only `groupByNotebook` and not `NoteTree`.** `NoteTree` is a component, and exercising it
means rendering into a DOM that `vite.config.ts` does not provide — `environment: "node"`. Giving
this repository one means adding `jsdom` or `happy-dom` and a component-testing library, which is
a tooling decision for the maintainer, not a side effect of wanting assertions. `groupByNotebook`
is exported from `NoteTree.tsx` for exactly this reason: it holds the only behaviour in the file
worth pinning, and it is pure.

**Dependencies** —
- `expect`, `test` (from `vitest`) — the runner API.
- `Note`, `Notebook` (type-only, from `../api/types`) — the fixture shapes.
- `groupByNotebook` (from `./NoteTree`) — the unit under test.

**Used by** — every block below.

**Repeated context** — importing `./NoteTree` also pulls in a CSS Module. Vitest does not process
CSS by default, so that import resolves to a proxy and costs nothing; that is why a test file may
import a `.tsx` module without a DOM.

---

## fn notebook

**Identification** — local helper `notebook(id: string): Notebook`. Marker `// md:fn notebook`.

**Code** — complete and verbatim:

```ts
// md:fn notebook
function notebook(id: string): Notebook {
  return {
    id,
    title: id,
    created_at: "2026-08-06T09:00:00Z",
    updated_at: "2026-08-06T09:00:00Z",
    deleted_at: null,
    alias: null,
    vv: {},
    last_writer: "test",
  };
}
```

**What it does** — builds a complete `Notebook` from the only field the grouping reads.

It is spelled out in full, with no cast and no `Partial<Notebook>`: a cast would compile forever,
including after `keeplin-core` adds a field this frontend must mirror. Written out, adding a
required field to `src/api/types.ts` fails `npm run typecheck` here and someone has to decide what
the new field's test value is. The verbosity is the mechanism.

`title` is set to `id` so a failing assertion names the notebook rather than printing two
indistinguishable records.

**Dependencies** — `Notebook` from `../api/types`.

**Used by** — all three test cases below.

**Repeated context** — timestamps are strings on the wire, never `Date`.

---

## fn note

**Identification** — local helper `note(id: string, notebookId: string): Note`. Marker
`// md:fn note`.

**Code** — complete and verbatim:

```ts
// md:fn note
function note(id: string, notebookId: string): Note {
  return {
    id,
    title: id,
    body: "",
    notebook_id: notebookId,
    is_todo: false,
    todo_due: null,
    todo_completed: null,
    created_at: "2026-08-06T09:00:00Z",
    updated_at: "2026-08-06T09:00:00Z",
    deleted_at: null,
    alias: null,
    bookmarks: [],
    links: [],
    vv: {},
    last_writer: "test",
    is_pinned: false,
    is_starred: false,
    sort_key: 0,
  };
}
```

**What it does** — builds a complete `Note` whose notebook can be chosen per fixture.

The parameter is `notebookId`, not `notebook_id`: it is a local argument, and only the wire field
keeps the `snake_case` that `serde` emits. The same rule appears in `NoteGrid.test.ts`, where the
argument is `pinned` and the field is `is_pinned`.

**Dependencies** — `Note` from `../api/types`.

**Used by** — the first and third test cases.

**Repeated context** — the same full-fixture rule as `notebook` above: no cast, no `Partial`.

---

## fn group_by_notebook_keeps_the_notebook_order_and_the_note_order

**Identification** — top-level `test(...)` case. Marker
`// md:fn group_by_notebook_keeps_the_notebook_order_and_the_note_order`.

**Code** — complete and verbatim:

```ts
// md:fn group_by_notebook_keeps_the_notebook_order_and_the_note_order
test("group_by_notebook_keeps_the_notebook_order_and_the_note_order", () => {
  const { groups } = groupByNotebook(
    [notebook("work"), notebook("home")],
    [note("a", "home"), note("b", "work"), note("c", "home")],
  );
  expect(groups.map((entry) => entry.notebook.id)).toEqual(["work", "home"]);
  expect(groups.map((entry) => entry.notes.map((held) => held.id))).toEqual([
    ["b"],
    ["a", "c"],
  ]);
});
```

**What it does** — pins order in both dimensions at once: groups follow the notebook list, and
notes follow the note list inside each group.

**The two orders are deliberately in conflict in the fixture.** Notebooks arrive as
`work, home`; the first note belongs to `home`. An implementation that grouped by first
appearance in the note list — a plausible `reduce` — would return `home, work` and fail the first
assertion. An implementation that sorted anything would fail the second. A fixture where both
orders agreed would pass for all three.

Identifiers are compared, not objects: `toEqual` on the records would still pass, but a failure
would print several full `Note` and `Notebook` values to find one swapped letter.

**Dependencies** — `groupByNotebook`, `notebook`, `note`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — ordering comes from the daemon. Neither `NoteTree` nor this test sorts.

---

## fn group_by_notebook_renders_a_notebook_with_no_notes

**Identification** — top-level `test(...)` case. Marker
`// md:fn group_by_notebook_renders_a_notebook_with_no_notes`.

**Code** — complete and verbatim:

```ts
// md:fn group_by_notebook_renders_a_notebook_with_no_notes
test("group_by_notebook_renders_a_notebook_with_no_notes", () => {
  const { groups, orphans } = groupByNotebook([notebook("empty")], []);
  expect(groups).toHaveLength(1);
  expect(groups[0]?.notes).toEqual([]);
  expect(orphans).toEqual([]);
});
```

**What it does** — pins that an empty notebook survives grouping instead of being filtered away.

A notebook the user created is a place they expect to find, empty or not — it is where the next
note goes. Dropping it would make the tree disagree with the daemon about what exists.

`groups[0]?.notes` uses optional chaining because `noUncheckedIndexedAccess` types an index read
as possibly `undefined`. The preceding length assertion is what makes the access safe; the `?.` is
what makes it compile, and if the length assertion ever fails, this line reports `undefined`
rather than throwing and hiding the first failure.

**Dependencies** — `groupByNotebook`, `notebook`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — `NoteTree` renders `Vacío` inside such a group, so an expanded empty
notebook never looks like a rendering failure.

---

## fn group_by_notebook_never_loses_a_note_whose_notebook_is_absent

**Identification** — top-level `test(...)` case. Marker
`// md:fn group_by_notebook_never_loses_a_note_whose_notebook_is_absent`.

**Code** — complete and verbatim:

```ts
// md:fn group_by_notebook_never_loses_a_note_whose_notebook_is_absent
test("group_by_notebook_never_loses_a_note_whose_notebook_is_absent", () => {
  const notes = [note("a", "work"), note("b", "deleted"), note("c", "work")];
  const { groups, orphans } = groupByNotebook([notebook("work")], notes);
  const placed = groups.flatMap((entry) => entry.notes).concat(orphans);
  expect(orphans.map((entry) => entry.id)).toEqual(["b"]);
  expect(placed).toHaveLength(notes.length);
  expect(
    placed
      .map((entry) => entry.id)
      .sort()
      .join(),
  ).toBe("a,b,c");
});
```

**What it does** — the conservation invariant: every note lands somewhere, exactly once.

**This is the test the `orphans` return value exists for.** Notes and notebooks come from two
independent requests — `/notes` returns a page of at most 50, `/notebooks` returns the shelf — and
nothing makes them consistent. A note can name a notebook created after the shelf was fetched,
deleted since, or outside the page the daemon returned. Grouping by notebook alone would make
those notes **silently vanish**, which is the worst failure a navigation panel can have: the user
knows the note exists, sees no error, and concludes the application lost it.

Three assertions, each catching something the others do not. The `orphans` list catches a note
placed in the wrong bucket. The length catches a drop **and** a duplicate. The sorted join catches
the case the length misses — losing `a` while duplicating `c` keeps the count at three. Sorting
makes the third assertion independent of the ordering the first test already covers.

**Dependencies** — `groupByNotebook`, `notebook`, `note`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — this is the same invariant `partitionByPin` keeps in `NoteGrid.tsx`, tested
the same way and for the same reason: a note lost between two groups disappears from the screen
with no error anywhere.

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

- `src/components/NoteTree.tsx` — the module under test (INFERRED)
- `src/api/types.ts` — supplies the `Note` and `Notebook` shapes (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- none — test files are entry points, never imported (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- Tests are top-level `test(...)` calls; no `describe` container.
- Test names are `snake_case` sentences stating the asserted rule.
- Fixtures are complete records, never a cast or a `Partial`, so wire-type growth breaks
  compilation here.
- Order is asserted from a fixture where the two orders disagree, never one where they agree.
- Conservation is asserted three ways, because a count alone misses a drop plus a duplicate.
- The file runs under the `node` Vitest environment; nothing here may touch the DOM.
- The component itself is not rendered here, and this file does not claim it is covered.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `notebook` fixture builder | `// md:fn notebook` |
| 3 | `note` fixture builder | `// md:fn note` |
| 4 | order test | `// md:fn group_by_notebook_keeps_the_notebook_order_and_the_note_order` |
| 5 | empty-notebook test | `// md:fn group_by_notebook_renders_a_notebook_with_no_notes` |
| 6 | conservation test | `// md:fn group_by_notebook_never_loses_a_note_whose_notebook_is_absent` |
