# `src/components/Composer.tsx` — the collapsed note composer

Self-contained companion for `src/components/Composer.tsx`. It documents **every code block of
the source file, in source order, with its complete code embedded** — a reader with only this
file must be able to understand and modify the module without opening anything else, so
project-wide conventions are deliberately re-explained here (hyper-redundancy is intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here; grep it
in either direction. Each block section covers, in this fixed order: **Identification**,
**Code**, **What it does**, **Dependencies**, **Used by**, **Repeated context**.

---

## Overview

**Identification** — file-level block: the imports. Marker `// md:Overview`.

**Code** — complete and verbatim:

```tsx
// md:Overview
import { useState } from "react";
import type { ReactElement } from "react";

import styles from "./Composer.module.css";
```

**What it does** — brings in local state, the return type and the scoped class names.

Note what is **absent**: no API import. The composer never calls the daemon. It reports a draft
upward and the caller decides what to do with it, which is what keeps this component testable
without a network and reusable from a mode that creates notes differently.

**Dependencies** —
- `react` — `useState`, `ReactElement`.
- `./Composer.module.css` — the scoped class names.

**Used by** — the block below.

**Repeated context** — the CSS Module import is typed by `src/env.d.ts`.

---

## fn Composer

**Identification** — exported component
`Composer({ onCreate }: { onCreate: (draft: { title: string; body: string }) => void })`. Marker
`// md:fn Composer`.

**Code** — complete and verbatim:

```tsx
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
```

**What it does** — renders a one-line affordance that expands into a title-and-body form, and
hands the finished draft to `onCreate`.

**An empty draft is discarded, not submitted.** `close()` only calls `onCreate` when the trimmed
title or body has content. Keep behaves the same way, and the reason is that the collapsed
composer is easy to open by accident; a stray click must not create an empty note the user then
has to find and delete.

**The collapsed state is a `<button>`, not a styled `<div>`.** It is keyboard-focusable and
announced as activatable for free, which a `div` with an `onClick` is not. Its `cursor: text` in
the stylesheet is a lie told to the mouse deliberately: it looks like the text field it is about
to become.

Both inputs are **controlled** — `value` bound to state, `onChange` writing it back — so
`close()` can clear them by setting state, and there is no path where the DOM holds text the
component does not know about.

Both carry an `aria-label`. The visible placeholders disappear the moment the user types, so a
placeholder is not an accessible name.

**What it deliberately does not do.** There is no auto-focus when it expands, no `Escape` to
cancel, and no click-outside to close. Each is a real convenience and each is a decision with
edge cases — focus stealing, unsaved text lost to a stray key, a click-outside handler fighting
the pane system ADR 0003 proposes. They are absent rather than half-implemented.

**Dependencies** —
- `react` — `useState`; expects: state updates are batched and the component re-renders.
- `onCreate` — supplied by the caller; expects: it may fail, and this component is not told. The
  caller owns error reporting, which in `src/App.tsx` means the shell's error line.

**Used by** — `src/App.tsx`.

**Repeated context** — all styling resolves through `Composer.module.css` and the `--kp-*`
tokens: no inline styles, no literal colour values. The expanded form is distinguished from the
collapsed state by a stronger border, never by a shadow — see ADR 0003.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2; CI
publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the same
ignored `graphify-out/` layout locally. Download or generate the graph for this exact commit
before refreshing EXTRACTED relationships; local Graphify is never required to use this
companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `Composer` — defined here; the only note-creation affordance in the application (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `src/env.d.ts` — types the CSS Module import (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/App.tsx` — renders it above the grid and calls `createNote` (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated elsewhere)

- An empty or whitespace-only draft is never submitted.
- The component never calls the daemon; it reports a draft and the caller decides.
- Both fields are controlled, so clearing state clears the DOM.
- Every input carries an accessible name that survives the placeholder disappearing.
- The collapsed affordance is a real `<button>`, keyboard-reachable without extra handlers.
- All styling resolves through `--kp-*` tokens; no inline styles, no literal colours.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | imports (`import …`) | `// md:Overview` |
| 2 | `Composer` component | `// md:fn Composer` |
