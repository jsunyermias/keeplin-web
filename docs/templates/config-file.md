<!--
  TEMPLATE: companion doc for a configuration file that carries NO mechanical contract —
  `package.json`, `tsconfig.json`, `index.html`, `.prettierrc.json` and similar.

  These formats have no comment syntax that could carry a `// md:` marker (JSON) or no
  block structure worth marking (HTML), so `scripts/check-docs.sh` does not walk them and
  `scripts/companion_tool.py` reports them as unsupported. Their companions are a
  CONVENTION, not a check: nothing fails CI if one is missing or stale, which means the
  burden of keeping them honest is entirely on review.

  Because there is no verbatim-fence guarantee here, DO NOT paste the whole file. A copy
  that CI cannot verify will drift and will then actively mislead. Document the decisions
  and the traps instead, and quote only the individual keys under discussion.

  Companion path: the file path plus `.md` (`package.json` -> `package.json.md`), matching
  the rule for supported sources.

  Delete every HTML comment and every section that does not apply before committing.
-->

# `{{path/to/file}}` — {{one-line purpose}}

Companion for `{{path/to/file}}`. This file carries **no mechanical contract**: it is not
walked by `scripts/check-docs.sh` and its content is not verified against the source.
Treat every quotation below as illustrative, and the source as authoritative.

---

## What this file configures

{{One paragraph: which tools read it, when, and what breaks if it is absent or wrong.}}

## Decisions worth knowing

<!-- One subsection per setting whose value is a decision rather than a default. Skip
     anything that is simply the tool's default restated. -->

### `{{key}}`

{{The chosen value, why it was chosen, and what the alternative costs. Name the failure
mode it prevents, not just the behaviour it produces.}}

## Cross-file couplings

<!-- The load-bearing part of this template. List every place where this file must agree
     with another file, and say what breaks when they disagree. These couplings have no
     compile-time link, so they are exactly what a reader cannot discover from the source.
     "none" is a valid answer. -->

- `{{key}}` here must match `{{key}}` in `{{other file}}` — {{what breaks otherwise}}.

## Verification

{{The command that would catch a mistake in this file, or "none — a mistake here surfaces
only at runtime", which is itself worth stating.}}
