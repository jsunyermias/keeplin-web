// md:Overview
import { expect, test } from "vitest";

import type { Note, Notebook } from "../api/types";
import { groupByNotebook } from "./NoteTree";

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

// md:fn group_by_notebook_renders_a_notebook_with_no_notes
test("group_by_notebook_renders_a_notebook_with_no_notes", () => {
  const { groups, orphans } = groupByNotebook([notebook("empty")], []);
  expect(groups).toHaveLength(1);
  expect(groups[0]?.notes).toEqual([]);
  expect(orphans).toEqual([]);
});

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
