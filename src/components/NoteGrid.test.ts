// md:Overview
import { expect, test } from "vitest";

import type { Note } from "../api/types";
import { INBOX_NOTEBOOK_ID } from "../api/types";
import { partitionByPin } from "./NoteGrid";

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

// md:fn partition_by_pin_returns_two_empty_groups_for_an_empty_page
test("partition_by_pin_returns_two_empty_groups_for_an_empty_page", () => {
  expect(partitionByPin([])).toEqual({ pinned: [], rest: [] });
});
