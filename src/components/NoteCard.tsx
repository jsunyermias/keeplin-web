// md:Overview
import type { ReactElement } from "react";

import type { Note } from "../api/types";
import styles from "./NoteCard.module.css";

// md:fn formatUpdated
export function formatUpdated(iso: string): string {
  const parsed = new Date(iso);
  return Number.isNaN(parsed.getTime())
    ? iso
    : parsed.toLocaleDateString(undefined, { day: "2-digit", month: "short" });
}

// md:fn NoteCard
export function NoteCard({ note }: { note: Note }): ReactElement {
  return (
    <article className={styles.card} data-pinned={note.is_pinned || undefined}>
      {note.title !== "" && <h3 className={styles.title}>{note.title}</h3>}
      {note.body !== "" && <p className={styles.body}>{note.body}</p>}
      <footer className={styles.meta}>
        <time dateTime={note.updated_at}>{formatUpdated(note.updated_at)}</time>
        {note.is_starred && <span className={styles.flag}>destacada</span>}
      </footer>
    </article>
  );
}
