// md:Uuid
export type Uuid = string;

// md:Timestamp
export type Timestamp = string;

// md:VersionVector
export type VersionVector = Record<string, number>;

// md:LinkSource
export type LinkSource = "Content" | "Manual";

// md:Bookmark
export interface Bookmark {
  number: number;
  text: string;
  alias: string;
}

// md:NoteLink
export interface NoteLink {
  source: LinkSource;
  raw: string;
  target_note_id?: Uuid;
}

// md:Note
export interface Note {
  id: Uuid;
  title: string;
  body: string;
  notebook_id: Uuid;
  is_todo: boolean;
  todo_due: Timestamp | null;
  todo_completed: Timestamp | null;
  created_at: Timestamp;
  updated_at: Timestamp;
  deleted_at: Timestamp | null;
  alias: string | null;
  bookmarks: Bookmark[];
  links: NoteLink[];
  vv: VersionVector;
  last_writer: string;
  is_pinned: boolean;
  is_starred: boolean;
  sort_key: number;
}

// md:Notebook
export interface Notebook {
  id: Uuid;
  title: string;
  created_at: Timestamp;
  updated_at: Timestamp;
  deleted_at: Timestamp | null;
  alias: string | null;
  vv: VersionVector;
  last_writer: string;
}

// md:Tag
export interface Tag {
  id: Uuid;
  title: string;
  created_at: Timestamp;
  updated_at: Timestamp;
  deleted_at: Timestamp | null;
  vv: VersionVector;
  last_writer: string;
  system: boolean;
}

// md:Resource
export interface Resource {
  id: Uuid;
  note_id: Uuid;
  title: string;
  mime_type: string;
  file_name: string;
  size: number;
  duration_ms: number | null;
  dimensions: [number, number] | null;
  created_at: Timestamp;
  deleted_at: Timestamp | null;
  vv: VersionVector;
  last_writer: string;
}

// md:INBOX_NOTEBOOK_ID
export const INBOX_NOTEBOOK_ID: Uuid = "00000000-0000-0000-0000-000000000000";

// md:Page
export interface Page<T> {
  items: T[];
  next_page_token?: string;
}

// md:Pagination
export interface Pagination {
  page_size?: number | undefined;
  page_token?: string | undefined;
}

// md:CreateNote
export interface CreateNote {
  title: string;
  body?: string;
  notebook_id?: Uuid;
  is_todo?: boolean;
  todo_due?: Timestamp | null;
}

// md:SearchParams
export interface SearchParams {
  q?: string;
  notebook?: Uuid;
  todo?: boolean;
  open?: boolean;
  starred?: boolean;
  pinned?: boolean;
  due_after?: Timestamp;
  due_before?: Timestamp;
  updated_after?: Timestamp;
  updated_before?: Timestamp;
  limit?: number;
}

// md:Deletion
export interface Deletion {
  id: Uuid;
  deleted_at: Timestamp;
  vv: VersionVector;
  last_writer: string;
}

// md:NoteTagChange
export interface NoteTagChange {
  note_id: Uuid;
  tag_id: Uuid;
  updated_at: Timestamp;
  vv: VersionVector;
  last_writer: string;
}

// md:Change
export type Change =
  | ({ op: "note_create" } & { note: Note })
  | ({ op: "note_update" } & { note: Note })
  | ({ op: "note_delete" } & Deletion)
  | ({ op: "notebook_create" } & { notebook: Notebook })
  | ({ op: "notebook_update" } & { notebook: Notebook })
  | ({ op: "notebook_delete" } & Deletion)
  | ({ op: "tag_create" } & { tag: Tag })
  | ({ op: "tag_update" } & { tag: Tag })
  | ({ op: "tag_delete" } & Deletion)
  | ({ op: "note_tag_add" } & NoteTagChange)
  | ({ op: "note_tag_remove" } & NoteTagChange)
  | ({ op: "resource_create" } & { resource: Resource; data?: number[] })
  | ({ op: "resource_delete" } & Deletion);

// md:ChangeOp
export type ChangeOp = Change["op"];

// md:ResyncHint
export interface ResyncHint {
  type: "resync";
}

// md:StreamFrame
export type StreamFrame = Change | ResyncHint;

// md:fn isResyncHint
export function isResyncHint(frame: StreamFrame): frame is ResyncHint {
  return "type" in frame && frame.type === "resync";
}
