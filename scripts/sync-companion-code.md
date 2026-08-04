# `scripts/sync-companion-code` — the fidelity check and repair entry point

Self-contained companion for `scripts/sync-companion-code`. It documents **every code
block of the source file, in source order, with its complete code embedded** — a reader
with only this file must be able to understand and modify the script without opening
anything else, so project-wide conventions are deliberately re-explained here
(hyper-redundancy is intended).

**How to navigate**: the script carries exactly one marker comment `# md:<Block header>`
whose path is the header chain of its section here; grep it in either direction.

---

## Overview

A three-line shell wrapper around `companion_tool.py sync`. It is the command every
contributor and CI job actually runs — the Python module is an implementation detail
behind it.

**What the underlying command does.** `--check` reports drift without writing: it detects
stale, truncated, reordered, missing, orphan and duplicate fences, unmarked code in a
container's preamble, and code before a file's first marker. Without `--check` it repairs
ordinary drift by rewriting **only the bodies of existing fences**, byte range by byte
range. Authored prose, headings, tables and everything outside a valid fence are preserved
exactly, so running it can never damage the writing.

**Why a wrapper exists at all.** Three reasons, and each is why the file is not simply
inlined into the callers: the invocation is stable while the Python entry point is free to
move; `scripts/check-docs.sh` and CI both call one name; and the `cd`-independent
`repo_root` computation means the script works from any working directory, which a bare
`python3 scripts/companion_tool.py` does not.

**Naming.** This file is `sync-companion-code`, not `sync-companion-code.sh`. Its
companion is therefore `sync-companion-code.md` — under this repository's contract a
companion path is always the source path plus `.md`, so an extensionless script and a
`.ts` module follow the same rule. `companion_tool.py`'s `source_kind` recognizes an
extensionless file as shell by reading its shebang.

---

## sync-companion-code

**Identification** — the whole script body: strict-mode setup, repository-root resolution
and the `exec` into Python. Marker `# md:sync-companion-code`. A shell source is one block
unless it declares functions, and this one does not.

**Code** — complete and verbatim:

```bash
# md:sync-companion-code
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
exec python3 "$repo_root/scripts/companion_tool.py" sync "$@"
```

**What it does** — Resolves the repository root from the script's own location, then
replaces the shell process with the Python tool, forwarding every argument.

Each line earns its place:

- **`set -euo pipefail`** — exit on error, on an unset variable, and on a failure anywhere
  in a pipeline. Without it a typo in a variable name would expand to the empty string and
  the tool would silently run against `/`.
- **`repo_root=…`** — `cd`s into the script's directory, goes up one level and captures the
  absolute path. Deriving the root from the script rather than from `$PWD` is what makes
  the command work from any subdirectory. The `cd` happens inside a subshell, so the
  caller's working directory is untouched.
- **`exec`** — replaces the shell rather than forking, so Python's exit status becomes the
  script's directly, with no `$?` propagation to get wrong, and no lingering shell process.
- **`"$@"`** — forwards arguments with quoting preserved, so a path containing a space
  stays one argument.

**Dependencies** —
- `scripts/companion_tool.py` — the implementation; expects: its `sync` subcommand accepts
  an optional `--check` flag and zero or more paths, exits non-zero on any error, and uses
  only the Python standard library so no virtualenv is required.
- `python3` (PATH) — the interpreter; expects: 3.11 or newer, for the `X | Y` type syntax
  used throughout the tool.
- `bash` (`/usr/bin/env bash`) — `set -o pipefail` is not POSIX `sh`.

**Used by** — `scripts/check-docs.sh` (check 8); the CI `Check companion docs` step,
transitively; contributors repairing fence drift after editing a source file.

**Repeated context** — the tool never writes source files. It writes only fence bodies
inside companion `.md` files. Repair direction is always source → companion; a companion
is never authoritative over code.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- none — a shell wrapper defines no symbol (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `scripts/companion_tool.py` — the implementation it executes (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- `scripts/check-docs.sh` — invokes it as check 8 (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- The repository root is derived from the script's own path, never from `$PWD`.
- The exit status is the Python tool's, unmodified.
- `--check` performs no writes.
- Write mode rewrites only fence bodies; authored prose is never touched.
- No source file is ever written.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | whole script | `# md:sync-companion-code` |
