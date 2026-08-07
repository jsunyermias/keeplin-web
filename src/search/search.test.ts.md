# `src/search/search.test.ts` — unit tests for the search rules and their wording

Self-contained companion for `src/search/search.test.ts`. It documents **every code block of the
source file, in source order, with its complete code embedded** — a reader with only this file
must be able to understand and modify the module without opening anything else, so project-wide
conventions are deliberately re-explained here (hyper-redundancy is intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here; grep it
in either direction. Each block section covers, in this fixed order: **Identification**,
**Code**, **What it does**, **Dependencies**, **Used by**, **Repeated context**.

**Why the strings are asserted verbatim.** These sentences are not incidental output — they *are*
the feature. The defect this module fixes was that a bounded result set was presented as a
complete one, and every fix for that is a sentence. Asserting them literally means changing what
the application promises requires changing a test that states the old promise, which is the point.

---

## Overview

**Identification** — file-level block: the imports. Marker `// md:Overview`.

**Code** — complete and verbatim:

```ts
// md:Overview
import { expect, test } from "vitest";

import { DaemonError } from "../api/http";
import type { Note } from "../api/types";
import { INBOX_NOTEBOOK_ID } from "../api/types";
import type { SearchOutcome } from "./search";
import {
  SEARCH_LIMIT,
  describeOutcome,
  filterInMemory,
  isSearchUnavailable,
  matchesQuery,
  normalizeQuery,
} from "./search";
```

**What it does** — brings in the runner API, a real `DaemonError` to throw at the guard, the
fixture shapes and the units under test.

`DEBOUNCE_MS` is the one export not imported here, and its absence is honest: it is a number
consumed by a `setTimeout` in `src/App.tsx`, and asserting `DEBOUNCE_MS === 250` would test
nothing. That it actually collapses a burst of keystrokes into one request was verified in a
browser, not here.

**Dependencies** —
- `expect`, `test` (from `vitest`) — the runner API.
- `DaemonError` (from `../api/http`) — a **value** import; the guard uses `instanceof`.
- `Note`, `INBOX_NOTEBOOK_ID` (from `../api/types`) — the fixture's shape and a real UUID.
- the units from `./search`.

**Used by** — every block below.

**Repeated context** — `vite.config.ts` pins `environment: "node"`. Nothing here touches the DOM,
which is possible only because `search.ts` performs no I/O.

---

## fn note

**Identification** — local helper `note(title: string, body: string): Note`. Marker
`// md:fn note`.

**Code** — complete and verbatim:

```ts
// md:fn note
function note(title: string, body: string): Note {
  return {
    id: title,
    title,
    body,
    notebook_id: INBOX_NOTEBOOK_ID,
    is_todo: false,
    todo_due: null,
    todo_completed: null,
    created_at: "2026-08-07T09:00:00Z",
    updated_at: "2026-08-07T09:00:00Z",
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

**What it does** — builds a complete `Note` from the two fields the matcher reads.

`id` is set to `title` so an order assertion can compare identifiers and still name the note a
human recognises.

Spelled out in full, with no cast and no `Partial<Note>`: a cast would compile forever, including
after `keeplin-core` adds a field this frontend must mirror. Written out, adding a required field
to `src/api/types.ts` fails `npm run typecheck` here and someone has to decide what the new
field's test value is. The verbosity is the mechanism.

**Dependencies** — `Note`, `INBOX_NOTEBOOK_ID`.

**Used by** — the matcher and filter cases, and `outcome` below.

**Repeated context** — timestamps are strings on the wire, never `Date`.

---

## fn outcome

**Identification** — local helper
`outcome(source: SearchOutcome["source"], count: number, truncated: boolean): SearchOutcome`.
Marker `// md:fn outcome`.

**Code** — complete and verbatim:

```ts
// md:fn outcome
function outcome(
  source: SearchOutcome["source"],
  count: number,
  truncated: boolean,
): SearchOutcome {
  return {
    source,
    notes: Array.from({ length: count }, (_unused, index) => note(`n${index}`, "")),
    truncated,
  };
}
```

**What it does** — builds an outcome holding `count` distinct notes.

**The notes are distinct rather than a repeated reference**, even though `describeOutcome` only
reads `.length`. A fixture of identical objects invites a future implementation to deduplicate and
still pass; distinct ones keep the count meaning what it says.

The source parameter is typed `SearchOutcome["source"]` rather than importing `SearchSource`
separately — one import fewer, and it stays correct if the alias is renamed.

**Dependencies** — `note` above, `SearchOutcome`.

**Used by** — the three `describeOutcome` cases.

**Repeated context** — `truncated` is supplied by the caller in production too; `describeOutcome`
cannot derive it.

---

## fn normalize_query_trims_but_never_folds

**Identification** — top-level `test(...)` case. Marker
`// md:fn normalize_query_trims_but_never_folds`.

**Code** — complete and verbatim:

```ts
// md:fn normalize_query_trims_but_never_folds
test("normalize_query_trims_but_never_folds", () => {
  expect(normalizeQuery("  pan  ")).toBe("pan");
  expect(normalizeQuery("   ")).toBe("");
  expect(normalizeQuery("Café")).toBe("Café");
});
```

**What it does** — pins both what normalization does and what it must not do.

The whitespace-only case is the load-bearing one: it is what makes a stray space count as *no
query*, so the screen stays on "your notes" instead of flipping to "search results for nothing".

`"Café"` passing through unchanged is asserted because the temptation to lowercase or strip
accents here is real, and doing so would put a crude client-side normalization in front of the
daemon's own tokenizer.

**Dependencies** — `normalizeQuery`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — an empty normalized query never reaches the daemon; `/search` with an empty
`q` would return the whole index, which is not what an empty search box means.

---

## fn matches_query_is_case_insensitive_over_title_and_body

**Identification** — top-level `test(...)` case. Marker
`// md:fn matches_query_is_case_insensitive_over_title_and_body`.

**Code** — complete and verbatim:

```ts
// md:fn matches_query_is_case_insensitive_over_title_and_body
test("matches_query_is_case_insensitive_over_title_and_body", () => {
  const target = note("Receta de PAN", "500 g harina");
  expect(matchesQuery(target, "pan")).toBe(true);
  expect(matchesQuery(target, "HARINA")).toBe(true);
  expect(matchesQuery(target, "levadura")).toBe(false);
});
```

**What it does** — covers both fields and both directions of case folding, plus a negative.

The fixture folds case in opposite directions on purpose — the title is upper and the needle
lower, then the reverse — so an implementation that lowercased only one side fails.

The negative case is not filler: without it, `matchesQuery` returning `true` unconditionally would
pass every other assertion in this file.

**Dependencies** — `matchesQuery`, `note`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — this is the **degraded** path, reached only when `/search` answers 503.

---

## fn matches_query_treats_a_blank_query_as_matching_everything

**Identification** — top-level `test(...)` case. Marker
`// md:fn matches_query_treats_a_blank_query_as_matching_everything`.

**Code** — complete and verbatim:

```ts
// md:fn matches_query_treats_a_blank_query_as_matching_everything
test("matches_query_treats_a_blank_query_as_matching_everything", () => {
  const target = note("", "");
  expect(matchesQuery(target, "")).toBe(true);
  expect(matchesQuery(target, "   ")).toBe(true);
});
```

**What it does** — pins the empty-needle short-circuit, against a note that is itself empty.

The empty note is the harder fixture: with `needle === ""` removed from the implementation,
`"".includes("")` is still `true`, so a note *with* text would pass anyway. This one only passes
because the short-circuit exists.

`App.tsx` never calls this with a blank query — `normalizeQuery` catches that first — so this
protects a caller that does not exist yet, which is why it is a test rather than a comment.

**Dependencies** — `matchesQuery`, `note`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — the whitespace variant works because the implementation trims its own
argument, independently of `normalizeQuery`.

---

## fn matches_query_does_not_fold_accents

**Identification** — top-level `test(...)` case. Marker
`// md:fn matches_query_does_not_fold_accents`.

**Code** — complete and verbatim:

```ts
// md:fn matches_query_does_not_fold_accents
test("matches_query_does_not_fold_accents", () => {
  expect(matchesQuery(note("Café", ""), "cafe")).toBe(false);
  expect(matchesQuery(note("Café", ""), "café")).toBe(true);
});
```

**What it does** — **asserts a limitation, not a capability.**

This is unusual enough to justify. `toLowerCase` is not locale-aware and does not decompose
diacritics, so in the fallback path `cafe` does not find `café`. In a Spanish-language notes
application that is a real gap, and it is the kind of thing a user reports as "the search is
broken" rather than "the fallback is narrower than the index".

Writing it as a passing test does three things a comment would not: it makes the gap discoverable
by grep, it makes the day someone fixes it a day a test *fails* and has to be rewritten
deliberately, and it stops anyone claiming the fallback is equivalent to the daemon's search.

The daemon's FTS5 tokenizer handles this case, so the gap exists **only** while search is
unavailable — which is exactly when `describeOutcome` is warning the user that results are
incomplete.

**Dependencies** — `matchesQuery`, `note`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — fixing it with `Intl.Collator` or `String.normalize` was rejected: it would
make the fallback better at looking like the real search, and the honest move is to keep the
degradation visible.

---

## fn filter_in_memory_preserves_the_daemon_order

**Identification** — top-level `test(...)` case. Marker
`// md:fn filter_in_memory_preserves_the_daemon_order`.

**Code** — complete and verbatim:

```ts
// md:fn filter_in_memory_preserves_the_daemon_order
test("filter_in_memory_preserves_the_daemon_order", () => {
  const notes = [note("pan", ""), note("agua", ""), note("panela", "")];
  expect(filterInMemory(notes, "pan").map((entry) => entry.id)).toEqual([
    "pan",
    "panela",
  ]);
});
```

**What it does** — pins that filtering keeps input order and drops non-matches.

The two matches are **separated by a non-match** in the fixture, so an implementation that stopped
at the first gap, or that sorted, fails. `"panela"` also covers substring matching rather than
whole-word.

Identifiers are compared rather than note objects, so a failure prints three letters instead of
three full records.

**Dependencies** — `filterInMemory`, `note`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — ordering is the daemon's decision; nothing in this repository sorts notes.

---

## fn is_search_unavailable_matches_only_the_daemon_503

**Identification** — top-level `test(...)` case. Marker
`// md:fn is_search_unavailable_matches_only_the_daemon_503`.

**Code** — complete and verbatim:

```ts
// md:fn is_search_unavailable_matches_only_the_daemon_503
test("is_search_unavailable_matches_only_the_daemon_503", () => {
  const unavailable = new DaemonError(503, "/search", "search unavailable");
  const failed = new DaemonError(500, "/search", "boom");
  expect(isSearchUnavailable(unavailable)).toBe(true);
  expect(isSearchUnavailable(failed)).toBe(false);
  expect(isSearchUnavailable(new Error("search unavailable"))).toBe(false);
  expect(isSearchUnavailable("search unavailable")).toBe(false);
  expect(isSearchUnavailable(undefined)).toBe(false);
});
```

**What it does** — pins the boundary between "this daemon has no index" and every other failure,
in both directions.

**The third assertion is the one worth reading twice.** A plain `Error` whose message is exactly
`"search unavailable"` must **not** match. The daemon's 503 body really does contain that string,
so matching on it would look correct and would silently degrade to a local filter on any error
that happened to mention search — hiding a real fault behind a warning that says results are
merely incomplete. **The status is the signal; the message never is.**

The 500 case guards the other direction: a genuinely broken search must reach the error line, not
be swallowed as a supported state.

The last two assertions pass non-`Error` values, because a rejected promise can carry anything and
this must return `false` rather than throw.

**Dependencies** — `isSearchUnavailable`, `DaemonError`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — 503 is a documented daemon state: `search::start` returns `Option`, logs a
warning when the index will not open, and the rest of the daemon keeps serving.

---

## fn describe_outcome_says_nothing_only_when_the_listing_is_complete

**Identification** — top-level `test(...)` case. Marker
`// md:fn describe_outcome_says_nothing_only_when_the_listing_is_complete`.

**Code** — complete and verbatim:

```ts
// md:fn describe_outcome_says_nothing_only_when_the_listing_is_complete
test("describe_outcome_says_nothing_only_when_the_listing_is_complete", () => {
  expect(describeOutcome(outcome("listing", 7, false))).toBeUndefined();
  expect(describeOutcome(outcome("listing", 50, true))).toBe(
    "Se muestran las primeras 50 notas. Hay más: usa el buscador para encontrarlas.",
  );
});
```

**What it does** — pins the only state that earns silence, and its immediate neighbour.

`undefined` means "render no notice at all", and it is correct in exactly one situation: no query,
and the page was not truncated — the only moment the screen provably shows everything there is.
Asserting the neighbouring state in the same test is what makes the claim "only" rather than
"sometimes".

The truncated listing message covers a defect that predates search entirely: the grid has always
shown a page of 50 and said nothing about the rest.

**Dependencies** — `describeOutcome`, `outcome`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — the caller computes `truncated` for a listing from `next_page_token`, which
is gone by the time `SearchOutcome` exists.

---

## fn describe_outcome_counts_daemon_results_and_admits_the_bound

**Identification** — top-level `test(...)` case. Marker
`// md:fn describe_outcome_counts_daemon_results_and_admits_the_bound`.

**Code** — complete and verbatim:

```ts
// md:fn describe_outcome_counts_daemon_results_and_admits_the_bound
test("describe_outcome_counts_daemon_results_and_admits_the_bound", () => {
  expect(describeOutcome(outcome("daemon", 0, false))).toBe("0 resultados.");
  expect(describeOutcome(outcome("daemon", 1, false))).toBe("1 resultado.");
  expect(describeOutcome(outcome("daemon", 12, false))).toBe("12 resultados.");
  expect(describeOutcome(outcome("daemon", SEARCH_LIMIT, true))).toBe(
    `Se muestran los primeros ${SEARCH_LIMIT} resultados. Hay más: afina la búsqueda.`,
  );
});
```

**What it does** — covers zero, one, many and the bound.

**`0 resultados.` is not a formality.** An empty grid with no line is ambiguous — did the daemon
look and find nothing, or did something fail? Stating the zero resolves it.

`1 resultado.` pins the singular. `1 resultados` is a small thing that makes a user trust the rest
of the interface less.

The truncated case interpolates `SEARCH_LIMIT` rather than hardcoding 200, so raising the limit
does not silently invalidate the message this test claims to check.

**Dependencies** — `describeOutcome`, `outcome`, `SEARCH_LIMIT`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — `truncated` for the daemon source means `length >= SEARCH_LIMIT`, computed
by the caller in `src/App.tsx`.

---

## fn describe_outcome_never_hides_a_degraded_fallback

**Identification** — top-level `test(...)` case. Marker
`// md:fn describe_outcome_never_hides_a_degraded_fallback`.

**Code** — complete and verbatim:

```ts
// md:fn describe_outcome_never_hides_a_degraded_fallback
test("describe_outcome_never_hides_a_degraded_fallback", () => {
  for (const count of [0, 3, SEARCH_LIMIT]) {
    for (const truncated of [false, true]) {
      expect(describeOutcome(outcome("fallback", count, truncated))).toBe(
        "El daemon no tiene búsqueda disponible: filtrando solo las notas ya cargadas. Puede haber coincidencias que no ves.",
      );
    }
  }
});
```

**What it does** — asserts the warning survives **every** combination of count and truncation.

This is the most important case in the file. The failure it prevents is precise: a fallback that
found zero notes rendering an empty grid with either no line or a cheerful `0 resultados.` — which
the user would read as *"that note does not exist"* when it exists in the daemon and the client
simply could not reach the index. The browser check exercises exactly that scenario.

Looping over both parameters rather than asserting one case pins the message as **unconditional**.
An implementation that special-cased zero, or that reused the truncation branch, would pass a
single-case test and fail this one.

`SEARCH_LIMIT` is in the count list to cover a fallback that happens to hold as many notes as a
full search would — the state where the degradation is least visible from the numbers alone.

**Dependencies** — `describeOutcome`, `outcome`, `SEARCH_LIMIT`.

**Used by** — nothing; test cases are leaves.

**Repeated context** — `App.tsx` renders this with `data-source="fallback"`, which the stylesheet
turns into a warning-coloured rule; the attribute is also what the browser check asserts on.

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

- `src/search/search.ts` — the module under test (INFERRED)
- `src/api/http.ts` — supplies `DaemonError` (INFERRED)
- `src/api/types.ts` — supplies the `Note` shape and `INBOX_NOTEBOOK_ID` (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- none — test files are entry points, never imported (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- User-facing strings are asserted verbatim; changing a promise means changing a test.
- The fallback warning is asserted as unconditional, over every count and both truncation values.
- The 503 boundary is pinned in both directions, and on status rather than on message text.
- The accent gap is asserted as a limitation, so closing it must be deliberate.
- Fixtures are complete records, never a cast or a `Partial`.
- Tests are top-level `test(...)` calls; no `describe` container.
- The file runs under the `node` Vitest environment; nothing here may touch the DOM.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `note` fixture builder | `// md:fn note` |
| 3 | `outcome` fixture builder | `// md:fn outcome` |
| 4 | normalization test | `// md:fn normalize_query_trims_but_never_folds` |
| 5 | case-folding test | `// md:fn matches_query_is_case_insensitive_over_title_and_body` |
| 6 | blank-query test | `// md:fn matches_query_treats_a_blank_query_as_matching_everything` |
| 7 | accent-gap test | `// md:fn matches_query_does_not_fold_accents` |
| 8 | filter-order test | `// md:fn filter_in_memory_preserves_the_daemon_order` |
| 9 | 503-boundary test | `// md:fn is_search_unavailable_matches_only_the_daemon_503` |
| 10 | listing-notice test | `// md:fn describe_outcome_says_nothing_only_when_the_listing_is_complete` |
| 11 | daemon-notice test | `// md:fn describe_outcome_counts_daemon_results_and_admits_the_bound` |
| 12 | fallback-notice test | `// md:fn describe_outcome_never_hides_a_degraded_fallback` |
