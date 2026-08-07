# `src/search/search.ts` — searching the daemon, and admitting what is not shown

Self-contained companion for `src/search/search.ts`. It documents **every code block of the
source file, in source order, with its complete code embedded** — a reader with only this file
must be able to understand and modify the module without opening anything else, so project-wide
conventions are deliberately re-explained here (hyper-redundancy is intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here; grep it
in either direction. Each block section covers, in this fixed order: **Identification**,
**Code**, **What it does**, **Dependencies**, **Used by**, **Repeated context**.

---

## The defect this module exists to fix

Before this module, search filtered the fifty notes already in memory. **A match on note 51 was
invisible and the user was told nothing** — no count, no "showing 50 of N", nothing. That is worse
than a missing feature: the application answered a question it had not actually asked the daemon,
and answered it wrongly with a straight face.

`keeplin-daemon` has had the answer all along. `keeplin-daemon/src/search.rs` maintains an FTS5
index over title, body, **tags and notebook name**, with prefix matching, and
`keeplin-daemon/src/rest.rs` exposes it at `GET /search`. `src/api/notes.ts` has wrapped it since
the bootstrap and nothing called it.

So the fix has two halves, and **the second half is the one that matters**:

1. Ask the daemon instead of filtering locally.
2. Say what the result set is bounded by, every time it is bounded.

A search that returns the first 200 of 900 matches and says nothing has the same defect as the
old one, just further along. Every function below that produces a string exists for the second
half.

---

## Overview

**Identification** — file-level block: the imports. Marker `// md:Overview`.

**Code** — complete and verbatim:

```ts
// md:Overview
import { DaemonError } from "../api/http";
import type { Note } from "../api/types";
```

**What it does** — brings in the daemon's error class and the wire shape.

`DaemonError` is a **value** import, not type-only: `isSearchUnavailable` uses `instanceof`, which
needs the constructor at run time. `verbatimModuleSyntax` makes the distinction load-bearing —
marking it `import type` would erase it and the guard would throw.

Note what is **absent**: no `fetch`, no `request`, no `searchNotes`. This module decides *what a
result means*; `src/App.tsx` performs the call. That separation is why every rule here is
unit-tested with no network and no fake server.

**Dependencies** —
- `../api/http` — `DaemonError`; expects: it carries a numeric `status` and is a real class.
- `../api/types` — `Note`.

**Used by** — every block below.

**Repeated context** — `src/api/http.ts` is the only module that calls `fetch`. Everything else,
including this, works on its outputs.

---

## SEARCH_LIMIT

**Identification** — exported constant `SEARCH_LIMIT`. Marker `// md:SEARCH_LIMIT`.

**Code** — complete and verbatim:

```ts
// md:SEARCH_LIMIT
export const SEARCH_LIMIT = 200;
```

**What it does** — how many results to ask the daemon for.

**The number is chosen against the daemon's own two numbers, and both matter.** `/search` defaults
to `limit: 50` when the parameter is absent — passing nothing would have reproduced the exact
defect this module fixes, one layer down. Its hard ceiling is `MAX_LIMIT = 500` in
`keeplin-daemon/src/search.rs`; asking for more is not an error, it is silently capped, which
would make the truncation notice lie.

200 sits between them: far enough above 50 that a normal query is complete, far enough below 500
that the value is unambiguous. It is a bound, and when it binds the user is told — that is what
`describeOutcome` is for.

**Dependencies** — none, but it is coupled to `keeplin-daemon`'s `MAX_LIMIT` by a constraint no
tool checks. If the daemon ever lowers that ceiling below 200, this becomes a silent cap and the
notice becomes wrong.

**Used by** — `src/App.tsx` (the request) and `describeOutcome` indirectly, via the `truncated`
flag the caller computes.

**Repeated context** — `keeplin` is read-only from this repository. This number tracks a value
over there; it does not set it.

---

## DEBOUNCE_MS

**Identification** — exported constant `DEBOUNCE_MS`. Marker `// md:DEBOUNCE_MS`.

**Code** — complete and verbatim:

```ts
// md:DEBOUNCE_MS
export const DEBOUNCE_MS = 250;
```

**What it does** — how long typing must pause before the request goes out.

Without it, "levadura" is eight requests, seven of them already stale before they land. The daemon
is local and would survive that; the **user interface** would not necessarily, because responses
can arrive out of order and the last one to land wins rather than the last one sent.

`src/App.tsx` also aborts the in-flight request on every change, so the debounce is the first of
two defences and abortion is the second. Neither alone is enough: the debounce still lets a slow
response race a fast one across a long pause.

250 ms is below the ~300 ms where typing starts to feel laggy and above the ~100 ms where a
moderate typist still fires several requests per word. It was not measured; it is a common default
and it is stated as a default rather than as a finding.

**Dependencies** — none.

**Used by** — `src/App.tsx`, as the `setTimeout` delay in the search effect.

**Repeated context** — verified in a real browser: eight keystrokes produce exactly one request to
`/search`.

---

## SearchSource

**Identification** — exported type alias `SearchSource`. Marker `// md:SearchSource`.

**Code** — complete and verbatim:

```ts
// md:SearchSource
export type SearchSource = "listing" | "daemon" | "fallback";
```

**What it does** — names the three genuinely different ways the notes on screen were obtained.

- `listing` — no query. These are the notes `listNotes` returned, capped at a page.
- `daemon` — the FTS5 index answered. Complete up to `SEARCH_LIMIT`.
- `fallback` — `/search` returned 503 and this filtered what was already in memory. **Incomplete
  by an unknown amount.**

They are kept apart because **the user needs a different sentence for each**, and because merging
`daemon` and `fallback` into "search results" is exactly the lie this module removes: one of them
searched everything and one searched fifty notes, and they look identical on screen.

A string union rather than an enum: `tsconfig.json` sets `erasableSyntaxOnly`, so a TypeScript
`enum` emits runtime code and is a compile error here.

**Dependencies** — none.

**Used by** — `SearchOutcome`, `describeOutcome`, and `src/App.tsx`, which also puts the value on
a `data-source` attribute so the degraded case can be styled — and so a browser test can assert
which path ran.

**Repeated context** — adding a fourth source means adding an arm to `describeOutcome`; there is
no exhaustiveness check that would catch a missing one, and that is stated rather than assumed.

---

## SearchOutcome

**Identification** — exported interface `SearchOutcome`. Marker `// md:SearchOutcome`.

**Code** — complete and verbatim:

```ts
// md:SearchOutcome
export interface SearchOutcome {
  source: SearchSource;
  notes: Note[];
  truncated: boolean;
}
```

**What it does** — the notes to render, plus everything needed to describe them honestly.

**`truncated` is carried, not derived.** `describeOutcome` cannot compute it: for the `daemon`
source it means `length >= SEARCH_LIMIT`, and for the `listing` source it means the page carried a
`next_page_token` — a fact that lives in the HTTP response and is gone by the time this type is
built. Only the caller knows, so only the caller can set it.

The notes and their description travel as one value so they cannot disagree. A separate
`notice` state would eventually render a count from one render beside a list from another.

**Dependencies** — `SearchSource` above, `Note`.

**Used by** — `describeOutcome`; `src/App.tsx` holds one of these in state.

**Repeated context** — `truncated` is `false` for `fallback` and unread there: the fallback's
incompleteness has nothing to do with a limit being hit, so the flag would be meaningless. The
test asserts the message is the same for both values, which pins that.

---

## fn normalizeQuery

**Identification** — exported function `normalizeQuery(raw: string): string`. Marker
`// md:fn normalizeQuery`.

**Code** — complete and verbatim:

```ts
// md:fn normalizeQuery
export function normalizeQuery(raw: string): string {
  return raw.trim();
}
```

**What it does** — trims, and nothing else.

**What it deliberately does not do is the point.** It does not lowercase and it does not strip
accents. The value goes to the daemon's FTS5 index, which does its own tokenizing and case
folding; pre-folding here would mean two normalizations fighting, and the client's would be the
cruder one.

Trimming is done because `"   "` must count as *no query* — a stray space must not switch the
screen from "your notes" to "search results for nothing".

**Dependencies** — none.

**Used by** — `src/App.tsx`, which compares the result against `""` to decide whether to search at
all.

**Repeated context** — the empty-query case never reaches the daemon. `/search` with an empty `q`
would return the whole index; that is not what an empty search box means.

---

## fn matchesQuery

**Identification** — exported function `matchesQuery(note: Note, query: string): boolean`. Marker
`// md:fn matchesQuery`.

**Code** — complete and verbatim:

```ts
// md:fn matchesQuery
export function matchesQuery(note: Note, query: string): boolean {
  const needle = query.trim().toLowerCase();
  return (
    needle === "" ||
    note.title.toLowerCase().includes(needle) ||
    note.body.toLowerCase().includes(needle)
  );
}
```

**What it does** — the client-side substring match, over title and body, case-insensitively.

**It moved here from `src/App.tsx`, and that move is what made it testable.** `App.tsx` reads
`window.location.origin` at module scope, so importing it needs a DOM the `node` Vitest
environment does not have; the function was exported "so it could be tested" and never was.
In a module that touches nothing, it is covered.

**It is now the degraded path, not the search.** Three limits, all real:

- It sees only the notes already loaded — the original defect, now confined to the 503 case.
- `toLowerCase` is not locale-aware and does not fold diacritics, so **`cafe` does not match
  `café`**. There is a test asserting exactly that, because it is a genuine gap in a
  Spanish-language application and not something to discover from a bug report.
- It matches title and body only. The daemon's index also covers tags and notebook name, so the
  fallback finds strictly less than the real search — by a margin the user cannot see.

Fixing the accents here with `Intl.Collator` or `String.normalize` was considered and rejected:
it would make the fallback better at the cost of making it *look* like the real thing, and the
honest move is to make the degradation visible instead.

**Dependencies** — `Note`; expects: `title` and `body` are always strings, never `null`.

**Used by** — `filterInMemory` below.

**Repeated context** — an empty needle matches everything, so this stays correct if it is ever
called with a blank query.

---

## fn filterInMemory

**Identification** — exported function `filterInMemory(notes: Note[], query: string): Note[]`.
Marker `// md:fn filterInMemory`.

**Code** — complete and verbatim:

```ts
// md:fn filterInMemory
export function filterInMemory(notes: Note[], query: string): Note[] {
  return notes.filter((note) => matchesQuery(note, query));
}
```

**What it does** — applies `matchesQuery` across a list, preserving the daemon's order.

It is one line and it is still its own function, because it names the thing the caller means:
`App.tsx` reads `filterInMemory(notes, needle)` in the 503 branch, and the name says the search
became local. `notes.filter(...)` inline would not.

**Dependencies** — `matchesQuery` above.

**Used by** — `src/App.tsx`, only in the `isSearchUnavailable` branch.

**Repeated context** — ordering comes from the daemon; nothing in this repository sorts notes.

---

## fn isSearchUnavailable

**Identification** — exported function `isSearchUnavailable(error: unknown): boolean`. Marker
`// md:fn isSearchUnavailable`.

**Code** — complete and verbatim:

```ts
// md:fn isSearchUnavailable
export function isSearchUnavailable(error: unknown): boolean {
  return error instanceof DaemonError && error.status === 503;
}
```

**What it does** — distinguishes "this daemon has no search index" from every other failure.

**503 is a documented state, not a malfunction.** `keeplin-daemon/src/main.rs` calls
`search::start(...)`, which returns `Option<SearchHandle>`; if the in-memory index cannot be
opened, it logs a warning, returns `None`, and **the daemon keeps serving everything else**. The
route then answers `503 "search unavailable"`. A daemon in that state is healthy — it just cannot
search — so degrading to a local filter is right, and showing an error banner would be wrong.

Every other failure is *not* handled here. A 500 from a broken query, a network drop, a 401 — those
go to the error line, because they mean something is wrong that the user or the maintainer should
see. The test pins that boundary in both directions, including for a plain `Error` whose *message*
is `"search unavailable"`: the string is not the signal, the status is.

It takes `unknown` because that is what a rejected promise carries, and it must not throw on a
non-object.

**Dependencies** — `DaemonError` from `../api/http`; expects: `request` throws it, with the
response's status, for every non-2xx.

**Used by** — `src/App.tsx`, in the search effect's `catch`.

**Repeated context** — `readErrorMessage` in `../api/http` reads the daemon's plain-text body, so
the message on a 503 is literally `search unavailable`. This function does not look at it.

---

## fn describeOutcome

**Identification** — exported function
`describeOutcome(outcome: SearchOutcome): string | undefined`. Marker `// md:fn describeOutcome`.

**Code** — complete and verbatim:

```ts
// md:fn describeOutcome
export function describeOutcome(outcome: SearchOutcome): string | undefined {
  const count = outcome.notes.length;
  if (outcome.source === "fallback") {
    return "El daemon no tiene búsqueda disponible: filtrando solo las notas ya cargadas. Puede haber coincidencias que no ves.";
  }
  if (outcome.source === "daemon") {
    return outcome.truncated
      ? `Se muestran los primeros ${count} resultados. Hay más: afina la búsqueda.`
      : `${count} ${count === 1 ? "resultado" : "resultados"}.`;
  }
  return outcome.truncated
    ? `Se muestran las primeras ${count} notas. Hay más: usa el buscador para encontrarlas.`
    : undefined;
}
```

**What it does** — turns an outcome into the one sentence the user needs, or into nothing.

**This function is the actual fix.** Calling `/search` was the easy half.

**`undefined` is returned in exactly one case: an untruncated listing.** That is the only state
where what is on screen is provably everything there is, and it is the only state that earns
silence. Every other state has something the user cannot otherwise know:

| Source | Truncated | Says |
|---|---|---|
| `listing` | no | *nothing* — the screen is complete |
| `listing` | yes | there are more notes than these; search to reach them |
| `daemon` | no | the count, so the search is visibly real |
| `daemon` | yes | the bound was hit; there are more matches |
| `fallback` | either | **the index is unavailable and matches are being missed** |

The count is shown even when nothing is truncated, and that is deliberate: `0 resultados.` is the
difference between "the daemon looked and found nothing" and "something is broken". Without it, an
empty grid is ambiguous.

**The `fallback` message is the most important string in this module**, and it ignores both `count`
and `truncated` — the browser check shows the case where it renders beside *zero* cards while the
note the user is looking for exists in the daemon. Without this line the screen would read as
"no such note", which is false. `App.tsx` renders it with `data-source="fallback"`, which the
stylesheet turns into a warning-coloured rule.

The singular/plural arm exists because `1 resultados` is the kind of detail that makes a user
trust the rest of the interface less.

**Spanish, and untranslated.** There is no i18n layer in this repository and adding one is a
decision, not a refactor. Every user-facing string is Spanish and hardcoded, consistently with
every other component.

**Dependencies** — `SearchOutcome` above.

**Used by** — `src/App.tsx`, whose result is rendered above the content region in both modes.

**Repeated context** — the strings are asserted verbatim in `search.test.ts`. That is deliberate:
these sentences *are* the feature, so changing one should require changing a test that says what
it used to promise.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2; CI
publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the same
ignored `graphify-out/` layout locally. Download or generate the graph for this exact commit
before refreshing EXTRACTED relationships; local Graphify is never required to use this
companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `SearchOutcome` — defined here; what is on screen plus why (INFERRED)
- `describeOutcome` — defined here; the honesty line (INFERRED)
- `isSearchUnavailable` — defined here; the 503-is-not-an-error rule (INFERRED)
- `matchesQuery` — defined here; moved out of `App.tsx`, where it could not be tested (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/api/http.ts` — supplies `DaemonError` (INFERRED)
- `src/api/types.ts` — supplies the `Note` shape (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/App.tsx` — performs the request and renders the notice (INFERRED)
- `src/search/search.test.ts` — the unit tests (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- A bounded result set is always described; silence means the screen is complete.
- A degraded fallback is never presented as a search.
- 503 from `/search` is a supported daemon state, not an error to surface.
- Every other failure surfaces; the status decides, never the message string.
- `truncated` is supplied by the caller, never inferred here.
- This module performs no I/O and touches no DOM.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `SEARCH_LIMIT` constant | `// md:SEARCH_LIMIT` |
| 3 | `DEBOUNCE_MS` constant | `// md:DEBOUNCE_MS` |
| 4 | `SearchSource` type | `// md:SearchSource` |
| 5 | `SearchOutcome` interface | `// md:SearchOutcome` |
| 6 | `normalizeQuery` function | `// md:fn normalizeQuery` |
| 7 | `matchesQuery` function | `// md:fn matchesQuery` |
| 8 | `filterInMemory` function | `// md:fn filterInMemory` |
| 9 | `isSearchUnavailable` function | `// md:fn isSearchUnavailable` |
| 10 | `describeOutcome` function | `// md:fn describeOutcome` |
