# `src/layout/layout.ts` — the view mode, the panes, and the only untrusted input

Self-contained companion for `src/layout/layout.ts`. It documents **every code block of the
source file, in source order, with its complete code embedded** — a reader with only this file
must be able to understand and modify the module without opening anything else, so project-wide
conventions are deliberately re-explained here (hyper-redundancy is intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here; grep it
in either direction. Each block section covers, in this fixed order: **Identification**,
**Code**, **What it does**, **Dependencies**, **Used by**, **Repeated context**.

This module implements the persistence half of
[ADR 0003](../../docs/adr/0003-dual-mode-shell-and-pane-layout.md). Read it before changing
anything here: the bound of three panes, the single versioned key and "validating, not parsing"
are decisions recorded there, not preferences expressed here.

---

## Overview

**Identification** — file-level block: the imports. Marker `// md:Overview`.

**Code** — complete and verbatim:

```ts
// md:Overview
import type { Note, Uuid } from "../api/types";
```

**What it does** — brings in the two wire types this module refers to, both type-only.

Note what is **absent**: no `react`, no DOM type, no import of anything that renders. This module
is plain data and pure functions, which is why every rule it enforces is unit-tested in
`layout.test.ts` under the `node` environment with no browser anywhere.

**Dependencies** — `../api/types` — `Note` and `Uuid`; expects: `Uuid` is a `string` alias, so a
stored identifier needs no parsing, only a type check.

**Used by** — every block below.

**Repeated context** — `Uuid` being a bare `string` is what makes a persisted pane a plain JSON
string. It also means a stored value that *looks* like an identifier cannot be distinguished from
one that is; resolution against the loaded notes is what decides, and that is `resolvePanes`.

---

## STORAGE_KEY

**Identification** — exported constant `STORAGE_KEY`. Marker `// md:STORAGE_KEY`.

**Code** — complete and verbatim:

```ts
// md:STORAGE_KEY
export const STORAGE_KEY = "keeplin.layout.v1";
```

**What it does** — names the single `localStorage` key the whole arrangement lives under.

**The `v1` suffix is the migration plan.** ADR 0003 stores the layout under *one versioned key*
precisely so that a future shape change can be introduced by writing `v2` and leaving `v1` to rot
harmlessly, rather than by writing a migration that has to understand every shape ever shipped.
The cost is a stale key in the user's browser; the benefit is that a corrupted or obsolete
payload can never be mistaken for a current one.

It is exported so the test can assert the literal, which is what stops the key being renamed
silently — a rename is a data loss for every existing user, and it must be a deliberate act.

**Dependencies** — none.

**Used by** — `readLayout` and `writeLayout` below.

**Repeated context** — `localStorage` is per-origin. Two browsers mean two arrangements and the
user is told nothing; ADR 0003 accepts that, and names the daemon's `/profile` endpoint as the
fix that would cost a cross-repository change.

---

## MAX_PANES

**Identification** — exported constant `MAX_PANES`. Marker `// md:MAX_PANES`.

**Code** — complete and verbatim:

```ts
// md:MAX_PANES
export const MAX_PANES = 3;
```

**What it does** — the hard bound on how many panes may exist at once.

ADR 0003 defends the number rather than assuming it: below three the arrangement is describable
in a sentence and fits a laptop; above three each pane is too narrow to write in and the layout
model has to become a tree rather than a list, which is the point where a docking library stops
being avoidable. **It is a bound, and it is also a guess** — made without usage data, on a
project with one user. Raising it is a new decision, not a constant to bump.

**Dependencies** — none.

**Used by** — `parseLayout` and `withPaneCount` below, and `PaneBoard` for its controls.

**Repeated context** — the same constant bounds three different things: what may be *read* from
storage, what may be *constructed* at runtime, and what the UI offers. One constant rather than
three is what stops them drifting.

---

## ViewMode

**Identification** — exported type alias `ViewMode`. Marker `// md:ViewMode`.

**Code** — complete and verbatim:

```ts
// md:ViewMode
export type ViewMode = "grid" | "panes";
```

**What it does** — enumerates the two modes ADR 0003 decides.

It is a string union rather than an enum: `tsconfig.json` sets `erasableSyntaxOnly`, so a TypeScript
`enum` — which emits runtime code — is a compile error in this repository. A union of string
literals is also what serializes to JSON unchanged, which matters because this value round-trips
through `localStorage`.

**Dependencies** — none.

**Used by** — `Layout`, `isViewMode`, and the mode switch in `AppShell`.

**Repeated context** — adding a third mode means adding a member here, and `isViewMode` below is
the one place that must be kept in step. A stored `"calendar"` written by a future build and read
by an older one falls back to the default rather than rendering nothing.

---

## Layout

**Identification** — exported interface `Layout`. Marker `// md:Layout`.

**Code** — complete and verbatim:

```ts
// md:Layout
export interface Layout {
  mode: ViewMode;
  panes: (Uuid | null)[];
}
```

**What it does** — the whole persisted state: which mode, and what is in each pane.

**A pane is a slot, and `null` is a real value.** An empty pane is not an absent pane: the user
who splits into three and fills two expects three columns on reload. That is why `panes` is an
array of nullable identifiers rather than an array of identifiers with a separate count — one
representation, no way for the two to disagree.

The array's *length* is the pane count. Grid mode carries a `panes` array too, untouched, so
switching to grid and back restores the arrangement instead of resetting it.

**Dependencies** — `ViewMode` above, `Uuid` from `../api/types`.

**Used by** — every function below, `App` and `PaneBoard`.

**Repeated context** — this is exactly what `serializeLayout` writes and what `parseLayout` must
be able to reject. Anything added here is a stored-shape change and needs a new `STORAGE_KEY`
version.

---

## LayoutStorage

**Identification** — exported interface `LayoutStorage`. Marker `// md:LayoutStorage`.

**Code** — complete and verbatim:

```ts
// md:LayoutStorage
export interface LayoutStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}
```

**What it does** — the two-method slice of the DOM `Storage` interface this module actually uses.

**This is what makes the loader testable without a DOM.** `window.localStorage` satisfies it
structurally, so `App` passes the real thing and nothing adapts; a test passes a three-line object
literal. Typing the parameter as the full DOM `Storage` would have forced every test fixture to
implement `length`, `clear`, `key`, `removeItem` and an index signature — five members no code
here calls — or to reach for a cast, which is the thing this repository spends its tooling
avoiding.

Narrowing to what is used is also honest documentation: the signature states that this module
never enumerates, never clears and never removes.

**Dependencies** — none. Deliberately not `lib.dom`'s `Storage`.

**Used by** — `readLayout` and `writeLayout` below.

**Repeated context** — `src/App.tsx` owns the one call that touches `window.localStorage`, inside
a `try`, because merely *reading the property* throws in a browser with storage disabled.

---

## DEFAULT_LAYOUT

**Identification** — exported constant `DEFAULT_LAYOUT`. Marker `// md:DEFAULT_LAYOUT`.

**Code** — complete and verbatim:

```ts
// md:DEFAULT_LAYOUT
export const DEFAULT_LAYOUT: Layout = { mode: "grid", panes: [null] };
```

**What it does** — the arrangement used on a first run and after every rejection.

**Grid mode is the default because it is the mode that works with no prior state.** Panes mode
opens onto empty slots until the user picks something; grid mode shows the notes immediately.

**It is shared, not copied, and that is safe only because nothing mutates a `Layout`.** Every
function here returns a new object; none assigns into `layout.panes`. If that ever changes, this
constant becomes a bug that reaches across every fallback path at once, and the fix is to make it
a factory rather than to patch the caller.

**Dependencies** — `Layout` above.

**Used by** — `parseLayout`, `readLayout`.

**Repeated context** — the first load with no key present takes the same path as a corrupted key.
ADR 0003 says so explicitly, which is why there is no migration step anywhere in this module.

---

## fn isViewMode

**Identification** — exported guard `isViewMode(value: unknown): value is ViewMode`. Marker
`// md:fn isViewMode`.

**Code** — complete and verbatim:

```ts
// md:fn isViewMode
export function isViewMode(value: unknown): value is ViewMode {
  return value === "grid" || value === "panes";
}
```

**What it does** — decides whether an arbitrary parsed value is one of the two modes.

The literals are repeated here rather than derived from an array, because a `ViewMode` added to
the union without a matching arm is a **compile-time** error at every `switch` that handles modes,
and a silent `false` here. That is a real fragility and it is stated rather than hidden: this
function is the one place to update when a mode is added, and `layout.test.ts` asserts an unknown
mode falls back.

**Dependencies** — `ViewMode` above.

**Used by** — `parseLayout`.

**Repeated context** — it takes `unknown`, not `string`, because it is applied to a field plucked
off a `JSON.parse` result where every property is genuinely of unknown type.

---

## fn parseLayout

**Identification** — exported function `parseLayout(raw: string | null): Layout`. Marker
`// md:fn parseLayout`.

**Code** — complete and verbatim:

```ts
// md:fn parseLayout
export function parseLayout(raw: string | null): Layout {
  if (raw === null) {
    return DEFAULT_LAYOUT;
  }
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return DEFAULT_LAYOUT;
  }
  if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) {
    return DEFAULT_LAYOUT;
  }
  const candidate = parsed as { mode?: unknown; panes?: unknown };
  if (!isViewMode(candidate.mode) || !Array.isArray(candidate.panes)) {
    return DEFAULT_LAYOUT;
  }
  if (candidate.panes.length < 1 || candidate.panes.length > MAX_PANES) {
    return DEFAULT_LAYOUT;
  }
  return {
    mode: candidate.mode,
    panes: candidate.panes.map((entry) =>
      typeof entry === "string" && entry !== "" ? entry : null,
    ),
  };
}
```

**What it does** — turns a stored string into a `Layout`, or into the default. It is the entire
threat model of ADR 0003 in one function.

**It validates, it does not parse.** The distinction is the point. A parser trusts the shape and
crashes on surprise; this walks every assumption in order — is there a value, is it JSON, is it
an object and not an array, is the mode one it knows, is `panes` an array, is its length inside
the bound — and every failure returns the same default rather than a partially-repaired object.
A stored arrangement is written by the user's own browser, but it is also editable by hand,
writable by a different build of this application, and older or newer than the code reading it.
**It is untrusted input.**

Two checks are easy to get wrong and are called out:

- `typeof parsed !== "object" || parsed === null` — `typeof null` is `"object"`, so the null check
  is not redundant. `"null"` is valid JSON.
- `Array.isArray(parsed)` — an array is also `typeof "object"`. Without this, `"[]"` would reach
  the property access and read `undefined` fields, which the later checks would catch — but only
  by accident. Rejecting it here means the reason is legible.

**A bad entry empties one pane; a bad envelope resets everything.** A pane holding `7` or `""`
becomes `null` and the other panes survive, because losing one slot's content is a smaller harm
than discarding a good arrangement. A pane *count* outside 1–3 resets the whole layout, because
there is no defensible way to guess which panes the user meant to keep.

The single `as` cast is confined to one line and widens nothing: the target type declares both
properties as `unknown`, so every field still has to be proven before use. It is there because
TypeScript cannot narrow property access on `object` alone.

**Dependencies** — `DEFAULT_LAYOUT`, `isViewMode`, `MAX_PANES` above.

**Used by** — `readLayout`; `layout.test.ts` tests it directly, which is why it takes a string
rather than a storage object.

**Repeated context** — the empty string, `"{"`, `"null"`, `"[]"`, a bare number and a bare string
are all covered by name in `layout.test.ts`. ADR 0003's verification plan lists exactly these
cases, and they are tests rather than prose for that reason.

---

## fn serializeLayout

**Identification** — exported function `serializeLayout(layout: Layout): string`. Marker
`// md:fn serializeLayout`.

**Code** — complete and verbatim:

```ts
// md:fn serializeLayout
export function serializeLayout(layout: Layout): string {
  return JSON.stringify({ mode: layout.mode, panes: layout.panes });
}
```

**What it does** — renders a `Layout` as the string that goes into storage.

**It names the two fields instead of stringifying `layout` directly.** A `Layout` that picked up
an extra property — from a spread, from a future field, from a caller being clever — would
otherwise be written to storage and read back by a build that knows nothing about it. Naming the
fields makes the stored shape a decision of this function rather than a consequence of whatever
the object happens to hold.

**Dependencies** — `Layout` above.

**Used by** — `writeLayout`; `layout.test.ts` uses it to assert the round trip.

**Repeated context** — the round trip is asserted as a property: anything this writes,
`parseLayout` accepts unchanged. That pairing is what stops the two drifting apart.

---

## fn readLayout

**Identification** — exported function
`readLayout(storage: LayoutStorage | undefined): Layout`. Marker `// md:fn readLayout`.

**Code** — complete and verbatim:

```ts
// md:fn readLayout
export function readLayout(storage: LayoutStorage | undefined): Layout {
  if (storage === undefined) {
    return DEFAULT_LAYOUT;
  }
  try {
    return parseLayout(storage.getItem(STORAGE_KEY));
  } catch {
    return DEFAULT_LAYOUT;
  }
}
```

**What it does** — reads the key if there is any storage at all, and defaults on every failure.

**Two separate failures, both handled.** `storage === undefined` is the caller saying "this
browser has no usable storage". The `try` is for storage that exists and still throws —
`getItem` raises in some privacy modes and under some enterprise policies. Neither is exotic
enough to leave the application blank.

**Dependencies** — `DEFAULT_LAYOUT`, `STORAGE_KEY`, `parseLayout`, `LayoutStorage` above.

**Used by** — `src/App.tsx`, once, in a lazy `useState` initializer so the read happens on the
first render and never again.

**Repeated context** — no validation lives here; `parseLayout` owns all of it. This function only
answers "can I reach the string at all".

---

## fn writeLayout

**Identification** — exported function
`writeLayout(storage: LayoutStorage | undefined, layout: Layout): void`. Marker
`// md:fn writeLayout`.

**Code** — complete and verbatim:

```ts
// md:fn writeLayout
export function writeLayout(
  storage: LayoutStorage | undefined,
  layout: Layout,
): void {
  if (storage === undefined) {
    return;
  }
  try {
    storage.setItem(STORAGE_KEY, serializeLayout(layout));
  } catch {
    return;
  }
}
```

**What it does** — persists the arrangement, and stays silent when it cannot.

**Swallowing the failure is the decision, and it is defensible only because of what is being
stored.** `setItem` throws on a full quota and in private modes. The value at stake is a window
arrangement: a user whose layout does not survive a reload has lost a convenience, and a user
whose application shows an error banner because a *preference* could not be cached has lost
confidence in it. If this module ever stores something the user would miss, this `catch` becomes
wrong and has to start reporting.

The empty `catch {}` binding — no `(error)` — is deliberate: nothing is inspected, and binding an
unused variable would trip `noUnusedLocals`.

**Dependencies** — `STORAGE_KEY`, `serializeLayout`, `LayoutStorage` above.

**Used by** — `src/App.tsx`, from an effect keyed on the layout, so every change is persisted and
nothing else has to remember to.

**Repeated context** — `layout.test.ts` asserts both that the value lands under the exact key and
that a throwing `setItem` does not propagate.

---

## fn withPaneCount

**Identification** — exported function `withPaneCount(layout: Layout, count: number): Layout`.
Marker `// md:fn withPaneCount`.

**Code** — complete and verbatim:

```ts
// md:fn withPaneCount
export function withPaneCount(layout: Layout, count: number): Layout {
  const bounded = Number.isFinite(count)
    ? Math.min(Math.max(Math.trunc(count), 1), MAX_PANES)
    : 1;
  return {
    mode: layout.mode,
    panes: Array.from(
      { length: bounded },
      (_unused, index) => layout.panes[index] ?? null,
    ),
  };
}
```

**What it does** — returns a layout with a different number of panes, keeping whatever survives.

**The `Number.isFinite` guard is not decoration.** Without it, `NaN` flows through `Math.trunc`,
`Math.max` and `Math.min` unchanged, and `Array.from({ length: NaN })` produces an **empty**
array — a layout with zero panes, which is a state `parseLayout` rejects and the UI cannot
represent. The failure would be silent and would come back on the next reload. `NaN` is asserted
in the tests for that reason.

Growing preserves the existing panes and pads with `null`; shrinking drops from the end. Dropping
from the end is a choice, and the honest version is that it is the only one with an obvious
meaning: "quitar panel" removes the rightmost, which is the one the user is looking at when they
press it.

`layout.panes[index] ?? null` is written with the fallback because `noUncheckedIndexedAccess`
types an index read as possibly `undefined`, and `undefined` is not a value this shape allows.

**Dependencies** — `MAX_PANES`, `Layout` above.

**Used by** — `src/App.tsx`, from `PaneBoard`'s two controls.

**Repeated context** — this clamps rather than rejects, unlike `parseLayout`. The difference is
the source: a count from a button press is a request to be honoured as closely as possible; a
count from storage is a claim to be believed or discarded.

---

## fn withNoteInPane

**Identification** — exported function
`withNoteInPane(layout: Layout, index: number, id: Uuid | null): Layout`. Marker
`// md:fn withNoteInPane`.

**Code** — complete and verbatim:

```ts
// md:fn withNoteInPane
export function withNoteInPane(
  layout: Layout,
  index: number,
  id: Uuid | null,
): Layout {
  if (!Number.isInteger(index) || index < 0 || index >= layout.panes.length) {
    return layout;
  }
  return {
    mode: layout.mode,
    panes: layout.panes.map((entry, position) => (position === index ? id : entry)),
  };
}
```

**What it does** — puts a note into one pane, or empties it when `id` is `null`.

**An out-of-range index returns the *same object*, not a copy.** That is load-bearing: `App`
calls this from a `setState` updater, and React skips the re-render when the state is identical
by reference. A no-op stays a no-op instead of costing a render pass.

The guard rejects non-integers as well as out-of-range values, because a fractional index would
match no `position` and quietly do nothing — the same outcome, reached without anyone noticing
the caller was wrong.

Passing `null` is how a pane is cleared; there is no separate `clearPane`. One function with a
nullable argument means the bounds check exists once.

**Dependencies** — `Layout`, `Uuid`.

**Used by** — `src/App.tsx`: `NoteTree` opening a note, and `NotePane`'s clear button.

**Repeated context** — the same note may legitimately sit in two panes at once. Nothing here
prevents it, and that is deliberate: comparing a note against itself side by side is a use, not a
mistake.

---

## fn nextPaneIndex

**Identification** — exported function `nextPaneIndex(layout: Layout): number`. Marker
`// md:fn nextPaneIndex`.

**Code** — complete and verbatim:

```ts
// md:fn nextPaneIndex
export function nextPaneIndex(layout: Layout): number {
  const empty = layout.panes.indexOf(null);
  return empty === -1 ? 0 : empty;
}
```

**What it does** — decides which pane a newly opened note goes into: the leftmost empty one, or
pane 0 when every pane is full.

This is the one piece of "where does it land" behaviour in the whole mode, and it is a pure
function so it can be argued with in a test rather than in a component. Filling empties first is
what makes splitting into three and then clicking three notes do the obvious thing. Overwriting
pane 0 when all are full is the fallback with the least surprise: the leftmost pane is where
reading starts.

**Dependencies** — `Layout` above.

**Used by** — `src/App.tsx`, for `NoteTree`'s `onOpen`.

**Repeated context** — it never grows the layout. Opening a fourth note into three full panes
replaces rather than adds, because `MAX_PANES` is a bound and not a suggestion.

---

## fn resolvePanes

**Identification** — exported function
`resolvePanes(layout: Layout, notes: Note[]): (Note | null)[]`. Marker `// md:fn resolvePanes`.

**Code** — complete and verbatim:

```ts
// md:fn resolvePanes
export function resolvePanes(layout: Layout, notes: Note[]): (Note | null)[] {
  const byId = new Map(notes.map((note) => [note.id, note]));
  return layout.panes.map((id) => (id === null ? null : (byId.get(id) ?? null)));
}
```

**What it does** — turns stored identifiers into the notes themselves, and **a pane naming a note
that no longer exists into an empty pane**.

That last clause is the second half of ADR 0003's threat model. A stored identifier can outlive
its note — deleted on another device, purged from the trash, or simply not in the page of 50 this
frontend loaded. The pane renders empty; nothing throws, and the rest of the arrangement is
untouched.

**The distinction it deliberately does not make:** "deleted" and "not in the loaded page" are
indistinguishable here. Both give an empty pane. Telling them apart needs a per-note fetch, and
the honest consequence is that a pane can appear empty for a note that still exists — which is
why the loading of notes, not this function, is the thing to fix if that becomes a problem.

The `Map` is built once per call rather than searching the array per pane. With three panes and
fifty notes the difference is irrelevant; it is written this way because the shape states the
intent — a lookup table — rather than because it is faster.

**Dependencies** — `Layout`, `Note`; expects: `note.id` is unique within the array. A duplicate
would silently win by being last, which the daemon's identifiers make impossible.

**Used by** — `src/App.tsx`, memoized on the layout and the notes.

**Repeated context** — this is the only place a pane's identifier meets reality. `parseLayout`
proves a pane holds *a string*; only this proves it holds *a note*.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2; CI
publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the same
ignored `graphify-out/` layout locally. Download or generate the graph for this exact commit
before refreshing EXTRACTED relationships; local Graphify is never required to use this
companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `Layout` — defined here; the persisted shape of the whole arrangement (INFERRED)
- `parseLayout` — defined here; the validation boundary for untrusted stored input (INFERRED)
- `ViewMode` — defined here; the type the shell's mode switch is written against (INFERRED)
- `MAX_PANES` — defined here; the bound ADR 0003 fixes (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/api/types.ts` — supplies `Note` and `Uuid` (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/App.tsx` — owns the layout state, reads and writes it (INFERRED)
- `src/components/AppShell.tsx` — types its mode switch with `ViewMode` (INFERRED)
- `src/components/PaneBoard.tsx` — bounds its controls with `MAX_PANES` (INFERRED)
- `src/layout/layout.test.ts` — the unit tests (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- Stored layout is untrusted input; every rejection falls back to `DEFAULT_LAYOUT`.
- Pane count is 1, 2 or 3 — validated on read and clamped on construction, never assumed.
- A `Layout` is never mutated; every function returns a new object, or the same one unchanged.
- A pane naming a note that no longer resolves renders empty rather than failing.
- Nothing here imports React, touches the DOM, or reads `window`.
- The storage key carries its version; a shape change means a new key, never a migration.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `STORAGE_KEY` constant | `// md:STORAGE_KEY` |
| 3 | `MAX_PANES` constant | `// md:MAX_PANES` |
| 4 | `ViewMode` type | `// md:ViewMode` |
| 5 | `Layout` interface | `// md:Layout` |
| 6 | `LayoutStorage` interface | `// md:LayoutStorage` |
| 7 | `DEFAULT_LAYOUT` constant | `// md:DEFAULT_LAYOUT` |
| 8 | `isViewMode` guard | `// md:fn isViewMode` |
| 9 | `parseLayout` function | `// md:fn parseLayout` |
| 10 | `serializeLayout` function | `// md:fn serializeLayout` |
| 11 | `readLayout` function | `// md:fn readLayout` |
| 12 | `writeLayout` function | `// md:fn writeLayout` |
| 13 | `withPaneCount` function | `// md:fn withPaneCount` |
| 14 | `withNoteInPane` function | `// md:fn withNoteInPane` |
| 15 | `nextPaneIndex` function | `// md:fn nextPaneIndex` |
| 16 | `resolvePanes` function | `// md:fn resolvePanes` |
