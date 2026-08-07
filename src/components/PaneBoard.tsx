// md:Overview
import type { ReactElement } from "react";

import type { Note } from "../api/types";
import { MAX_PANES } from "../layout/layout";
import { NotePane } from "./NotePane";
import styles from "./PaneBoard.module.css";

// md:fn PaneBoard
export function PaneBoard({
  panes,
  onPaneCount,
  onClearPane,
}: {
  panes: (Note | null)[];
  onPaneCount: (count: number) => void;
  onClearPane: (position: number) => void;
}): ReactElement {
  return (
    <div className={styles.board}>
      <div className={styles.toolbar}>
        <span className={styles.tally}>
          {panes.length} de {MAX_PANES}
        </span>
        <button
          className={styles.control}
          disabled={panes.length <= 1}
          onClick={() => onPaneCount(panes.length - 1)}
          type="button"
        >
          Quitar panel
        </button>
        <button
          className={styles.control}
          disabled={panes.length >= MAX_PANES}
          onClick={() => onPaneCount(panes.length + 1)}
          type="button"
        >
          Añadir panel
        </button>
      </div>
      <div className={styles.panes}>
        {panes.map((note, position) => (
          <NotePane
            key={position}
            note={note}
            onClear={() => onClearPane(position)}
            position={position}
          />
        ))}
      </div>
    </div>
  );
}
