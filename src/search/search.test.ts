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

// md:fn normalize_query_trims_but_never_folds
test("normalize_query_trims_but_never_folds", () => {
  expect(normalizeQuery("  pan  ")).toBe("pan");
  expect(normalizeQuery("   ")).toBe("");
  expect(normalizeQuery("Café")).toBe("Café");
});

// md:fn matches_query_is_case_insensitive_over_title_and_body
test("matches_query_is_case_insensitive_over_title_and_body", () => {
  const target = note("Receta de PAN", "500 g harina");
  expect(matchesQuery(target, "pan")).toBe(true);
  expect(matchesQuery(target, "HARINA")).toBe(true);
  expect(matchesQuery(target, "levadura")).toBe(false);
});

// md:fn matches_query_treats_a_blank_query_as_matching_everything
test("matches_query_treats_a_blank_query_as_matching_everything", () => {
  const target = note("", "");
  expect(matchesQuery(target, "")).toBe(true);
  expect(matchesQuery(target, "   ")).toBe(true);
});

// md:fn matches_query_does_not_fold_accents
test("matches_query_does_not_fold_accents", () => {
  expect(matchesQuery(note("Café", ""), "cafe")).toBe(false);
  expect(matchesQuery(note("Café", ""), "café")).toBe(true);
});

// md:fn filter_in_memory_preserves_the_daemon_order
test("filter_in_memory_preserves_the_daemon_order", () => {
  const notes = [note("pan", ""), note("agua", ""), note("panela", "")];
  expect(filterInMemory(notes, "pan").map((entry) => entry.id)).toEqual([
    "pan",
    "panela",
  ]);
});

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

// md:fn describe_outcome_says_nothing_only_when_the_listing_is_complete
test("describe_outcome_says_nothing_only_when_the_listing_is_complete", () => {
  expect(describeOutcome(outcome("listing", 7, false))).toBeUndefined();
  expect(describeOutcome(outcome("listing", 50, true))).toBe(
    "Se muestran las primeras 50 notas. Hay más: usa el buscador para encontrarlas.",
  );
});

// md:fn describe_outcome_counts_daemon_results_and_admits_the_bound
test("describe_outcome_counts_daemon_results_and_admits_the_bound", () => {
  expect(describeOutcome(outcome("daemon", 0, false))).toBe("0 resultados.");
  expect(describeOutcome(outcome("daemon", 1, false))).toBe("1 resultado.");
  expect(describeOutcome(outcome("daemon", 12, false))).toBe("12 resultados.");
  expect(describeOutcome(outcome("daemon", SEARCH_LIMIT, true))).toBe(
    `Se muestran los primeros ${SEARCH_LIMIT} resultados. Hay más: afina la búsqueda.`,
  );
});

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
