// md:Overview
import type { ReactElement } from "react";

import type { Note, Notebook, Uuid } from "../api/types";
import styles from "./NoteTree.module.css";

// md:fn groupByNotebook
export function groupByNotebook(
  notebooks: Notebook[],
  notes: Note[],
): { groups: { notebook: Notebook; notes: Note[] }[]; orphans: Note[] } {
  const known = new Set(notebooks.map((notebook) => notebook.id));
  return {
    groups: notebooks.map((notebook) => ({
      notebook,
      notes: notes.filter((note) => note.notebook_id === notebook.id),
    })),
    orphans: notes.filter((note) => !known.has(note.notebook_id)),
  };
}

// md:fn NoteTree
export function NoteTree({
  notebooks,
  notes,
  open,
  onOpen,
}: {
  notebooks: Notebook[];
  notes: Note[];
  open: Uuid[];
  onOpen: (id: Uuid) => void;
}): ReactElement {
  const { groups, orphans } = groupByNotebook(notebooks, notes);
  return (
    <div className={styles.tree}>
      {groups.map(({ notebook, notes: contained }) => (
        <details className={styles.group} key={notebook.id} open>
          <summary className={styles.summary}>
            {notebook.title}
            <span className={styles.tally}>{contained.length}</span>
          </summary>
          <NoteList notes={contained} onOpen={onOpen} open={open} />
        </details>
      ))}
      {orphans.length > 0 && (
        <details className={styles.group} open>
          <summary className={styles.summary}>
            Sin cuaderno
            <span className={styles.tally}>{orphans.length}</span>
          </summary>
          <NoteList notes={orphans} onOpen={onOpen} open={open} />
        </details>
      )}
    </div>
  );
}

// md:fn NoteList
function NoteList({
  notes,
  open,
  onOpen,
}: {
  notes: Note[];
  open: Uuid[];
  onOpen: (id: Uuid) => void;
}): ReactElement {
  if (notes.length === 0) {
    return <p className={styles.empty}>Vacío</p>;
  }
  return (
    <ul className={styles.list}>
      {notes.map((note) => (
        <li key={note.id}>
          <button
            aria-current={open.includes(note.id) || undefined}
            className={styles.entry}
            onClick={() => onOpen(note.id)}
            type="button"
          >
            {note.title === "" ? "Sin título" : note.title}
          </button>
        </li>
      ))}
    </ul>
  );
}
