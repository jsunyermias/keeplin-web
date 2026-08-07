// md:Overview
import type { ReactElement, ReactNode } from "react";

import type { ChangeStreamStatus } from "../api/events";
import type { ViewMode } from "../layout/layout";
import styles from "./AppShell.module.css";

// md:VIEWS
export const VIEWS = [
  "Notas",
  "Destacadas",
  "Cuadernos",
  "Etiquetas",
  "Papelera",
] as const;

// md:MODES
export const MODES: { id: ViewMode; label: string }[] = [
  { id: "grid", label: "Cuadrícula" },
  { id: "panes", label: "Paneles" },
];

// md:fn AppShell
export function AppShell({
  mode,
  onModeChange,
  query,
  onQueryChange,
  status,
  view,
  onViewChange,
  secondary,
  children,
}: {
  mode: ViewMode;
  onModeChange: (mode: ViewMode) => void;
  query: string;
  onQueryChange: (query: string) => void;
  status: ChangeStreamStatus;
  view: string;
  onViewChange: (view: string) => void;
  secondary?: ReactNode | undefined;
  children: ReactNode;
}): ReactElement {
  return (
    <div
      className={styles.shell}
      data-secondary={secondary !== undefined || undefined}
    >
      <header className={styles.topbar}>
        <span className={styles.brand}>Keeplin</span>
        <input
          aria-label="Buscar"
          className={styles.search}
          onChange={(event) => onQueryChange(event.target.value)}
          placeholder="Buscar en las notas"
          type="search"
          value={query}
        />
        <div aria-label="Modo de vista" className={styles.modes} role="group">
          {MODES.map((entry) => (
            <button
              aria-pressed={entry.id === mode}
              className={styles.mode}
              key={entry.id}
              onClick={() => onModeChange(entry.id)}
              type="button"
            >
              {entry.label}
            </button>
          ))}
        </div>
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
            onClick={() => onViewChange(name)}
            type="button"
          >
            {name}
          </button>
        ))}
      </nav>
      {secondary !== undefined && (
        <aside aria-label="Navegación secundaria" className={styles.aside}>
          {secondary}
        </aside>
      )}
      <main className={styles.main}>{children}</main>
    </div>
  );
}
