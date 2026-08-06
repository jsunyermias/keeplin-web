// md:Overview
import type { Note, Uuid } from "../api/types";

// md:STORAGE_KEY
export const STORAGE_KEY = "keeplin.layout.v1";

// md:MAX_PANES
export const MAX_PANES = 3;

// md:ViewMode
export type ViewMode = "grid" | "panes";

// md:Layout
export interface Layout {
  mode: ViewMode;
  panes: (Uuid | null)[];
}

// md:LayoutStorage
export interface LayoutStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

// md:DEFAULT_LAYOUT
export const DEFAULT_LAYOUT: Layout = { mode: "grid", panes: [null] };

// md:fn isViewMode
export function isViewMode(value: unknown): value is ViewMode {
  return value === "grid" || value === "panes";
}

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

// md:fn serializeLayout
export function serializeLayout(layout: Layout): string {
  return JSON.stringify({ mode: layout.mode, panes: layout.panes });
}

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

// md:fn nextPaneIndex
export function nextPaneIndex(layout: Layout): number {
  const empty = layout.panes.indexOf(null);
  return empty === -1 ? 0 : empty;
}

// md:fn resolvePanes
export function resolvePanes(layout: Layout, notes: Note[]): (Note | null)[] {
  const byId = new Map(notes.map((note) => [note.id, note]));
  return layout.panes.map((id) => (id === null ? null : (byId.get(id) ?? null)));
}
