# `index.html` — the Vite entry document

Companion for `index.html`. This file carries **no mechanical contract**: it is not walked
by `scripts/check-docs.sh` and its content is not verified against the source. Treat every
quotation below as illustrative, and the source as authoritative.

---

## What this file configures

It is Vite's entry point, not a static asset. Vite parses it, follows the
`<script type="module">` into `src/main.tsx`, and rewrites the tag to point at the hashed
bundle when building. Its role at runtime is to supply the `#root` element and the document
metadata; it contains no application logic and never should.

## Decisions worth knowing

### `<div id="root">` and the script order

The mount point precedes the script tag. A module script is deferred by definition, so it
executes after parsing regardless — but keeping the element first means the document reads
in the order it works. `src/main.tsx` throws a message naming this file if the element is
missing, because the coupling has no mechanical link.

### `lang="es"`

The interface language. It drives screen-reader pronunciation and browser translation
offers, and it is not decorative: a wrong value makes assistive technology read the UI in
the wrong language. Change it when the interface language changes.

### `<meta name="color-scheme" content="light dark">`

Tells the browser both themes are supported, so form controls, scrollbars and the canvas
background follow the system preference from the first paint. Without it there is a
white flash before the stylesheet applies in dark mode. It pairs with
`color-scheme: light dark` on `html` in `src/styles/global.css` and with the
`prefers-color-scheme` block in `src/styles/tokens.css`.

### `<meta name="referrer" content="no-referrer">`

Nothing in this application should leak the URL of a self-hosted daemon to a third party.
There are no external requests today, so the header changes nothing observable — it is set
now so that the first external resource added inherits the safe default rather than
requiring someone to remember.

### No favicon, no manifest, no title beyond the product name

Deliberately absent. This is a scaffolding entry document; adding placeholder assets would
mean shipping something nobody chose.

## Cross-file couplings

- `id="root"` here must match the id in `src/main.tsx` — no compile-time link exists, so a
  rename in one place is a runtime failure. `main.tsx` throws a message naming this file
  for exactly that reason.
- `src="/src/main.tsx"` must match the real path of the entry module. Vite rewrites it at
  build time, so a wrong path fails the build rather than shipping broken.
- `color-scheme` here, in `global.css` and the `prefers-color-scheme` block in `tokens.css`
  describe one decision to three consumers.
- `lang` here is the only declaration of interface language in the repository.

## Verification

`npm run build` fails if the script `src` does not resolve. Everything else here — the
mount-point id, the language, the meta tags — has no automated check and is caught only by
review or at runtime.
