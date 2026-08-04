# `scripts/check-graph.sh` — build the knowledge graph and prove it is worth having

Self-contained companion for `scripts/check-graph.sh`. It documents **every code block of
the source file, in source order, with its complete code embedded** — a reader with only
this file must be able to understand and modify the script without opening anything else,
so project-wide conventions are deliberately re-explained here (hyper-redundancy is
intended).

**How to navigate**: the script carries exactly one marker comment `# md:<Block header>`
whose path is the header chain of its section here; grep it in either direction.

---

## Overview

CI builds a Graphify knowledge graph of this repository and publishes it as the
`knowledge-graph-<commit SHA>` artifact. This script is what makes that artifact
trustworthy: it builds the graph, checks the corpus is the one `.graphifyignore` describes,
checks the result is actually useful, and then builds it a second time to prove the same
tree yields the same structure.

**Why a graph needs validating at all.** The failure mode is not a crash — it is a graph
that builds fine and says nothing. Three ways that happens, and the script tests each:

1. **The corpus drifts.** A new ignore rule, or a missing one, and suddenly `node_modules`
   or `dist` is in the graph — thousands of vendored nodes drowning the real ones. Or the
   companion `.md` files enter, and the graph becomes a map of the documentation rather
   than of the code.
2. **The relationships vanish.** An extractor change can leave every node isolated in its
   own file. The node count still looks healthy; the graph is worthless.
3. **The build is not deterministic.** If two runs over an unchanged tree disagree, the
   published artifact does not describe the commit it is named after, and every companion's
   `## Graph context` section is quoting noise.

**Nothing here is committed.** `graphify-out/` is git-ignored; CI owns the artifact and
contributors do not stage it. That is why the check exists at build time rather than as a
diff review.

**Adapted from `jsunyermias/keeplin`.** The structure is the same script; three things
differ because that repository is Rust and this one is TypeScript:

- Source-defined hubs are found among `.ts`/`.tsx` nodes rather than `.rs` nodes.
- `generic_labels` names TypeScript's meaningless-hub candidates (`Promise`, `Record`,
  `Response`, …) rather than Rust's (`Result`, `Vec`, `String`).
- `banned_parts` gains `node_modules`, and `package-lock.json` is named explicitly.

---

## check-graph

**Identification** — the whole script: the header comment, shell options, the availability
guard, the first build with its validation, and the second build with its determinism
comparison. Marker `# md:check-graph`. A shell source is one block unless it declares
functions, and this one does not; the two heredoc'd Python programs are arguments to
`python3`, not separate shell constructs.

**Code** — complete and verbatim:

```bash
# md:check-graph
# Build and validate the CI-owned Graphify artifact. The output is deliberately
# ignored by git: this check proves the configured corpus is useful and that two
# builds of the same tree have identical deterministic structure.
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v graphify >/dev/null 2>&1; then
  if [[ "${GRAPHIFY_REQUIRED:-0}" == "1" ]]; then
    echo "check-graph: graphify is required but not installed (pip install graphifyy==0.9.25)" >&2
    exit 1
  fi
  echo "check-graph: graphify not installed; skipping (pip install graphifyy==0.9.25 to enable, or set GRAPHIFY_REQUIRED=1 to enforce)" >&2
  exit 0
fi

snapshot="$(mktemp)"
trap 'rm -f "$snapshot"' EXIT

graphify update . --force >/dev/null

python3 - "graphify-out/graph.json" "graphify-out/GRAPH_REPORT.md" "$snapshot" <<'PY'
import json
import pathlib
import re
import sys

graph_path = pathlib.Path(sys.argv[1])
report_path = pathlib.Path(sys.argv[2])
snapshot_path = pathlib.Path(sys.argv[3])

if not graph_path.is_file() or not report_path.is_file():
    raise SystemExit("check-graph: graphify did not produce graph.json and GRAPH_REPORT.md")

graph = json.loads(graph_path.read_text(encoding="utf-8"))
nodes = graph.get("nodes")
links = graph.get("links")
if not isinstance(nodes, list) or not nodes or not isinstance(links, list) or not links:
    raise SystemExit("check-graph: generated graph must contain non-empty nodes and links")

allowed_markdown = {
    "ARCHITECTURE.md",
    "SECURITY.md",
    "docs/adr/0000-template.md",
    "docs/adr/README.md",
}
banned_parts = {
    "graphify-out",
    "node_modules",
    "dist",
    "build",
    "coverage",
    "vendor",
    "generated",
    "templates",
}
sources = {}
violations = []
for node in nodes:
    node_id = node.get("id")
    source = node.get("source_file")
    if isinstance(node_id, str) and isinstance(source, str):
        source = source.replace("\\", "/").lstrip("./")
        sources[node_id] = source
        parts = set(pathlib.PurePosixPath(source).parts)
        if parts & banned_parts or source in {"docs/context-manifest.json", "package-lock.json"}:
            violations.append(source)
        if source.endswith(".md") and source not in allowed_markdown and not source.startswith("docs/adr/"):
            violations.append(source)

if violations:
    sample = ", ".join(sorted(set(violations))[:10])
    raise SystemExit(f"check-graph: excluded corpus content entered the graph: {sample}")

cross_file_edges = 0
degree = {node.get("id"): 0 for node in nodes if isinstance(node.get("id"), str)}
for link in links:
    source_id = link.get("source")
    target_id = link.get("target")
    if source_id in degree:
        degree[source_id] += 1
    if target_id in degree:
        degree[target_id] += 1
    if sources.get(source_id) and sources.get(target_id) and sources[source_id] != sources[target_id]:
        cross_file_edges += 1

if cross_file_edges == 0:
    raise SystemExit("check-graph: generated graph lost all cross-file relationships")

labels = {node.get("id"): node.get("label") for node in nodes}
generic_labels = {"Promise", "Record", "String", "Object", "Error", "Response"}
real_entity_ids = [
    node_id
    for node_id in degree
    if sources.get(node_id, "").endswith((".ts", ".tsx"))
    and labels.get(node_id) not in generic_labels
    and not str(labels.get(node_id, "")).endswith((".ts", ".tsx"))
]
top_ids = sorted(real_entity_ids, key=lambda node_id: (-degree[node_id], node_id))[:10]
top_hubs = [labels.get(node_id) for node_id in top_ids]
if len(top_hubs) < 3:
    raise SystemExit("check-graph: generated graph has too few source-defined hubs")

report = report_path.read_text(encoding="utf-8")
for forbidden in ("{{", "Coverage checklist"):
    if forbidden in report:
        raise SystemExit(f"check-graph: generated report contains forbidden companion/template text: {forbidden}")
community_labels = re.findall(r'^### Community \d+ - ["“]([^"”]+)["”]$', report, flags=re.MULTILINE)
if generic_labels.intersection(community_labels[:10]):
    raise SystemExit("check-graph: a top-ten community is named after a generic type")

volatile_node_fields = {"community", "community_name"}
canonical_nodes = [
    json.dumps({key: value for key, value in node.items() if key not in volatile_node_fields}, sort_keys=True)
    for node in nodes
]
canonical_links = [json.dumps(link, sort_keys=True) for link in links]
snapshot_path.write_text(
    json.dumps({"nodes": sorted(canonical_nodes), "links": sorted(canonical_links)}, sort_keys=True),
    encoding="utf-8",
)

print(
    f"check-graph: generated {len(nodes)} nodes, {len(links)} edges "
    f"({cross_file_edges} cross-file); top hubs: {', '.join(str(hub) for hub in top_hubs)}"
)
PY

graphify update . --force >/dev/null

python3 - "graphify-out/graph.json" "$snapshot" <<'PY'
import json
import pathlib
import sys

graph = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
volatile_node_fields = {"community", "community_name"}
canonical = {
    "nodes": sorted(
        json.dumps({key: value for key, value in node.items() if key not in volatile_node_fields}, sort_keys=True)
        for node in graph["nodes"]
    ),
    "links": sorted(json.dumps(link, sort_keys=True) for link in graph["links"]),
}
expected = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
if canonical != expected:
    raise SystemExit("check-graph: two builds of the same tree produced different graph structure")

print("check-graph: corpus validation and same-tree reproducibility passed")
PY
```

**What it does** — Four phases.

**Phase 1 — availability.** If `graphify` is not on `PATH`, the script exits 0 with an
explanatory message, unless `GRAPHIFY_REQUIRED=1` is set, in which case it exits 1. That
split is the whole reason a contributor never has to install Graphify: locally the check is
a no-op, and CI sets the variable so a missing tool is a hard failure rather than a silent
pass. Getting this backwards — failing locally, skipping in CI — would be the worst of both
worlds, and it is why the default is the permissive one.

**Phase 2 — build and validate.** `graphify update . --force` regenerates `graphify-out/`,
then an inline Python program checks the result:

- *Non-empty.* `graph.json` and `GRAPH_REPORT.md` exist, with non-empty `nodes` and `links`.
- *Corpus.* No node's `source_file` sits under a banned directory, and no Markdown enters
  beyond `ARCHITECTURE.md`, `SECURITY.md` and `docs/adr/*.md`. This is the mechanical half
  of `.graphifyignore`: the ignore file states the intent, this check proves it held.
- *Relationships.* At least one edge connects two different files. Zero cross-file edges
  means the extractor produced a pile of disconnected islands.
- *Usefulness.* At least three of the top-degree nodes are real TypeScript entities —
  excluding both the file-level nodes, whose labels end in `.ts`/`.tsx`, and the generic
  names that would tell a reader nothing. Without that filter a graph whose only hubs were
  `Promise` and the file nodes themselves would pass while carrying no information.
- *Report hygiene.* The generated report contains no `{{` and no `Coverage checklist` —
  both signatures of a companion or template having leaked into the corpus, which the
  Markdown rule above should already have prevented.
- *Snapshot.* A canonical form of the graph is written to a temporary file, with
  `community` and `community_name` stripped. Community assignment is the output of a
  clustering step that need not be stable across runs; excluding it is what makes the next
  phase test structure rather than clustering noise.

**Phase 3 — rebuild.** `graphify update . --force` runs a second time over the same,
unchanged tree.

**Phase 4 — compare.** The second graph is canonicalized the same way and compared to the
snapshot. Any difference fails. Sorting both node and link lists makes the comparison
order-insensitive, so only genuine structural divergence is reported.

The `trap` removes the snapshot on any exit path, including failure.

**Dependencies** —
- `graphify` (PATH, pinned `graphifyy==0.9.25`) — builds the graph; expects: `update .
  --force` regenerates `graphify-out/graph.json` and `GRAPH_REPORT.md`, and that the same
  version is used everywhere. An unpinned version could change the structure between two
  runs and fail phase 4 for a reason that has nothing to do with this repository.
- `python3` (PATH) — the two validators; expects: 3.11 or newer, standard library only, so
  the check runs on a clean checkout with nothing installed beyond Graphify itself.
- `.graphifyignore` — declares the corpus; expects: it excludes generated and vendored
  trees and all Markdown except the retained allowlist. This script is the enforcement of
  that file, so the two must be changed together — a rule relaxed there and not here passes
  silently.
- `bash` (`/usr/bin/env bash`) — `set -o pipefail`, `[[ ]]` and heredocs are not POSIX `sh`.
- `mktemp`, `trap`, `command` (POSIX toolchain) — snapshot handling and the availability
  guard.

**Used by** — the `graph` job in `.github/workflows/ci.yml`, with `GRAPHIFY_REQUIRED=1`;
contributors reproducing the CI artifact locally.

**Repeated context** — `graphify-out/` is generated and git-ignored. It is never staged,
never committed, and never part of a diff. CI publishes it as an artifact for the exact
commit; a local build is for navigation only.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally. Download or generate the graph for this exact
commit before refreshing EXTRACTED relationships; local Graphify is never required to use
this companion.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- none — a shell script defines no symbol the graph links to (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- none in this repository — it drives an external tool (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- none — invoked by CI, not imported (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- Absent Graphify, the check skips locally and fails in CI; never the reverse.
- The corpus check and `.graphifyignore` state the same rule and change together.
- Community assignment is excluded from the determinism comparison; everything else is in.
- Two builds of an unchanged tree must produce identical structure.
- Source-defined hubs are counted among `.ts`/`.tsx` nodes, excluding file-level nodes.
- `graphify-out/` is never staged or committed.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | whole script | `# md:check-graph` |
