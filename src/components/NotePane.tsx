// md:Overview
import type { ReactElement } from "react";

import type { Note } from "../api/types";
import { formatUpdated } from "./NoteCard";
import styles from "./NotePane.module.css";

// md:fn NotePane
export function NotePane({
  note,
  position,
  onClear,
}: {
  note: Note | null;
  position: number;
  onClear: () => void;
}): ReactElement {
  if (note === null) {
    return (
      <section
        aria-label={`Panel ${position + 1}`}
        className={styles.pane}
        data-empty
      >
        <p className={styles.placeholder}>
          Panel vacío. Abre una nota desde el árbol.
        </p>
      </section>
    );
  }
  return (
    <section aria-label={`Panel ${position + 1}`} className={styles.pane}>
      <header className={styles.head}>
        <h2 className={styles.title}>
          {note.title === "" ? "Sin título" : note.title}
        </h2>
        <button
          aria-label={`Vaciar panel ${position + 1}`}
          className={styles.clear}
          onClick={onClear}
          type="button"
        >
          ×
        </button>
      </header>
      <div className={styles.body}>{note.body}</div>
      <footer className={styles.meta}>
        <time dateTime={note.updated_at}>{formatUpdated(note.updated_at)}</time>
        <span className={styles.readonly}>solo lectura</span>
      </footer>
    </section>
  );
}
