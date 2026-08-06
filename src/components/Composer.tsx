// md:Overview
import { useState } from "react";
import type { ReactElement } from "react";

import styles from "./Composer.module.css";

// md:fn Composer
export function Composer({
  onCreate,
}: {
  onCreate: (draft: { title: string; body: string }) => void;
}): ReactElement {
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");

  function close(): void {
    if (title.trim() !== "" || body.trim() !== "") {
      onCreate({ title: title.trim(), body: body.trim() });
    }
    setTitle("");
    setBody("");
    setOpen(false);
  }

  if (!open) {
    return (
      <button
        className={styles.collapsed}
        onClick={() => setOpen(true)}
        type="button"
      >
        Escribe una nota…
      </button>
    );
  }

  return (
    <form
      className={styles.expanded}
      onSubmit={(event) => {
        event.preventDefault();
        close();
      }}
    >
      <input
        aria-label="Título"
        className={styles.title}
        onChange={(event) => setTitle(event.target.value)}
        placeholder="Título"
        value={title}
      />
      <textarea
        aria-label="Nota"
        className={styles.body}
        onChange={(event) => setBody(event.target.value)}
        placeholder="Escribe una nota…"
        rows={4}
        value={body}
      />
      <div className={styles.actions}>
        <button className={styles.submit} type="submit">
          Guardar
        </button>
      </div>
    </form>
  );
}
