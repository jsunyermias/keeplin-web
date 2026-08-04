# `tsconfig.json` — the type-checking contract

Companion for `tsconfig.json`. This file carries **no mechanical contract**: it is not
walked by `scripts/check-docs.sh` and its content is not verified against the source.
Treat every quotation below as illustrative, and the source as authoritative.

---

## What this file configures

`tsc --noEmit` (`npm run typecheck`) and every editor's language service. It does **not**
configure the build: Vite transforms TypeScript with esbuild, which strips types without
checking them. Nothing here affects the emitted bundle, and a type error does not stop
`vite build` — which is why `npm run build` chains the type check first.

A single config covers both `src` and `vite.config.ts`, rather than the solution-style
split (`tsconfig.app.json` + `tsconfig.node.json`) that `create-vite` scaffolds. With one
application, one environment and no server-side code, the split would add two files and a
project-references graph to express a distinction this repository does not have.

## Decisions worth knowing

### `"strict": true` plus five additional checks

`strict` is the baseline. Five options tighten it further, and each is a decision:

- **`noUncheckedIndexedAccess`** — `array[0]` is `T | undefined`. This is the option that
  catches the class of bug where a list is assumed non-empty.
- **`exactOptionalPropertyTypes`** — distinguishes "property absent" from "property present
  and `undefined`". This is the strictest option here and it has visible cost: interfaces
  whose values are *forwarded* rather than read must spell `?: T | undefined` explicitly
  (`DaemonConfig`, `RequestOptions`, `Pagination`), and `request` must build its
  `RequestInit` with conditional assignment instead of an object literal. That cost is
  accepted because the distinction is real on the wire: `types.ts` maps a serialized
  `Option<T>` to `T | null` and a `skip_serializing_if` field to `?: T`, and this option is
  what keeps the two from being confused.
- **`noImplicitOverride`**, **`noFallthroughCasesInSwitch`** — ordinary correctness
  guards.
- **`noUnusedLocals`**, **`noUnusedParameters`** — dead code fails the build. Combined with
  RULE 9 (no comments), there is no `// eslint-disable` escape hatch: unused code is
  deleted, not silenced.

### `"erasableSyntaxOnly": true`

Forbids TypeScript syntax that emits runtime code — `enum`, `namespace` with a value side,
and constructor parameter properties. Everything left is erasable, which is exactly what
esbuild and Node's native type stripping can handle, so the type checker and the bundler
agree on what the source means. The visible consequence is in `DaemonError`, whose
`status` and `url` fields are declared and assigned explicitly rather than written as
`constructor(readonly status: number)`.

### `"verbatimModuleSyntax": true`

A type-only import must be written `import type`. This removes the ambiguity about which
imports survive erasure, and it is why `App.tsx` imports `ChangeStreamStatus` and
`openChangeStream` from the same module in two separate statements.

### `"types": []`

No `@types` package is included ambiently — not even Node's. Every ambient declaration this
project relies on is written out in `src/env.d.ts` and documented there. This is what makes
the absence of `/// <reference types="vite/client" />` (banned by RULE 9, which permits no
comment but a `// md:` marker) a bounded decision rather than a silent gap: the ambient
surface is exactly what the repository declares for itself.

### `"moduleResolution": "bundler"`

Matches how Vite actually resolves: extensionless relative imports, `package.json`
`exports` respected, no requirement to write `.js` in a `.ts` import. Correct only because
a bundler is always in the pipeline.

### `"jsx": "react-jsx"`

The automatic runtime — no `import React` needed in a `.tsx` file. It must agree with
`@vitejs/plugin-react` in `vite.config.ts`, which performs the actual transform.

## Cross-file couplings

- `compilerOptions.target` here must match `build.target` in `vite.config.ts` — otherwise
  the type checker permits syntax the bundler downlevels, or the reverse.
- `compilerOptions.jsx` here must match the JSX runtime `@vitejs/plugin-react` emits;
  disagreement produces "React is not defined" at runtime, not a type error.
- `"module": "ESNext"` here and `"type": "module"` in `package.json` describe the same
  decision to two tools.
- `include` lists `src` and `vite.config.ts`. A new top-level `.ts` file not covered by it
  is invisible to `npm run typecheck` — but still visible to `scripts/check-docs.sh`, which
  walks the filesystem rather than this config. The two must be kept in step by hand.
- `exactOptionalPropertyTypes` is why `DaemonConfig`, `RequestOptions` and `Pagination`
  spell `| undefined`. Turning it off would make those declarations look like noise.

## Verification

`npm run typecheck`. Note that `npm test` and `npm run dev` do **not** type-check: Vitest
and Vite both transform without checking, so a type error can pass the test suite and the
dev server while failing CI.
