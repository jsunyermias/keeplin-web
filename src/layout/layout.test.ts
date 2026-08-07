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

// md:fn stored
function stored(value: string | null): LayoutStorage {
  return {
    getItem: () => value,
    setItem: () => undefined,
  };
}

// md:fn parse_layout_defaults_when_the_key_is_absent
test("parse_layout_defaults_when_the_key_is_absent", () => {
  expect(parseLayout(null)).toEqual(DEFAULT_LAYOUT);
});

// md:fn parse_layout_defaults_on_a_malformed_payload
test("parse_layout_defaults_on_a_malformed_payload", () => {
  for (const raw of ["", "{", "null", "[]", '"panes"', "17"]) {
    expect(parseLayout(raw)).toEqual(DEFAULT_LAYOUT);
  }
});

// md:fn parse_layout_defaults_on_an_unknown_mode
test("parse_layout_defaults_on_an_unknown_mode", () => {
  const raw = JSON.stringify({ mode: "calendar", panes: [null] });
  expect(parseLayout(raw)).toEqual(DEFAULT_LAYOUT);
});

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

// md:fn parse_layout_empties_a_pane_whose_entry_is_not_an_identifier
test("parse_layout_empties_a_pane_whose_entry_is_not_an_identifier", () => {
  const raw = JSON.stringify({ mode: "panes", panes: ["a", 7, ""] });
  expect(parseLayout(raw)).toEqual({ mode: "panes", panes: ["a", null, null] });
});

// md:fn parse_layout_accepts_a_layout_it_wrote_itself
test("parse_layout_accepts_a_layout_it_wrote_itself", () => {
  const layout: Layout = { mode: "panes", panes: ["a", null, "c"] };
  expect(parseLayout(serializeLayout(layout))).toEqual(layout);
});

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

// md:fn with_pane_count_clamps_into_the_bound_and_keeps_surviving_panes
test("with_pane_count_clamps_into_the_bound_and_keeps_surviving_panes", () => {
  const layout: Layout = { mode: "panes", panes: ["a", "b"] };
  expect(withPaneCount(layout, 3).panes).toEqual(["a", "b", null]);
  expect(withPaneCount(layout, 1).panes).toEqual(["a"]);
  expect(withPaneCount(layout, 0).panes).toEqual(["a"]);
  expect(withPaneCount(layout, 9).panes).toEqual(["a", "b", null]);
  expect(withPaneCount(layout, Number.NaN).panes).toEqual(["a"]);
});

// md:fn with_note_in_pane_ignores_an_index_outside_the_layout
test("with_note_in_pane_ignores_an_index_outside_the_layout", () => {
  const layout: Layout = { mode: "panes", panes: ["a", "b"] };
  expect(withNoteInPane(layout, 1, "z").panes).toEqual(["a", "z"]);
  expect(withNoteInPane(layout, 0, null).panes).toEqual([null, "b"]);
  expect(withNoteInPane(layout, 2, "z")).toBe(layout);
  expect(withNoteInPane(layout, -1, "z")).toBe(layout);
});

// md:fn next_pane_index_prefers_the_first_empty_pane_and_falls_back_to_the_first
test("next_pane_index_prefers_the_first_empty_pane_and_falls_back_to_the_first", () => {
  expect(nextPaneIndex({ mode: "panes", panes: ["a", null, "c"] })).toBe(1);
  expect(nextPaneIndex({ mode: "panes", panes: [null, null] })).toBe(0);
  expect(nextPaneIndex({ mode: "panes", panes: ["a", "b", "c"] })).toBe(0);
});

// md:fn resolve_panes_empties_a_pane_naming_a_note_that_no_longer_exists
test("resolve_panes_empties_a_pane_naming_a_note_that_no_longer_exists", () => {
  const layout: Layout = { mode: "panes", panes: ["a", "gone", null] };
  const resolved = resolvePanes(layout, [note("a"), note("b")]);
  expect(resolved.map((entry) => entry?.id ?? null)).toEqual(["a", null, null]);
});
