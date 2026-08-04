# `scripts/context-pack` — bounded context packs and the generated manifest

Self-contained companion for `scripts/context-pack`. It documents **every code block of
the source file, in source order, with its complete code embedded** — a reader with only
this file must be able to understand and modify the script without opening anything else,
so project-wide conventions are deliberately re-explained here (hyper-redundancy is
intended).

**How to navigate**: the script carries exactly one marker comment `# md:<Block header>`
whose path is the header chain of its section here; grep it in either direction.

---

## Overview

A shell wrapper exposing two of `companion_tool.py`'s subcommands under one name:
`manifest` and `pack`.

**`manifest`** regenerates `docs/context-manifest.json`, the provenance-labelled index
built from every companion in the repository: each entry records the source, its
companion, its marker list, its declared invariants, its cross-repo contracts, its direct
dependencies and dependents, the narrowest test command that covers it, and an inferred
risk level. `--check` verifies the checked-in file matches what the current companions
produce, which is how a stale manifest fails CI instead of quietly rotting.

**`pack`** builds a bounded ZIP of companions for one target, so an agent or a reviewer can
be given a reproducible, size-estimated slice of the documentation instead of the whole
repository. Four profiles widen the selection in order: `understand` (the target alone),
`edit` (plus contract-bearing dependencies), `review` (plus high-risk dependents) and
`cross-repo` (the same, with the target's cross-repo contract identifiers attached).
`--list` prints the estimate — file list, byte count, approximate token count and an input
hash — without writing anything.

**Why this wrapper is the manifest's entry point.** The contract in `AGENTS.md` names
`./scripts/context-pack manifest` as the command, mirroring `jsunyermias/keeplin`. Keeping
that spelling identical across repositories means the same muscle memory and the same CI
step work in both, even though the underlying grammar here is TypeScript rather than Rust.

**The cross-repo registry check.** Generating the manifest also verifies
`docs/cross-repo-contracts.txt`: every identifier declared by a companion's
`**Cross-repo contracts**` section must be pinned there, and every pinned identifier must
be declared by some companion. Drift in either direction fails. This matters because each
repository builds its manifest alone and cannot see the other side — the pinned file is the
only place the two can be compared.

---

## context-pack

**Identification** — the whole script body: strict-mode setup, repository-root resolution,
subcommand dispatch and the `exec` into Python. Marker `# md:context-pack`.

**Code** — complete and verbatim:

```bash
# md:context-pack
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
command="${1:-pack}"
if [[ "$command" == "manifest" ]]; then
  shift
  exec python3 "$repo_root/scripts/companion_tool.py" manifest "$@"
fi
exec python3 "$repo_root/scripts/companion_tool.py" pack "$@"
```

**What it does** — Resolves the repository root from the script's own location, inspects
the first argument, and replaces the shell process with the matching Python subcommand.

The dispatch is deliberately minimal. `command="${1:-pack}"` reads the first argument and
defaults to `pack`, so `./scripts/context-pack src/api/http.ts` works without naming a
subcommand — the common case is a pack. When the first argument is exactly `manifest`, the
script `shift`s it away and `exec`s the `manifest` subcommand with the remainder; the
`shift` is what stops the literal word `manifest` from being passed on to Python as a
positional argument it would reject.

`"${1:-pack}"` rather than `"$1"` is required because `set -u` makes an unset `$1` a fatal
error, and running the script with no arguments at all must reach Python's own argument
parser (which prints a usage message) rather than dying in the shell with an unhelpful
one.

The rest matches `sync-companion-code`: `set -euo pipefail` for fail-fast semantics,
`repo_root` derived from the script's own path so the command works from any working
directory, `exec` so the Python exit status becomes the script's directly, and `"$@"` to
forward arguments with quoting preserved.

**Dependencies** —
- `scripts/companion_tool.py` — the implementation; expects: it exposes `manifest` and
  `pack` subcommands, that `manifest --check` performs no writes, and that both exit
  non-zero on any error. It must keep using only the Python standard library, since no
  virtualenv is created anywhere in this repository's tooling.
- `python3` (PATH) — the interpreter; expects: 3.11 or newer.
- `bash` (`/usr/bin/env bash`) — `set -o pipefail` and `${1:-…}` under `set -u`.

**Used by** — `scripts/check-docs.sh` (check 9, `manifest --check`); the CI `Check
companion docs` step, transitively; contributors assembling a bounded review context.

**Repeated context** — `docs/context-manifest.json` is generated. It is excluded from
Prettier and from the Graphify corpus, and it is regenerated rather than hand-edited: a
manual edit is overwritten by the next `manifest` run and fails `--check` until then.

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

- `scripts/check-docs.sh` — invokes it as check 9 (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- The repository root is derived from the script's own path, never from `$PWD`.
- The exit status is the Python tool's, unmodified.
- `manifest --check` performs no writes.
- `docs/context-manifest.json` is generated, never hand-edited.
- Every cross-repo identifier declared by a companion is pinned in
  `docs/cross-repo-contracts.txt`, and vice versa.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | whole script | `# md:context-pack` |
