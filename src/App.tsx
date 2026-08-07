// md:Overview
import { useEffect, useMemo, useState } from "react";
import type { ReactElement } from "react";

import { loadDaemonConfig } from "./api/config";
import type { ChangeStreamStatus } from "./api/events";
import { openChangeStream } from "./api/events";
import { listNotebooks } from "./api/notebooks";
import { createNote, listNotes, searchNotes } from "./api/notes";
import type { Note, Notebook, Uuid } from "./api/types";
import type { LayoutStorage } from "./layout/layout";
import {
  nextPaneIndex,
  readLayout,
  resolvePanes,
  withNoteInPane,
  withPaneCount,
  writeLayout,
} from "./layout/layout";
import type { SearchOutcome } from "./search/search";
import {
  DEBOUNCE_MS,
  SEARCH_LIMIT,
  describeOutcome,
  filterInMemory,
  isSearchUnavailable,
  normalizeQuery,
} from "./search/search";
import styles from "./App.module.css";
import { AppShell, VIEWS } from "./components/AppShell";
import { Composer } from "./components/Composer";
import { NoteGrid } from "./components/NoteGrid";
import { NoteTree } from "./components/NoteTree";
import { PaneBoard } from "./components/PaneBoard";

// md:DAEMON
const DAEMON = loadDaemonConfig(import.meta.env, window.location.origin);

// md:fn browserStorage
export function browserStorage(): LayoutStorage | undefined {
  try {
    return window.localStorage;
  } catch {
    return undefined;
  }
}

// md:fn describeError
export function describeError(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

// md:fn App
export function App(): ReactElement {
  const [notes, setNotes] = useState<Note[]>([]);
  const [more, setMore] = useState(false);
  const [notebooks, setNotebooks] = useState<Notebook[]>([]);
  const [status, setStatus] = useState<ChangeStreamStatus>("connecting");
  const [error, setError] = useState<string | undefined>(undefined);
  const [revision, setRevision] = useState(0);
  const [query, setQuery] = useState("");
  const [outcome, setOutcome] = useState<SearchOutcome>({
    source: "listing",
    notes: [],
    truncated: false,
  });
  const [view, setView] = useState<string>(VIEWS[0]);
  const [layout, setLayout] = useState(() => readLayout(browserStorage()));

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      listNotes(DAEMON, { page_size: 50 }, controller.signal),
      listNotebooks(DAEMON, {}, controller.signal),
    ])
      .then(([page, shelf]) => {
        setNotes(page.items);
        setMore(page.next_page_token !== undefined);
        setNotebooks(shelf.items);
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

  useEffect(() => {
    writeLayout(browserStorage(), layout);
  }, [layout]);

  useEffect(() => {
    const needle = normalizeQuery(query);
    if (needle === "") {
      setOutcome({ source: "listing", notes, truncated: more });
      return;
    }
    const controller = new AbortController();
    const timer = setTimeout(() => {
      searchNotes(DAEMON, { q: needle, limit: SEARCH_LIMIT }, controller.signal)
        .then((found) => {
          setOutcome({
            source: "daemon",
            notes: found,
            truncated: found.length >= SEARCH_LIMIT,
          });
        })
        .catch((cause: unknown) => {
          if (controller.signal.aborted) {
            return;
          }
          if (isSearchUnavailable(cause)) {
            setOutcome({
              source: "fallback",
              notes: filterInMemory(notes, needle),
              truncated: false,
            });
          } else {
            setError(describeError(cause));
          }
        });
    }, DEBOUNCE_MS);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query, notes, more]);

  const visible = outcome.notes;
  const notice = describeOutcome(outcome);
  const panes = useMemo(() => resolvePanes(layout, notes), [layout, notes]);
  const occupied = layout.panes.filter((id): id is Uuid => id !== null);

  return (
    <AppShell
      mode={layout.mode}
      onModeChange={(mode) => setLayout((current) => ({ ...current, mode }))}
      onQueryChange={setQuery}
      onViewChange={setView}
      query={query}
      secondary={
        layout.mode === "panes" ? (
          <NoteTree
            notebooks={notebooks}
            notes={visible}
            onOpen={(id) =>
              setLayout((current) =>
                withNoteInPane(current, nextPaneIndex(current), id),
              )
            }
            open={occupied}
          />
        ) : undefined
      }
      status={status}
      view={view}
    >
      {error !== undefined && <p className={styles.error}>{error}</p>}
      {notice !== undefined && (
        <p className={styles.notice} data-source={outcome.source}>
          {notice}
        </p>
      )}
      {layout.mode === "grid" ? (
        <>
          <div className={styles.composer}>
            <Composer
              onCreate={(draft) => {
                createNote(DAEMON, draft)
                  .then(() => setRevision((current) => current + 1))
                  .catch((cause: unknown) => setError(describeError(cause)));
              }}
            />
          </div>
          {visible.length === 0 ? (
            <p className={styles.empty}>Nada que mostrar todavía.</p>
          ) : (
            <NoteGrid notes={visible} />
          )}
        </>
      ) : (
        <PaneBoard
          onClearPane={(position) =>
            setLayout((current) => withNoteInPane(current, position, null))
          }
          onPaneCount={(count) =>
            setLayout((current) => withPaneCount(current, count))
          }
          panes={panes}
        />
      )}
    </AppShell>
  );
}
