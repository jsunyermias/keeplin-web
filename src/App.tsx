// md:Overview
import { useEffect, useMemo, useState } from "react";
import type { ReactElement } from "react";

import { loadDaemonConfig } from "./api/config";
import type { ChangeStreamStatus } from "./api/events";
import { openChangeStream } from "./api/events";
import { createNote, listNotes } from "./api/notes";
import type { Note } from "./api/types";
import styles from "./App.module.css";
import { Composer } from "./components/Composer";
import { NoteGrid } from "./components/NoteGrid";

// md:DAEMON
const DAEMON = loadDaemonConfig(import.meta.env, window.location.origin);

// md:VIEWS
const VIEWS = [
  "Notas",
  "Destacadas",
  "Cuadernos",
  "Etiquetas",
  "Papelera",
] as const;

// md:fn describeError
export function describeError(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

// md:fn matchesQuery
export function matchesQuery(note: Note, query: string): boolean {
  const needle = query.trim().toLowerCase();
  return (
    needle === "" ||
    note.title.toLowerCase().includes(needle) ||
    note.body.toLowerCase().includes(needle)
  );
}

// md:fn App
export function App(): ReactElement {
  const [notes, setNotes] = useState<Note[]>([]);
  const [status, setStatus] = useState<ChangeStreamStatus>("connecting");
  const [error, setError] = useState<string | undefined>(undefined);
  const [revision, setRevision] = useState(0);
  const [query, setQuery] = useState("");
  const [view, setView] = useState<string>(VIEWS[0]);

  useEffect(() => {
    const controller = new AbortController();
    listNotes(DAEMON, { page_size: 50 }, controller.signal)
      .then((page) => {
        setNotes(page.items);
        setError(undefined);
      })
      .catch((cause: unknown) => {
        if (!controller.signal.aborted) {
          setError(describeError(cause));
        }
      });
    return () => {
      controller.abort();
    };
  }, [revision]);

  useEffect(() => {
    return openChangeStream(DAEMON, {
      onFrame: () => {
        setRevision((current) => current + 1);
      },
      onStatus: setStatus,
    });
  }, []);

  const visible = useMemo(
    () => notes.filter((note) => matchesQuery(note, query)),
    [notes, query],
  );

  return (
    <div className={styles.shell}>
      <header className={styles.topbar}>
        <span className={styles.brand}>Keeplin</span>
        <input
          aria-label="Buscar"
          className={styles.search}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Buscar en las notas"
          type="search"
          value={query}
        />
        <span className={styles.status} data-status={status}>
          {status}
        </span>
      </header>
      <nav aria-label="Vistas" className={styles.rail}>
        {VIEWS.map((name) => (
          <button
            aria-current={name === view || undefined}
            className={styles.railItem}
            key={name}
            onClick={() => setView(name)}
            type="button"
          >
            {name}
          </button>
        ))}
      </nav>
      <main className={styles.main}>
        <div className={styles.composer}>
          <Composer
            onCreate={(draft) => {
              createNote(DAEMON, draft)
                .then(() => setRevision((current) => current + 1))
                .catch((cause: unknown) => setError(describeError(cause)));
            }}
          />
        </div>
        {error !== undefined && <p className={styles.error}>{error}</p>}
        {visible.length === 0 ? (
          <p className={styles.empty}>Nada que mostrar todavía.</p>
        ) : (
          <NoteGrid notes={visible} />
        )}
      </main>
    </div>
  );
}
