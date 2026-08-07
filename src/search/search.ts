// md:Overview
import { DaemonError } from "../api/http";
import type { Note } from "../api/types";

// md:SEARCH_LIMIT
export const SEARCH_LIMIT = 200;

// md:DEBOUNCE_MS
export const DEBOUNCE_MS = 250;

// md:SearchSource
export type SearchSource = "listing" | "daemon" | "fallback";

// md:SearchOutcome
export interface SearchOutcome {
  source: SearchSource;
  notes: Note[];
  truncated: boolean;
}

// md:fn normalizeQuery
export function normalizeQuery(raw: string): string {
  return raw.trim();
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

// md:fn filterInMemory
export function filterInMemory(notes: Note[], query: string): Note[] {
  return notes.filter((note) => matchesQuery(note, query));
}

// md:fn isSearchUnavailable
export function isSearchUnavailable(error: unknown): boolean {
  return error instanceof DaemonError && error.status === 503;
}

// md:fn describeOutcome
export function describeOutcome(outcome: SearchOutcome): string | undefined {
  const count = outcome.notes.length;
  if (outcome.source === "fallback") {
    return "El daemon no tiene búsqueda disponible: filtrando solo las notas ya cargadas. Puede haber coincidencias que no ves.";
  }
  if (outcome.source === "daemon") {
    return outcome.truncated
      ? `Se muestran los primeros ${count} resultados. Hay más: afina la búsqueda.`
      : `${count} ${count === 1 ? "resultado" : "resultados"}.`;
  }
  return outcome.truncated
    ? `Se muestran las primeras ${count} notas. Hay más: usa el buscador para encontrarlas.`
    : undefined;
}
