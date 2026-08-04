// md:Overview
import type { DaemonConfig } from "./config";
import { request } from "./http";
import type { Note, Notebook, Page, Pagination, Uuid } from "./types";

// md:fn listNotebooks
export function listNotebooks(
  config: DaemonConfig,
  page: Pagination = {},
  signal?: AbortSignal,
): Promise<Page<Notebook>> {
  return request<Page<Notebook>>(config, "/notebooks", {
    query: { page_size: page.page_size, page_token: page.page_token },
    signal,
  });
}

// md:fn getNotebook
export function getNotebook(
  config: DaemonConfig,
  id: Uuid,
  signal?: AbortSignal,
): Promise<Notebook> {
  return request<Notebook>(config, `/notebooks/${id}`, { signal });
}

// md:fn createNotebook
export function createNotebook(
  config: DaemonConfig,
  title: string,
  signal?: AbortSignal,
): Promise<Notebook> {
  return request<Notebook>(config, "/notebooks", {
    method: "POST",
    body: { title },
    signal,
  });
}

// md:fn updateNotebook
export function updateNotebook(
  config: DaemonConfig,
  notebook: Notebook,
  signal?: AbortSignal,
): Promise<Notebook> {
  return request<Notebook>(config, `/notebooks/${notebook.id}`, {
    method: "PUT",
    body: notebook,
    signal,
  });
}

// md:fn deleteNotebook
export function deleteNotebook(
  config: DaemonConfig,
  id: Uuid,
  signal?: AbortSignal,
): Promise<void> {
  return request<void>(config, `/notebooks/${id}`, {
    method: "DELETE",
    signal,
  });
}

// md:fn listNotesInNotebook
export function listNotesInNotebook(
  config: DaemonConfig,
  id: Uuid,
  signal?: AbortSignal,
): Promise<Note[]> {
  return request<Note[]>(config, `/notebooks/${id}/notes`, { signal });
}
