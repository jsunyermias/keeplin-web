// md:Overview
import type { DaemonConfig } from "./config";
import { request } from "./http";
import type {
  CreateNote,
  Note,
  Page,
  Pagination,
  SearchParams,
  Tag,
  Uuid,
} from "./types";

// md:fn listNotes
export function listNotes(
  config: DaemonConfig,
  page: Pagination = {},
  signal?: AbortSignal,
): Promise<Page<Note>> {
  return request<Page<Note>>(config, "/notes", {
    query: { page_size: page.page_size, page_token: page.page_token },
    signal,
  });
}

// md:fn getNote
export function getNote(
  config: DaemonConfig,
  id: Uuid,
  signal?: AbortSignal,
): Promise<Note> {
  return request<Note>(config, `/notes/${id}`, { signal });
}

// md:fn createNote
export function createNote(
  config: DaemonConfig,
  input: CreateNote,
  signal?: AbortSignal,
): Promise<Note> {
  return request<Note>(config, "/notes", {
    method: "POST",
    body: input,
    signal,
  });
}

// md:fn updateNote
export function updateNote(
  config: DaemonConfig,
  note: Note,
  signal?: AbortSignal,
): Promise<Note> {
  return request<Note>(config, `/notes/${note.id}`, {
    method: "PUT",
    body: note,
    signal,
  });
}

// md:fn deleteNote
export function deleteNote(
  config: DaemonConfig,
  id: Uuid,
  signal?: AbortSignal,
): Promise<void> {
  return request<void>(config, `/notes/${id}`, { method: "DELETE", signal });
}

// md:fn listStarredNotes
export function listStarredNotes(
  config: DaemonConfig,
  signal?: AbortSignal,
): Promise<Note[]> {
  return request<Note[]>(config, "/notes/starred", { signal });
}

// md:fn searchNotes
export function searchNotes(
  config: DaemonConfig,
  params: SearchParams,
  signal?: AbortSignal,
): Promise<Note[]> {
  return request<Note[]>(config, "/search", { query: { ...params }, signal });
}

// md:fn listNoteTags
export function listNoteTags(
  config: DaemonConfig,
  id: Uuid,
  signal?: AbortSignal,
): Promise<Tag[]> {
  return request<Tag[]>(config, `/notes/${id}/tags`, { signal });
}

// md:fn setNoteStarred
export function setNoteStarred(
  config: DaemonConfig,
  id: Uuid,
  starred: boolean,
  signal?: AbortSignal,
): Promise<Note> {
  return request<Note>(config, `/notes/${id}/star`, {
    method: starred ? "POST" : "DELETE",
    signal,
  });
}

// md:fn setNotePinned
export function setNotePinned(
  config: DaemonConfig,
  id: Uuid,
  pinned: boolean,
  signal?: AbortSignal,
): Promise<Note> {
  return request<Note>(config, `/notes/${id}/pin`, {
    method: pinned ? "POST" : "DELETE",
    signal,
  });
}
