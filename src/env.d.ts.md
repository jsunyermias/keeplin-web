# `src/env.d.ts` — ambient declarations for the Vite build environment

Self-contained companion for `src/env.d.ts`. It documents **every code block of the source
file, in source order, with its complete code embedded** — a reader with only this file
must be able to understand and modify the module without opening anything else, so
project-wide conventions are deliberately re-explained here (hyper-redundancy is
intended).

**How to navigate**: every block in the source carries exactly one marker comment
`// md:<Header> > … > <Block header>` whose path is the header chain of its section here;
grep it in either direction. Each block section covers, in this fixed order:
**Identification**, **Code**, **What it does**, **Dependencies**, **Used by**,
**Repeated context**.

---

## Overview

This file has no imports, so it has no `// md:Overview` block and no fence here; the first
marker in the source is `// md:ImportMetaEnv`. What follows is the module-level
orientation that an `Overview` block would otherwise carry.

`env.d.ts` declares what TypeScript cannot infer about a Vite build: the shape of
`import.meta.env`, the one Node global the build config reads, and the fact that a `.css`
import resolves to a module. It emits no JavaScript.

**It is a global script, not a module — and that is load-bearing.** A `.d.ts` containing
no top-level `import` or `export` is treated as a *script*, so its declarations land in the
global scope, which is the only way `interface ImportMeta` can merge with the one from
`lib.es2022`. Adding any top-level import or export would turn this file into a module,
silently scoping the declarations to it and leaving `import.meta.env` typed as the standard
library's — with a compile error at `loadDaemonConfig` and no explanation of why.

**Why `vite/client` is not referenced.** The idiomatic Vite scaffold writes
`/// <reference types="vite/client" />` here. This repository cannot: RULE 9 forbids every
comment except a `// md:` marker, and a triple-slash directive is a comment. Rather than
carve an exemption into `check-docs.sh` for one line, the three declarations actually
needed are written out. The cost is that asset types Vite also declares (`*.svg`, `*.png`,
`?raw`, `?url`) are absent until something imports one; the benefit is that
`"types": []` in `tsconfig.json` keeps the ambient surface to exactly what this repository
uses, and every entry here is documented rather than inherited.

---

## ImportMetaEnv

**Identification** — global ambient interface `ImportMetaEnv`; marker
`// md:ImportMetaEnv`.

**Code** — complete and verbatim:

```ts
// md:ImportMetaEnv
interface ImportMetaEnv {
  readonly VITE_KEEPLIN_DAEMON_URL?: string;
  readonly VITE_KEEPLIN_DAEMON_USERNAME?: string;
  readonly VITE_KEEPLIN_DAEMON_PASSWORD?: string;
}
```

**What it does** — Declares the three build-time variables this application reads. All are
optional because none is required: `loadDaemonConfig` falls back to `DEFAULT_DAEMON_URL`
and to no credentials. All are `readonly` because Vite inlines them as literals at build
time — assigning one would be meaningless, and `readonly` makes that a compile error
rather than a silent no-op.

The `VITE_` prefix is not decoration: Vite exposes only variables carrying it, so a key
added here without the prefix type-checks and then reads `undefined` at runtime with no
build error. This declaration is the whole of the application's configuration surface, and
must stay in step with `.env.example` and with `loadDaemonConfig`.

**Dependencies** — none.

**Used by** — `loadDaemonConfig` in `src/api/config.ts`, as its parameter type;
`import.meta.env` in `src/App.tsx`, as the argument.

**Repeated context** — `VITE_`-prefixed values are inlined into the shipped bundle and are
therefore **public**. `VITE_KEEPLIN_DAEMON_PASSWORD` exists for a local, single-user,
self-hosted daemon and must never carry a credential protecting anything reachable from
another host. See `SECURITY.md`.

---

## ImportMeta

**Identification** — global ambient interface `ImportMeta`; marker `// md:ImportMeta`.

**Code** — complete and verbatim:

```ts
// md:ImportMeta
interface ImportMeta {
  readonly env: ImportMetaEnv;
}
```

**What it does** — Merges an `env` property into the standard-library `ImportMeta`, which
declares only `url`. Declaration merging is why this file must remain a global script: two
interfaces of the same name in the same scope combine, so `import.meta.env` becomes typed
without replacing anything else `ImportMeta` carries.

**Dependencies** —
- `ImportMetaEnv` — the property type; expects: it stays declared in this same global
  scope, since a merge across scopes is not a merge.

**Used by** — every `import.meta.env` expression; currently the one in `src/App.tsx`.

**Repeated context** — none.

---

## NodeProcess

**Identification** — global ambient declaration `declare const process`; marker
`// md:NodeProcess`.

**Code** — complete and verbatim:

```ts
// md:NodeProcess
declare const process: {
  readonly env: Record<string, string | undefined>;
};
```

**What it does** — Declares the one Node global this repository reads: `process.env`, used
by `vite.config.ts` to pick up an optional `KEEPLIN_DAEMON_URL` dev-proxy target.

**Why it is written out rather than installed.** The alternative is `@types/node` plus
`"types": ["node"]`, which would contradict the `"types": []` decision documented in
`tsconfig.json.md` and pull in the entire Node ambient surface — `Buffer`, `require`,
`global`, timers with Node signatures — to type a single property. Declaring exactly what
is used keeps the ambient surface equal to what the repository documents.

**The known trap, stated plainly.** This declaration is global, so `process.env.ANYTHING`
type-checks in browser code as well, where it throws `ReferenceError` at runtime because
Vite does not shim it. Nothing prevents that mistake at compile time. The mitigation is
convention and review: `process` is for `vite.config.ts` only, and browser code reads
configuration through `import.meta.env`, which is the whole point of `ImportMetaEnv` above.
The value type is `string | undefined` so every read must handle absence, which at least
makes an accidental use awkward rather than plausible-looking.

**Dependencies** — none.

**Used by** — `vite.config.ts`, for `process.env.KEEPLIN_DAEMON_URL`.

**Repeated context** — `KEEPLIN_DAEMON_URL` deliberately lacks the `VITE_` prefix: it is
read in Node at dev-server startup and never inlined into the bundle, so unlike every
`VITE_` variable it is not public.

---

## module module.css

**Identification** — ambient module declaration `declare module "*.module.css"`; marker
`// md:module module.css`.

**Code** — complete and verbatim:

```ts
// md:module module.css
declare module "*.module.css" {
  const classes: Record<string, string>;
  export default classes;
}
```

**What it does** — Types a CSS Modules import. Vite compiles `*.module.css` into an object
mapping the author's class names to the generated scoped names, and this declaration types
that object as `Record<string, string>`.

The typing is deliberately loose: a wildcard module declaration cannot vary by file, so
per-file class-name checking is impossible without a generator step. The consequence is
real and worth stating — `styles.notAClass` type-checks and evaluates to `undefined`,
producing an element with no class rather than a compile error. `App.tsx` is the only
consumer today; a future generator (`vite-plugin-sass-dts` or equivalent) would replace
this declaration and turn those typos into errors.

**Dependencies** — none.

**Used by** — `src/App.tsx`, which imports `./App.module.css` as `styles`.

**Repeated context** — this repository uses CSS Modules with design tokens; there is no
utility-class framework. Component styles live in a sibling `.module.css` and resolve every
value through a `--kp-*` custom property declared in `src/styles/tokens.css`.

---

## module css

**Identification** — ambient shorthand module declaration `declare module "*.css"`; marker
`// md:module css`.

**Code** — complete and verbatim:

```ts
// md:module css
declare module "*.css";
```

**What it does** — Types a plain, side-effect-only CSS import — the form `main.tsx` uses
for `tokens.css` and `global.css`, where the import exists to get the file into the bundle
and nothing is read from it.

This is a *shorthand* ambient declaration: a module declaration with no body, which types
every import from it as `any`. That is the correct tool here, because there is nothing to
name — a side-effect import binds no value.

Both this and `*.module.css` can match a path like `App.module.css`. TypeScript resolves
the more specific pattern — the one with fewer wildcards and a longer literal prefix —
regardless of declaration order, so a CSS Modules import gets the typed record and never
`any`.

**Dependencies** — none.

**Used by** — `src/main.tsx`, which imports `./styles/tokens.css` and `./styles/global.css`
for their side effects.

**Repeated context** — `tokens.css` must be imported before `global.css`: `global.css`
consumes `--kp-*` custom properties that `tokens.css` defines, and while custom-property
resolution is order-independent at use time, keeping the declaration order explicit
documents the dependency for a reader.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally. Download or generate the graph for this exact
commit before refreshing EXTRACTED relationships; local Graphify is never required to use
this companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- `ImportMetaEnv` — declared here; the application's whole configuration surface (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- none — ambient declarations reference nothing (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `src/api/config.ts` — types `loadDaemonConfig`'s parameter (INFERRED)
- `vite.config.ts` — reads `process.env.KEEPLIN_DAEMON_URL` (INFERRED)
- `src/App.tsx` — reads `import.meta.env`; imports a CSS Module (INFERRED)
- `src/main.tsx` — imports two plain CSS files for their side effects (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- The file must contain no top-level `import` or `export`: it is a global script, and
  becoming a module silently breaks the `ImportMeta` declaration merge.
- Every environment key is `VITE_`-prefixed, optional and `readonly`.
- The keys declared here, the keys read by `loadDaemonConfig`, and `.env.example` are one
  set; a key added to one and not the others reads `undefined` with no build error.
- `VITE_`-prefixed values are public: they are inlined into the shipped bundle.
- No triple-slash reference directive: RULE 9 admits no comment but a `// md:` marker.
- `process` is declared for `vite.config.ts` only; browser code reads `import.meta.env`.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | `ImportMetaEnv` interface | `// md:ImportMetaEnv` |
| 2 | `ImportMeta` interface | `// md:ImportMeta` |
| 3 | `process` global declaration | `// md:NodeProcess` |
| 4 | `*.module.css` module declaration | `// md:module module.css` |
| 5 | `*.css` module declaration | `// md:module css` |
