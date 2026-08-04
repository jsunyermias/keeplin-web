# `package.json` — dependencies, scripts and the project's command surface

Companion for `package.json`. This file carries **no mechanical contract**: it is not
walked by `scripts/check-docs.sh` and its content is not verified against the source.
Treat every quotation below as illustrative, and the source as authoritative.

---

## What this file configures

npm reads it to install dependencies and to resolve `npm run <script>`; Vite, Vitest and
TypeScript read it for the module system and the package name. Its `scripts` block is the
project's command surface — `AGENTS.md`, `CONTRIBUTING.md`, the pull-request template and
CI all name commands from it rather than raw tool invocations, so a tool can be replaced
in one place.

## Decisions worth knowing

### `"type": "module"`

Every `.js` file in the package is an ES module. This is what lets `vite.config.ts` use
`import`/`export` without a `.mts` extension, and it is required by Vite 7. A CommonJS
tool that needs `require` would need an explicit `.cjs` file.

### `"private": true`

The package is never published to a registry. It also suppresses npm's publish-related
warnings about missing fields. `version` stays `0.0.0` because nothing consumes it — the
application is deployed as built assets, not as a package.

### `"engines": { "node": ">=22" }`

Vite 7 requires Node 20.19+ or 22.12+, and the CI workflow pins 22. Declaring it makes the
mismatch a warning at install time rather than an obscure failure during the build.

### `"build": "npm run typecheck && vite build"`

The type check runs **before** the bundle, not in parallel and not after. Vite's transform
uses esbuild, which strips types without checking them, so `vite build` alone happily
produces a bundle from code that does not type-check. Chaining them is what makes a green
build mean something.

### `"typecheck": "tsc --noEmit"`

`tsconfig.json` sets `noEmit` too, so the flag is redundant there — it is repeated here so
the command is correct even if someone runs it against a different config, and so the
intent is visible at the call site.

### `"check:docs"` and `"check:tooling"`

Named in `npm run` form so `AGENTS.md` and CI can reference one spelling. `check:tooling`
runs the Python unit tests for the companion tool itself: a defect in the checker must fail
independently of the contract it checks, or a broken checker would report a broken
contract as green.

### Dependency ranges are caret, and `package-lock.json` is committed

Carets describe what the project supports; the lockfile pins what CI and every contributor
actually install. CI uses `npm ci`, which installs strictly from the lockfile and fails if
the two disagree.

## Cross-file couplings

- `"engines".node` here must match the `node-version` in
  `.github/workflows/ci.yml` — otherwise CI validates against a runtime no contributor
  uses, and an incompatibility ships.
- `"scripts".check:docs` here must match the path of `scripts/check-docs.sh` — a rename
  breaks the CI step and `AGENTS.md` at once, with no compile-time link between them.
- `"scripts".test` here runs Vitest, whose configuration lives in the `test` section of
  `vite.config.ts`, not here. Test globs and environment are set there.
- `react` and `react-dom` must stay on the same major version, and `@types/react` /
  `@types/react-dom` must track them — mismatched type packages produce errors that read as
  application bugs.
- `"type": "module"` here and `"module": "ESNext"` in `tsconfig.json` describe the same
  decision to two different tools; changing one without the other breaks resolution.

## Verification

`npm ci && npm run build && npm test && npm run check:docs && npm run check:tooling` — the
full set CI runs. A dependency-range mistake surfaces at `npm ci`; a script-name mistake
surfaces as a "missing script" error rather than silently doing nothing.
