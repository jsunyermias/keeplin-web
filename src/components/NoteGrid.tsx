// md:Overview
import type { ReactElement } from "react";

import type { Note } from "../api/types";
import { NoteCard } from "./NoteCard";
import styles from "./NoteGrid.module.css";

// md:fn partitionByPin
export function partitionByPin(notes: Note[]): { pinned: Note[]; rest: Note[] } {
  return {
    pinned: notes.filter((note) => note.is_pinned),
    rest: notes.filter((note) => !note.is_pinned),
  };
}

// md:fn NoteGrid
export function NoteGrid({ notes }: { notes: Note[] }): ReactElement {
  const { pinned, rest } = partitionByPin(notes);
  return (
    <div className={styles.stack}>
      {pinned.length > 0 && (
        <section className={styles.section}>
          <h2 className={styles.legend}>Fijadas</h2>
          <div className={styles.columns}>
            {pinned.map((note) => (
              <NoteCard key={note.id} note={note} />
            ))}
          </div>
        </section>
      )}
      <section className={styles.section}>
        {pinned.length > 0 && <h2 className={styles.legend}>Otras</h2>}
        <div className={styles.columns}>
          {rest.map((note) => (
            <NoteCard key={note.id} note={note} />
          ))}
        </div>
      </section>
    </div>
  );
}
