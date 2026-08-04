// md:Overview
import { useEffect, useState } from "react";
import type { ReactElement } from "react";

import { loadDaemonConfig } from "./api/config";
import type { ChangeStreamStatus } from "./api/events";
import { openChangeStream } from "./api/events";
import { listNotes } from "./api/notes";
import type { Note } from "./api/types";
import styles from "./App.module.css";

// md:DAEMON
const DAEMON = loadDaemonConfig(import.meta.env, window.location.origin);

// md:fn describeError
export function describeError(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

// md:fn App
export function App(): ReactElement {
  const [notes, setNotes] = useState<Note[]>([]);
  const [status, setStatus] = useState<ChangeStreamStatus>("connecting");
  const [error, setError] = useState<string | undefined>(undefined);
  const [revision, setRevision] = useState(0);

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

  return (
    <div className={styles.shell}>
      <header className={styles.header}>
        <h1 className={styles.title}>Keeplin</h1>
        <p className={styles.endpoint}>{DAEMON.baseUrl}</p>
        <span className={styles.status} data-status={status}>
          {status}
        </span>
      </header>
      <main className={styles.main}>
        {error !== undefined && <p className={styles.error}>{error}</p>}
        <ul className={styles.notes}>
          {notes.map((note) => (
            <li className={styles.note} key={note.id}>
              <span className={styles.noteTitle}>{note.title}</span>
              <time className={styles.noteDate} dateTime={note.updated_at}>
                {note.updated_at}
              </time>
            </li>
          ))}
        </ul>
      </main>
    </div>
  );
}
