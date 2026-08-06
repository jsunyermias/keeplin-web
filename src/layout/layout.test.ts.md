# `src/layout/layout.test.ts` — the untrusted-input cases ADR 0003 requires

Self-contained companion for `src/layout/layout.test.ts`. It documents **every code block of the
source file, in source order, with its complete code embedded** — a reader with only this file
must be able to understand and modify the module without opening anything else, so project-wide
conventions are deliberately re-explained here (hyper-redundancy is intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here; grep it
in either direction. Each block section covers, in this fixed order: **Identification**,
**Code**, **What it does**, **Dependencies**, **Used by**, **Repeated context**.

[ADR 0003](../../docs/adr/0003-dual-mode-shell-and-pane-layout.md) names this file's contents in
its verification plan: *an unknown mode, a pane count of 0 and of 4, a malformed payload, an
absent key, and a pane naming a note that no longer exists.* Every one of those is a test below,
by name. The layout loader is the only part of the panes mode that consumes untrusted input, and
it is the only part with mandated tests.

---

## Overview

**Identification** — file-level block: the imports. Marker `// md:Overview`.

**Code** — complete and verbatim:

```ts
// md:Overview
import { expect, test } from "vitest";

import type { Note } from "../api/types";
import { INBOX_NOTEBOOK_ID } from "../api/types";
import type { Layout, LayoutStorage } from "./layout";
import {
  DEFAULT_LAYOUT,
  MAX_PANES,
  STORAGE_KEY,
  nextPaneIndex,
  parseLayout,
  readLayout,
  resolvePanes,
  serializeLayout,
  withNoteInPane,
  withPaneCount,
  writeLayout,
} from "./layout";
```

**What it does** — brings in the runner API and the entire public surface of `layout.ts`.

**Everything the module exports is imported here, and that is the point.** `layout.ts` has no
private helpers: every function is exported and every one is exercised below. A symbol that
appears in the module and not in this list is either dead or untested, and the difference is
visible by comparing two lists rather than by reading code.

Types and values are imported in separate statements because `verbatimModuleSyntax` makes the
distinction load-bearing rather than stylistic.

**Dependencies** —
- `expect`, `test` (from `vitest`) — the runner API; expects: `test` registers a top-level case.
- `Note`, `INBOX_NOTEBOOK_ID` (from `../api/types`) — the fixture's shape and a real UUID.
- everything from `./layout` — the units under test.

**Used by** — every block below.

**Repeated context** — `vite.config.ts` pins `environment: "node"`. Nothing here may touch the
DOM, which is exactly why `layout.ts` types its storage parameter structurally instead of as the
DOM `Storage`.

---

## fn note

**Identification** — local helper `note(id: string): Note`. Marker `// md:fn note`.

**Code** — complete and verbatim:

```ts
// md:fn note
function note(id: string): Note {
  return {
    id,
    title: id,
    body: "",
    notebook_id: INBOX_NOTEBOOK_ID,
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

**What it does** — builds a complete `Note` from the only field `resolvePanes` reads.

**It is spelled out in full, with no cast and no `Partial<Note>`.** A `as Note` cast would compile
forever, including after `keeplin-core` adds a field this frontend must mirror. Written out,
adding a required field to `src/api/types.ts` fails `npm run typecheck` here and someone has to
decide what the new field's test value is. The verbosity is the mechanism.

**Dependencies** — `Note`, `INBOX_NOTEBOOK_ID` from `../api/types`.

**Used by** — the `resolvePanes` case only. Every other test operates on identifiers alone, which
is the honest signal that the module barely knows what a note is.

**Repeated context** — timestamps are strings on the wire, never `Date`.

---

## fn stored

**Identification** — local helper `stored(value: string | null): LayoutStorage`. Marker
`// md:fn stored`.

**Code** — complete and verbatim:

```ts
// md:fn stored
function stored(value: string | null): LayoutStorage {
  return {
    getItem: () => value,
    setItem: () => undefined,
  };
}
```

**What it does** — a two-line fake storage that always returns the same string.

**This is the whole reason `LayoutStorage` exists.** Had `layout.ts` typed its parameter as the
DOM `Storage`, this fixture would need `length`, `clear`, `key`, `removeItem` and an index
signature — five members no code calls — or a cast. Narrowing the interface to what is used made
the fake honest and three lines long.

`setItem` returns `undefined` explicitly rather than having an empty body, because an arrow
function with a block body and no return would still satisfy `void` while reading as unfinished.

**Dependencies** — `LayoutStorage` from `./layout`.

**Used by** — the `readLayout` case.

**Repeated context** — no mocking library is used anywhere in this repository. Fakes are object
literals, which is possible only while the interfaces stay this small.

---

## fn parse_layout_defaults_when_the_key_is_absent

**Identification** — top-level `test(...)` case. Marker
`// md:fn parse_layout_defaults_when_the_key_is_absent`.

**Code** — complete and verbatim:

```ts
// md:fn parse_layout_defaults_when_the_key_is_absent
test("parse_layout_defaults_when_the_key_is_absent", () => {
  expect(parseLayout(null)).toEqual(DEFAULT_LAYOUT);
});
```

**What it does** — pins the first-run path: no stored key means the default arrangement.

ADR 0003 says the first load with no key present takes the same path as a corrupted key, which is
why there is no migration step in the module. This test and the malformed-payload test below are
the two halves of that claim; keeping them separate is what makes "same path" a checked statement
rather than a stylistic one.

**Dependencies** — `parseLayout`, `DEFAULT_LAYOUT`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — `getItem` returns `null` for an absent key, which is why `null` and not
`undefined` is the value that means "nothing stored".

---

## fn parse_layout_defaults_on_a_malformed_payload

**Identification** — top-level `test(...)` case. Marker
`// md:fn parse_layout_defaults_on_a_malformed_payload`.

**Code** — complete and verbatim:

```ts
// md:fn parse_layout_defaults_on_a_malformed_payload
test("parse_layout_defaults_on_a_malformed_payload", () => {
  for (const raw of ["", "{", "null", "[]", '"panes"', "17"]) {
    expect(parseLayout(raw)).toEqual(DEFAULT_LAYOUT);
  }
});
```

**What it does** — walks the six ways a stored string can be wrong before its *contents* are even
in question.

Each entry targets a different guard, and the list is not padded:

- `""` and `"{"` — `JSON.parse` throws. The `try` is what catches them.
- `"null"` — **valid JSON**, and `typeof null` is `"object"`. This is the case the explicit
  `parsed === null` check exists for, and the one a naive `typeof parsed !== "object"` misses.
- `"[]"` — also `typeof "object"`. The `Array.isArray` guard rejects it by name rather than by
  accident.
- `'"panes"'` and `"17"` — valid JSON of the wrong kind, rejected by the `typeof` check.

A test that only passed `"garbage"` would exercise one branch and imply five.

**Dependencies** — `parseLayout`, `DEFAULT_LAYOUT`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — a stored layout is written by the user's own browser, and is also editable
by hand and writable by a different build. It is untrusted input.

---

## fn parse_layout_defaults_on_an_unknown_mode

**Identification** — top-level `test(...)` case. Marker
`// md:fn parse_layout_defaults_on_an_unknown_mode`.

**Code** — complete and verbatim:

```ts
// md:fn parse_layout_defaults_on_an_unknown_mode
test("parse_layout_defaults_on_an_unknown_mode", () => {
  const raw = JSON.stringify({ mode: "calendar", panes: [null] });
  expect(parseLayout(raw)).toEqual(DEFAULT_LAYOUT);
});
```

**What it does** — pins the forward-compatibility case ADR 0003 names.

`"calendar"` is not arbitrary: ADR 0003's *Consequences* says adding a third mode later — a
calendar, a graph — costs a content region and not a chrome. So this is the realistic failure: a
newer build writes a mode an older one has never heard of, and the older one must show something
rather than nothing. The payload is otherwise perfectly well-formed, which is what isolates the
mode check.

**Dependencies** — `parseLayout`, `DEFAULT_LAYOUT`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — `isViewMode` repeats the two literals rather than deriving them. This test
is what catches a mode added to the union but not to the guard.

---

## fn parse_layout_defaults_on_a_pane_count_outside_the_bound

**Identification** — top-level `test(...)` case. Marker
`// md:fn parse_layout_defaults_on_a_pane_count_outside_the_bound`.

**Code** — complete and verbatim:

```ts
// md:fn parse_layout_defaults_on_a_pane_count_outside_the_bound
test("parse_layout_defaults_on_a_pane_count_outside_the_bound", () => {
  const empty = JSON.stringify({ mode: "panes", panes: [] });
  const overflowing = JSON.stringify({
    mode: "panes",
    panes: ["a", "b", "c", "d"],
  });
  expect(parseLayout(empty)).toEqual(DEFAULT_LAYOUT);
  expect(parseLayout(overflowing)).toEqual(DEFAULT_LAYOUT);
  expect(MAX_PANES).toBe(3);
});
```

**What it does** — covers both ends of the bound, which ADR 0003 lists as "a pane count of 0 and
of 4".

**The `MAX_PANES` assertion is doing real work and is not a tautology.** The two cases above are
written against the literal counts the ADR names. If someone raised `MAX_PANES` to 4, the
`overflowing` case would start passing four panes through and this test would go green while
silently contradicting an accepted decision. Pinning the constant makes that a failing test and
sends the reader to the ADR, which is where a bound is raised.

**Dependencies** — `parseLayout`, `DEFAULT_LAYOUT`, `MAX_PANES`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — a bad pane *count* resets the whole layout, while a bad pane *entry* only
empties that pane. The next test is the other half of that pairing.

---

## fn parse_layout_empties_a_pane_whose_entry_is_not_an_identifier

**Identification** — top-level `test(...)` case. Marker
`// md:fn parse_layout_empties_a_pane_whose_entry_is_not_an_identifier`.

**Code** — complete and verbatim:

```ts
// md:fn parse_layout_empties_a_pane_whose_entry_is_not_an_identifier
test("parse_layout_empties_a_pane_whose_entry_is_not_an_identifier", () => {
  const raw = JSON.stringify({ mode: "panes", panes: ["a", 7, ""] });
  expect(parseLayout(raw)).toEqual({ mode: "panes", panes: ["a", null, null] });
});
```

**What it does** — pins the asymmetry: a bad entry costs one pane, not the arrangement.

The fixture holds one good entry, one of the wrong type and one empty string, and the assertion
compares the **whole result** rather than the bad slots. That is deliberate — it proves the good
entry survived and the mode survived, which is the actual claim. Asserting only
`panes[1] === null` would pass for an implementation that discarded everything.

The empty string is rejected as an identifier, not kept as one. `Uuid` is a bare `string` alias,
so nothing in the type system stops `""` from arriving; treating it as an identifier would mean a
pane holding a note that can never resolve, which is strictly worse than an empty pane.

**Dependencies** — `parseLayout`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — losing one slot's content is a smaller harm than discarding a good
arrangement; there is no defensible way to guess which panes the user meant to keep when the
count itself is wrong.

---

## fn parse_layout_accepts_a_layout_it_wrote_itself

**Identification** — top-level `test(...)` case. Marker
`// md:fn parse_layout_accepts_a_layout_it_wrote_itself`.

**Code** — complete and verbatim:

```ts
// md:fn parse_layout_accepts_a_layout_it_wrote_itself
test("parse_layout_accepts_a_layout_it_wrote_itself", () => {
  const layout: Layout = { mode: "panes", panes: ["a", null, "c"] };
  expect(parseLayout(serializeLayout(layout))).toEqual(layout);
});
```

**What it does** — asserts the round trip as a property rather than against a literal string.

**This is the test that stops the reader and the writer drifting apart.** Every other case here
proves `parseLayout` rejects something; this one proves it accepts the only input that is
actually produced in the wild. Written against a hardcoded JSON string it would keep passing
after `serializeLayout` changed its output; written as a round trip it cannot.

The fixture puts `null` in the middle rather than at the end, because a trailing `null` is the
one an off-by-one padding bug would reproduce by accident.

**Dependencies** — `parseLayout`, `serializeLayout`, `Layout`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — `serializeLayout` names its two fields instead of stringifying the object,
so the stored shape is a decision of that function. This test is what makes that decision
checkable.

---

## fn read_layout_defaults_when_storage_is_absent_or_throws

**Identification** — top-level `test(...)` case. Marker
`// md:fn read_layout_defaults_when_storage_is_absent_or_throws`.

**Code** — complete and verbatim:

```ts
// md:fn read_layout_defaults_when_storage_is_absent_or_throws
test("read_layout_defaults_when_storage_is_absent_or_throws", () => {
  const throwing: LayoutStorage = {
    getItem: () => {
      throw new Error("storage disabled");
    },
    setItem: () => undefined,
  };
  expect(readLayout(undefined)).toEqual(DEFAULT_LAYOUT);
  expect(readLayout(throwing)).toEqual(DEFAULT_LAYOUT);
  expect(readLayout(stored(null))).toEqual(DEFAULT_LAYOUT);
});
```

**What it does** — covers the three ways a read produces nothing usable: no storage at all,
storage that raises, and storage that is simply empty.

The three are genuinely different code paths — an early return, a `catch`, and a delegation to
`parseLayout` — and they converge on one outcome. The throwing case is not hypothetical:
`getItem` raises in some privacy modes and under some enterprise policies, and the consequence of
not catching it is a blank application on the very first render.

**Dependencies** — `readLayout`, `DEFAULT_LAYOUT`, `stored`, `LayoutStorage`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — `src/App.tsx` also wraps the *property access* `window.localStorage` in a
`try`, because reading the property itself throws in those same browsers. That guard is in
`App.tsx` and is not covered here — `App.tsx` cannot be imported without a DOM.

---

## fn write_layout_stores_under_the_versioned_key_and_swallows_failure

**Identification** — top-level `test(...)` case. Marker
`// md:fn write_layout_stores_under_the_versioned_key_and_swallows_failure`.

**Code** — complete and verbatim:

```ts
// md:fn write_layout_stores_under_the_versioned_key_and_swallows_failure
test("write_layout_stores_under_the_versioned_key_and_swallows_failure", () => {
  const written: Record<string, string> = {};
  const sink: LayoutStorage = {
    getItem: () => null,
    setItem: (key, value) => {
      written[key] = value;
    },
  };
  const layout: Layout = { mode: "panes", panes: ["a"] };
  writeLayout(sink, layout);
  expect(written[STORAGE_KEY]).toBe(serializeLayout(layout));
  expect(STORAGE_KEY).toBe("keeplin.layout.v1");

  const throwing: LayoutStorage = {
    getItem: () => null,
    setItem: () => {
      throw new Error("quota exceeded");
    },
  };
  expect(() => writeLayout(throwing, layout)).not.toThrow();
  expect(() => writeLayout(undefined, layout)).not.toThrow();
});
```

**What it does** — proves the value lands under the exact key, and that a failing write is
silent.

**The literal key is asserted, and that is the most important line in the file.** `STORAGE_KEY`
is the address of every existing user's saved arrangement. Renaming it is a data loss that no
type checks and no test would otherwise notice — the code would keep working perfectly, reading
and writing a key nobody has. Pinning the string makes a rename a deliberate act with a failing
test attached, which is what the `v1` versioning scheme depends on.

The two `not.toThrow` assertions encode the decision rather than the mechanism: **a preference
that cannot be cached must not surface as an error.** If this module ever stores something the
user would miss, these two assertions are what should be rewritten first, because they are the
statement that silence is acceptable.

**Dependencies** — `writeLayout`, `serializeLayout`, `STORAGE_KEY`, `LayoutStorage`, `Layout`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — `setItem` throws on a full quota and in private modes. Neither is exotic.

---

## fn with_pane_count_clamps_into_the_bound_and_keeps_surviving_panes

**Identification** — top-level `test(...)` case. Marker
`// md:fn with_pane_count_clamps_into_the_bound_and_keeps_surviving_panes`.

**Code** — complete and verbatim:

```ts
// md:fn with_pane_count_clamps_into_the_bound_and_keeps_surviving_panes
test("with_pane_count_clamps_into_the_bound_and_keeps_surviving_panes", () => {
  const layout: Layout = { mode: "panes", panes: ["a", "b"] };
  expect(withPaneCount(layout, 3).panes).toEqual(["a", "b", null]);
  expect(withPaneCount(layout, 1).panes).toEqual(["a"]);
  expect(withPaneCount(layout, 0).panes).toEqual(["a"]);
  expect(withPaneCount(layout, 9).panes).toEqual(["a", "b", null]);
  expect(withPaneCount(layout, Number.NaN).panes).toEqual(["a"]);
});
```

**What it does** — pins growth, shrinkage, both clamps and the `NaN` guard, from one fixture.

**`Number.NaN` is the case worth defending.** Without the `Number.isFinite` guard in the module,
`NaN` passes through `Math.trunc`, `Math.max` and `Math.min` unchanged, and
`Array.from({ length: NaN })` yields an **empty** array — a zero-pane layout, which `parseLayout`
rejects and the UI cannot draw. The failure would be silent and would only surface on the next
reload, when the arrangement had already been persisted. It is asserted rather than reasoned
about.

Growth preserves and pads (`["a", "b", null]`); shrinkage drops from the end (`["a"]`). Both are
asserted on contents, not on length, so a version that padded with the wrong value or dropped
from the front fails here.

**Dependencies** — `withPaneCount`, `Layout`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — this function clamps where `parseLayout` rejects. A count from a button
press is a request to honour as closely as possible; a count from storage is a claim to believe
or discard.

---

## fn with_note_in_pane_ignores_an_index_outside_the_layout

**Identification** — top-level `test(...)` case. Marker
`// md:fn with_note_in_pane_ignores_an_index_outside_the_layout`.

**Code** — complete and verbatim:

```ts
// md:fn with_note_in_pane_ignores_an_index_outside_the_layout
test("with_note_in_pane_ignores_an_index_outside_the_layout", () => {
  const layout: Layout = { mode: "panes", panes: ["a", "b"] };
  expect(withNoteInPane(layout, 1, "z").panes).toEqual(["a", "z"]);
  expect(withNoteInPane(layout, 0, null).panes).toEqual([null, "b"]);
  expect(withNoteInPane(layout, 2, "z")).toBe(layout);
  expect(withNoteInPane(layout, -1, "z")).toBe(layout);
});
```

**What it does** — covers placing a note, clearing a pane, and both out-of-range directions.

**The last two assertions use `toBe`, not `toEqual`, and the difference is the whole point.**
`toEqual` would pass for a defensive copy; `toBe` demands the *same object*. `App` calls this from
a `setState` updater, and React skips the re-render only when the next state is identical by
reference. A copy would turn every stray call into a render pass, and no assertion phrased as
`toEqual` would ever notice.

Clearing is tested through the same function with `null` rather than through a separate
`clearPane`, which is why the bounds check exists once instead of twice.

**Dependencies** — `withNoteInPane`, `Layout`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — the same note may sit in two panes at once, deliberately. Nothing in this
function or these tests prevents it.

---

## fn next_pane_index_prefers_the_first_empty_pane_and_falls_back_to_the_first

**Identification** — top-level `test(...)` case. Marker
`// md:fn next_pane_index_prefers_the_first_empty_pane_and_falls_back_to_the_first`.

**Code** — complete and verbatim:

```ts
// md:fn next_pane_index_prefers_the_first_empty_pane_and_falls_back_to_the_first
test("next_pane_index_prefers_the_first_empty_pane_and_falls_back_to_the_first", () => {
  expect(nextPaneIndex({ mode: "panes", panes: ["a", null, "c"] })).toBe(1);
  expect(nextPaneIndex({ mode: "panes", panes: [null, null] })).toBe(0);
  expect(nextPaneIndex({ mode: "panes", panes: ["a", "b", "c"] })).toBe(0);
});
```

**What it does** — pins where a newly opened note lands, in the three arrangements that differ.

The middle-empty fixture is what distinguishes "first empty" from "first" — with the gap at
index 1, an implementation that always returned 0 fails. The all-full fixture pins the fallback,
which is the only case where opening a note destroys something the user had.

**Dependencies** — `nextPaneIndex`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — it never grows the layout. Opening a fourth note into three full panes
replaces rather than adds, because `MAX_PANES` is a bound and not a suggestion.

---

## fn resolve_panes_empties_a_pane_naming_a_note_that_no_longer_exists

**Identification** — top-level `test(...)` case. Marker
`// md:fn resolve_panes_empties_a_pane_naming_a_note_that_no_longer_exists`.

**Code** — complete and verbatim:

```ts
// md:fn resolve_panes_empties_a_pane_naming_a_note_that_no_longer_exists
test("resolve_panes_empties_a_pane_naming_a_note_that_no_longer_exists", () => {
  const layout: Layout = { mode: "panes", panes: ["a", "gone", null] };
  const resolved = resolvePanes(layout, [note("a"), note("b")]);
  expect(resolved.map((entry) => entry?.id ?? null)).toEqual(["a", null, null]);
});
```

**What it does** — the last case ADR 0003's verification plan names, and the second half of its
threat model.

The fixture holds all three states at once: a pane that resolves, a pane naming a note that is
not in the list, and a pane that was already empty. The assertion covers the whole array, so a
version that dropped the unresolvable pane instead of emptying it — shifting everything left —
fails on length.

`"gone"` stands for a note deleted on another device, purged from the trash, or simply outside
the page of 50 this frontend loaded. **The function cannot tell those apart, and neither can this
test.** All three give an empty pane, which is stated rather than glossed: if that distinction
ever matters, the fix is in how notes are loaded, not here.

Identifiers are compared rather than note objects, so a failure names the pane that went wrong
instead of printing two full `Note` records.

**Dependencies** — `resolvePanes`, `note`, `Layout`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — `parseLayout` proves a pane holds *a string*; only `resolvePanes` proves it
holds *a note*.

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

- `src/layout/layout.ts` — the module under test (INFERRED)
- `src/api/types.ts` — supplies the `Note` shape and `INBOX_NOTEBOOK_ID` (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- none — test files are entry points, never imported (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- Every case ADR 0003's verification plan names exists here as a test, by name.
- Tests are top-level `test(...)` calls; no `describe` container.
- Test names are `snake_case` sentences stating the asserted rule.
- Fakes are object literals; no mocking library is used.
- `STORAGE_KEY`'s literal value is asserted, so a rename cannot pass silently.
- Reference identity is asserted with `toBe` where React's re-render skipping depends on it.
- The file runs under the `node` Vitest environment; nothing here may touch the DOM.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `note` fixture builder | `// md:fn note` |
| 3 | `stored` storage fake | `// md:fn stored` |
| 4 | absent-key test | `// md:fn parse_layout_defaults_when_the_key_is_absent` |
| 5 | malformed-payload test | `// md:fn parse_layout_defaults_on_a_malformed_payload` |
| 6 | unknown-mode test | `// md:fn parse_layout_defaults_on_an_unknown_mode` |
| 7 | pane-count bound test | `// md:fn parse_layout_defaults_on_a_pane_count_outside_the_bound` |
| 8 | bad-entry test | `// md:fn parse_layout_empties_a_pane_whose_entry_is_not_an_identifier` |
| 9 | round-trip test | `// md:fn parse_layout_accepts_a_layout_it_wrote_itself` |
| 10 | read-failure test | `// md:fn read_layout_defaults_when_storage_is_absent_or_throws` |
| 11 | write-key test | `// md:fn write_layout_stores_under_the_versioned_key_and_swallows_failure` |
| 12 | pane-count clamp test | `// md:fn with_pane_count_clamps_into_the_bound_and_keeps_surviving_panes` |
| 13 | pane-index guard test | `// md:fn with_note_in_pane_ignores_an_index_outside_the_layout` |
| 14 | landing-pane test | `// md:fn next_pane_index_prefers_the_first_empty_pane_and_falls_back_to_the_first` |
| 15 | unresolvable-note test | `// md:fn resolve_panes_empties_a_pane_naming_a_note_that_no_longer_exists` |
