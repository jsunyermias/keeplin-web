# `src/components/NoteCard.test.ts` — unit tests for the card's date label

Self-contained companion for `src/components/NoteCard.test.ts`. It documents **every code block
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

import { formatUpdated } from "./NoteCard";
```

**What it does** — brings in the runner API and the single unit under test.

**Why only `formatUpdated` and not `NoteCard`.** `NoteCard` is a component: exercising it means
rendering, and rendering means a DOM. `vite.config.ts` pins `environment: "node"`, so there is no
`document` here, and giving this repository one would mean adding `jsdom` or `happy-dom` plus a
component-testing library. That is a tooling decision, not a test — it is left for a maintainer to
take deliberately rather than smuggled in as a side effect of wanting three assertions.

`formatUpdated` is exported from `NoteCard.tsx` precisely so this file can exist without any of
that. The component's rendering remains checked by looking at it, and this file does not pretend
otherwise.

**Dependencies** —
- `expect`, `test` (from `vitest`) — the runner API; expects: `test` registers a top-level case.
- `formatUpdated` (from `./NoteCard`) — the unit under test; expects: it is a pure function of its
  string argument and never throws.

**Used by** — every block below.

**Repeated context** — importing `./NoteCard` also pulls in `./NoteCard.module.css`. Vitest does
not process CSS by default, so the CSS Module import resolves to a proxy and costs nothing here;
that is why a test file may import a `.tsx` module without a DOM.

---

## fn format_updated_falls_back_to_the_raw_string_when_unparseable

**Identification** — top-level `test(...)` case. Marker
`// md:fn format_updated_falls_back_to_the_raw_string_when_unparseable`.

**Code** — complete and verbatim:

```ts
// md:fn format_updated_falls_back_to_the_raw_string_when_unparseable
test("format_updated_falls_back_to_the_raw_string_when_unparseable", () => {
  expect(formatUpdated("not a timestamp")).toBe("not a timestamp");
  expect(formatUpdated("")).toBe("");
});
```

**What it does** — pins the fallback branch: an input `Date` cannot parse comes back unchanged.

This is the branch that exists because **nothing mechanical connects `src/api/types.ts` to
`keeplin-core`**. The wire type says `Timestamp`, but that is an alias for `string` and a
malformed value is reachable from a daemon version this frontend does not know about. A card
showing the raw string is ugly; a card showing `Invalid Date` is a bug report nobody can act on.

The empty string is asserted separately because it is the value a missing field degrades to, and
`new Date("")` is `NaN` — the same branch, reached by a different route.

**Dependencies** — `formatUpdated`; expects: it returns its argument, not a placeholder, when the
parse fails.

**Used by** — nothing; test cases are leaves.

**Repeated context** — this test fails if the `Number.isNaN` guard in `NoteCard.tsx` is removed,
which was verified by removing it rather than assumed.

---

## fn format_updated_never_renders_the_invalid_date_marker

**Identification** — top-level `test(...)` case. Marker
`// md:fn format_updated_never_renders_the_invalid_date_marker`.

**Code** — complete and verbatim:

```ts
// md:fn format_updated_never_renders_the_invalid_date_marker
test("format_updated_never_renders_the_invalid_date_marker", () => {
  for (const value of ["2026-08-05T09:00:00Z", "not a timestamp", "", "0"]) {
    expect(formatUpdated(value)).not.toMatch(/Invalid Date/);
  }
});
```

**What it does** — states the invariant the previous test's mechanism serves, over a spread of
inputs rather than over the one input that motivated it.

The two tests are deliberately not merged. The first pins *how* the fallback behaves and would
have to change if the fallback ever changed; this one pins *what must never appear on a card* and
should survive any reimplementation. A test that asserts a mechanism and a test that asserts an
outcome fail for different reasons, and that difference is the diagnostic.

`"0"` is in the list because it is the input that looks unparseable and is not — V8 reads it as a
year — so the loop covers the parse-succeeds path as well as the parse-fails path.

**Dependencies** — `formatUpdated`; expects: total over arbitrary strings, throwing for none.

**Used by** — nothing; test cases are leaves.

**Repeated context** — `Invalid Date` is what `Date.prototype.toLocaleDateString` returns for a
`NaN` date in V8. The literal is matched rather than a locale-aware check because the string is
produced by the engine, not by a locale.

---

## fn format_updated_shortens_a_parseable_timestamp

**Identification** — top-level `test(...)` case. Marker
`// md:fn format_updated_shortens_a_parseable_timestamp`.

**Code** — complete and verbatim:

```ts
// md:fn format_updated_shortens_a_parseable_timestamp
test("format_updated_shortens_a_parseable_timestamp", () => {
  const iso = "2026-08-05T09:00:00Z";
  const label = formatUpdated(iso);
  expect(label).not.toBe(iso);
  expect(label.length).toBeLessThan(iso.length);
});
```

**What it does** — confirms the happy path produces a short label instead of the raw timestamp.

**What it deliberately does not assert, and why.** `formatUpdated` passes `undefined` as the
locale, which means the *browser's* locale. `"05 ago"`, `"Aug 05"` and `"5 8月"` are all correct
outputs of the same call on different machines, so asserting any literal would pin the test to
whatever locale CI happens to run under and fail on a maintainer's laptop for no defect.

What survives that constraint is the property the card actually needs: the label is not the ISO
string and it is shorter than it. That is weaker than an exact assertion and is stated as weaker
rather than dressed up — it would not catch a wrong month.

**Dependencies** — `formatUpdated`; expects: the `{ day: "2-digit", month: "short" }` options
stay, since dropping `month: "short"` to a numeric month would still pass this test.

**Used by** — nothing; test cases are leaves.

**Repeated context** — the machine-readable value stays on the `dateTime` attribute of the
`<time>` element in `NoteCard.tsx`; the rendered label is locale-dependent and must never be
parsed back. This test is the reason that separation is worth keeping.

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

- `src/components/NoteCard.tsx` — the module under test (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- none — test files are entry points, never imported (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- Tests are top-level `test(...)` calls; no `describe` container.
- Test names are `snake_case` sentences stating the asserted rule.
- No locale-dependent string is ever asserted literally.
- The file runs under the `node` Vitest environment; nothing here may touch the DOM.
- The component itself is not rendered here, and this file does not claim it is covered.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | raw-string fallback test | `// md:fn format_updated_falls_back_to_the_raw_string_when_unparseable` |
| 3 | invalid-marker invariant test | `// md:fn format_updated_never_renders_the_invalid_date_marker` |
| 4 | happy-path shortening test | `// md:fn format_updated_shortens_a_parseable_timestamp` |
