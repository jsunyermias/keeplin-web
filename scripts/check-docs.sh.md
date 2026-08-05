# `scripts/check-docs.sh` — the repository-wide companion contract check

Self-contained companion for `scripts/check-docs.sh`. It documents **every code block of
the source file, in source order, with its complete code embedded** — a reader with only
this file must be able to understand and modify the script without opening anything else,
so project-wide conventions are deliberately re-explained here (hyper-redundancy is
intended).

**How to navigate**: the script carries exactly one marker comment `# md:<Block header>`
whose path is the header chain of its section here; grep it in either direction.

---

## Overview

The single command that decides whether the documentation contract holds. `npm run
check:docs` runs it, CI runs it, and `AGENTS.md` names it in the completion criteria. If it
passes, every supported source has a companion that is structurally complete and
byte-faithful; if it fails, it names the file and the rule.

**Structure.** The script is a loop over every `.ts` and `.tsx` file performing seven
structural checks, followed by seven whole-repository checks — one inline (check 10) and six
delegated, five of them to Python:

| # | Check | Rule |
|---|---|---|
| 1 | companion exists at `<source>.md` | contract entry point |
| 2 | `## Graph context` section present | two-layer navigation model |
| 3 | at least one marker, all mirrored in the companion | RULE 4 |
| 4 | no duplicate marker within a source | RULE 4 |
| 5 | one checklist row per marker | RULE 4 |
| 6 | no elision pattern inside a TypeScript fence | RULE 2 |
| 7 | no comment lines but `// md:` markers | RULE 9 |
| 8 | `sync-companion-code --check` (exact fences, containers, coverage) | RULE 7 |
| 9 | `context-pack manifest --check` (manifest and cross-repo registry current) | provenance |
| 10 | review-ledger rows carry one of four states | ADR 0002 |
| 11 | every enrolled surface carries the bounded-history anchor, and still explains it | ADR 0002 |
| 12 | files copied verbatim from `keeplin` still hash to their pinned upstream blobs | ADR 0002 |
| 13 | the evaluator's `REQUIRED_JOBS` names jobs `ci.yml` defines | ADR 0002 |
| 14 | every `test_*` identifier cited in prose resolves to a test that exists | PR #6 review |

**Why checks 1–7 remain, given that check 8 subsumes most of them.** The redundancy is
deliberate and is inherited from `jsunyermias/keeplin`. Checks 1–7 are plain `grep`/`awk`
and fail with a short, obvious message; the Python verifier is precise but its failures
read as tool output. A contributor who broke the contract in the ordinary way is told so in
one line. It also means a defect in the Python tool cannot make the whole contract
silently pass.

**Failure mode.** `set -uo pipefail` — deliberately **without** `-e`. The script must run
every check and report every violation in one pass; exiting on the first would turn a
migration into a slow one-error-at-a-time loop. The `fail` flag accumulates instead, and
the final `exit 1` carries it.

---

## check-docs

**Identification** — the whole script: the header comment documenting the fourteen checks,
shell options, the per-source loop, the seven whole-repository checks — one inline, six
delegated — and the exit path. Marker `# md:check-docs`. A shell source is one block unless it declares functions; the `err`
helper is a one-line assignment inside the same block rather than a separate declaration
worth its own marker.

**Code** — complete and verbatim:

```bash
# md:check-docs
# Contractual-docs check (CI-enforced). For every .ts/.tsx file:
#   1. a companion .md exists (same path plus '.md')
#   2. the companion contains a '## Graph context' section
#   3. the source carries at least one '// md:' marker, and every marker appears
#      in the companion
#   4. no marker is duplicated within the source (RULE 4: one marker per block)
#   5. the companion has a '## Coverage checklist' whose row count equals the
#      marker count (one row per block - grouped rows like "| 5-17 |" fail)
#   6. no elision pattern appears inside any ```ts/```tsx fence of the companion
#      (// ..., // snip, // rest unchanged, /* ... */)
#   7. the source carries no comment lines other than '// md:' markers
#      (uncommented-code convention: explanation lives in the companion).
#      Caveat: the trailing-comment pattern can false-positive on a string
#      literal containing ' // ' - reword the string if that ever fires.
#   8. every TypeScript fence maps 1:1 to a source leaf and is identical after
#      LF-only line-ending normalization; stale, truncated, orphan and duplicate
#      fences fail, and so does unmarked code between a container marker and its
#      first child or before the first marker; supported shell sources use exact
#      '# md:'/bash pairs; write-mode sync preserves bytes outside valid fences
#   9. the generated context manifest is current.
#  10. review-ledger rows use exactly one of the four states defined by AGENTS.md.
#  11. every manually enrolled journal-policy surface carries the exact bounded-history
#      anchor as a standalone line, and still explains it somewhere else in the same
#      document (delegated to scripts/check-bounded-history.py).
#  12. every file copied verbatim from jsunyermias/keeplin still hashes to the upstream
#      blob pinned for it (delegated to scripts/check-ported-files.py).
#  13. the ported evaluator's REQUIRED_JOBS names jobs that .github/workflows/ci.yml
#      defines (delegated to scripts/check-required-jobs.py).
#  14. every test_* identifier cited in prose resolves to a test that exists
#      (delegated to scripts/check-doc-identifiers.py).
set -uo pipefail
cd "$(dirname "$0")/.."

fail=0
err() { echo "$1"; fail=1; }

while IFS= read -r -d '' src; do
  md="${src}.md"

  # 1. companion exists
  if [[ ! -f "$md" ]]; then
    err "MISSING companion doc: $md (for $src)"
    continue
  fi

  # 2. Graph context section
  grep -q '^## Graph context' "$md" \
    || err "MISSING '## Graph context' section in $md"

  # 3+4. markers: present, unique, mirrored in the companion
  total_markers=$(grep -cE '^[[:space:]]*// md:' "$src" || true)
  if [[ "$total_markers" -eq 0 ]]; then
    err "NO '// md:' markers in $src (unmigrated? every block needs exactly one)"
  fi
  dups=$(grep -oE '// md:.+$' "$src" | sed 's/[[:space:]]*$//' | sort | uniq -d)
  [[ -n "$dups" ]] && err "DUPLICATE markers in $src: $dups"

  while IFS= read -r m; do
    [[ -n "$m" ]] || continue
    grep -qF -- "$m" "$md" \
      || err "MARKER missing from companion: '$m' ($src -> $md)"
  done < <(grep -oE '// md:.+$' "$src" | sed 's/[[:space:]]*$//' | sort -u)

  # 5. Coverage checklist: exists, one row per marker
  if grep -q '^## Coverage checklist' "$md"; then
    rows=$(awk '/^## Coverage checklist/{f=1;next} /^## /{f=0} f && /^\|[[:space:]]*[0-9]/' "$md" | wc -l | tr -d ' ')
    if [[ "$rows" -ne "$total_markers" ]]; then
      err "CHECKLIST row count ($rows) != marker count ($total_markers) in $md (one row per block; grouped rows are not allowed)"
    fi
  else
    err "MISSING '## Coverage checklist' section in $md"
  fi

  # 6. no elision inside ```ts / ```tsx fences
  if awk '/^```tsx?$/{inf=1;next} /^```/{inf=0} inf' "$md" \
     | grep -qE '//[[:space:]]*\.\.\.|//[[:space:]]*(snip|rest unchanged|as before)|/\*[[:space:]]*\.\.\.[[:space:]]*\*/'; then
    err "ELISION pattern inside a TypeScript fence in $md:"
    awk '/^```tsx?$/{inf=1;next} /^```/{inf=0} inf' "$md" \
      | grep -nE '//[[:space:]]*\.\.\.|//[[:space:]]*(snip|rest unchanged|as before)|/\*[[:space:]]*\.\.\.[[:space:]]*\*/' || true
  fi

  # 7. uncommented-code convention: the only comment lines allowed in the source
  #    are '// md:' markers (all explanation lives in the companion). The third
  #    pattern catches the JSX comment form '{/* ... */}', which starts mid-line
  #    and would otherwise slip past the other two.
  bad_comments=$( { grep -nE '^[[:space:]]*(//|/\*)' "$src"; \
                    grep -nE '[[:alnum:];)}][[:space:]]+//' "$src"; \
                    grep -nE '\{[[:space:]]*/\*' "$src"; } \
                  | grep -vE '// md:' | sort -t: -k1 -n -u || true)
  if [[ -n "$bad_comments" ]]; then
    err "COMMENT lines that are not '// md:' markers in $src (explanation lives in the companion .md):"
    echo "$bad_comments"
  fi
done < <(find . \
  -path ./node_modules -prune -o \
  -path ./dist -prune -o \
  -path ./coverage -prune -o \
  -path ./graphify-out -prune -o \
  -path ./.git -prune -o \
  \( -name '*.ts' -o -name '*.tsx' \) -print0)

# 8. Fidelity is mechanical for TypeScript and supported shell sources. The
#    synchronizer's check mode performs no writes and uses only Python's standard
#    library; all structural checks above remain intentionally redundant.
if ! ./scripts/sync-companion-code --check; then
  fail=1
fi

# 9. Context provenance and pack routing must describe the current companions.
if ! ./scripts/context-pack manifest --check; then
  fail=1
fi

# 10. A review-ledger row may only carry one of the four states AGENTS.md defines. A typo
#     would otherwise read as a state nothing recognizes, and a finding could sit in it
#     forever without ever being open.
while IFS= read -r row; do
  state=$(awk -F'|' '{ value=$5; gsub(/^[[:space:]]+|[[:space:]]+$/, "", value); print tolower(value) }' <<<"$row")
  case "$state" in
    open|resolved|dismissed|advisory) ;;
    *) err "INVALID review-ledger state '$state' (allowed: open, resolved, dismissed, advisory): $row" ;;
  esac
done < <(grep -RhsE '^\|[[:space:]]*F-[0-9]{3,}[[:space:]]*\|' --include='*.md' . \
  --exclude-dir=.git --exclude-dir=graphify-out --exclude-dir=node_modules --exclude-dir=dist || true)

# 11. Every enrolled journal-policy surface must carry the exact anchor, and must still
#     explain it. Delegated so the fixed enrolment and both rules can be exercised
#     against fixtures.
if ! ./scripts/check-bounded-history.py; then
  fail=1
fi

# 12. Files copied verbatim from keeplin must still hash to the upstream blobs pinned in
#     .github/scripts/ported-from-keeplin.sha256. "It is byte-identical" is otherwise an
#     author's word about 3,200 lines of trust-critical code nobody here can maintain.
if ! ./scripts/check-ported-files.py; then
  fail=1
fi

# 13. The evaluator's REQUIRED_JOBS must name jobs ci.yml actually defines. The evaluator
#     is a verbatim copy and cannot carry its own assertion, and the coupling is two
#     strings with no compiler between them: a rename fails as a silent never-converges,
#     which is indistinguishable from a legitimate stall.
if ! ./scripts/check-required-jobs.py; then
  fail=1
fi

# 14. Prose in this repository names its mechanisms -- "pinned by test_<name>", "asserted
#     by test_<other>". Nothing checked that the cited name existed, so four renames left
#     documentation citing tests that were gone, twice inside the change fixing those. This
#     resolves the name only: whether the cited test asserts what the sentence claims is
#     still a reader's judgement, and saying otherwise would repeat the defect.
if ! ./scripts/check-doc-identifiers.py; then
  fail=1
fi

if [[ $fail -ne 0 ]]; then
  echo
  echo "Every supported source needs a mechanically faithful companion:"
  echo "docs/templates/source-module.md (v1.0). See its 9 HARD RULES."
  exit 1
fi
echo "docs check OK: structure, exact fences and context manifest are consistent"
```

**What it does** — Runs the fourteen checks described above and exits non-zero if any failed.

Details that are easy to get wrong when editing it:

- **`cd "$(dirname "$0")/.."`** — every path afterwards is repository-relative, so the
  command works from any working directory. Unlike the wrapper scripts this one does `cd`
  in the main shell, because the `find` and the delegated `./scripts/...` invocations all
  depend on being at the root.
- **`find … -print0` with `read -r -d ''`** — NUL-delimited, so a path containing a space
  or a newline is handled correctly. The `-prune` list must stay in step with `.gitignore`:
  scanning `node_modules` would be slow and would report thousands of vendored files.
- **`md="${src}.md"`** — the companion path is the source path **plus** `.md`, not the
  suffix replaced. This is the one place the shell encodes the rule that
  `docs/adr/0001-companion-contract-for-typescript.md` decides, and it must match
  `companion_for_source` in `companion_tool.py`.
- **Check 5's `awk`** — counts only rows starting `| <digit>`, between `## Coverage
  checklist` and the next `## ` heading. That is what makes a grouped row (`| 5–17 |`)
  count as one row against many markers and fail.
- **Check 6's `awk`** — the fence-open pattern is `/^```tsx?$/`, matching both `ts` and
  `tsx` fences and nothing else. A fence tagged with any other language is invisible to
  this check, which is intentional: illustrative snippets in prose are not contract fences.
- **Check 7's three greps** — line-initial comments, trailing comments, and the JSX
  `{/* … */}` form, which starts mid-line and would otherwise slip past the other two. The
  `grep -vE '// md:'` exemption is what lets markers through. The documented false-positive
  is a string literal containing ` // `; the fix is to reword the string, since the
  alternative is a shell-level TypeScript parser.
- **No delegated check is short-circuited.** Checks 8, 9, 11, 12, 13 and 14 each assign
  `fail=1` rather than exiting, so a stale manifest, a stale fence, a dropped anchor, an edited
  ported file, a broken job coupling and a citation of a vanished test are all reported in one
  pass.
- **Check 10's `awk -F'|'`** reads the fifth pipe-delimited field, which is the `State` column
  of the review ledger — the leading `|` makes field 1 empty, so `State` is field 5, not 4.
  The row pattern requires `F-` followed by at least three digits, which is the ledger's own
  ID namespace; a table that happens to have five columns is not matched unless its first cell
  looks like a finding ID.
- **Check 10's field index was questioned in review and is correct.** The reviewer of PR #6 was
  right to ask: a wrong index would validate the wrong column and pass everything. It reads
  `State`.
- **Checks 11, 12 and 13 delegate** rather than grepping inline. Each has rules worth exercising
  against fixture trees, which a shell `grep` cannot be:
  `scripts/tests/test_bounded_history.py` and `scripts/tests/test_ported_files.py` do that.
- **Checks 12 and 13 exist because an independent review rejected prose as a mitigation.** Both
  guard properties PR #6 asserted in companions and nowhere else — that 3,200 lines of ported
  code are byte-identical to their upstream, and that the evaluator's required job names match
  CI's. Both live *outside* the copied files, which is what makes them possible: the objection
  to editing a verbatim copy does not apply to asserting something about it from outside.

**Dependencies** —
- `scripts/sync-companion-code` — check 8; expects: `--check` performs no writes, exits
  non-zero on any drift, and covers containers and preamble coverage, which no `grep` here
  attempts.
- `scripts/context-pack` — check 9; expects: `manifest --check` performs no writes and
  fails on both a stale manifest and cross-repo registry drift.
- `scripts/check-bounded-history.py` — check 11; expects: per-surface failure, and both the
  anchor and explanation rules exercised against fixtures.
- `scripts/check-ported-files.py` — check 12; expects: hashes taken from upstream blobs rather
  than from the local copies, and no network access.
- `scripts/check-required-jobs.py` — check 13; expects: shallow parsing that fails closed when
  either literal stops looking the way it looks today.
- `scripts/check-doc-identifiers.py` — check 14; expects: name resolution only, a refusal when
  the definition corpus is empty, and no claim about what a cited test asserts.
- `bash` (`/usr/bin/env bash`) — process substitution `< <(…)`, `[[ ]]` and
  `set -o pipefail` are not POSIX `sh`.
- `find`, `grep -E/-o/-c/-F`, `sed`, `sort`, `uniq`, `awk`, `wc`, `tr` (POSIX toolchain) —
  the structural checks; expects: GNU or BSD behaviour compatible for these flags, which
  holds on the `ubuntu-latest` runner and on macOS.

**Used by** — `npm run check:docs`; the CI `Check companion docs` step; the completion
criteria in `AGENTS.md`.

**Repeated context** — a check that did not run is not a check that passed. Record an
unavailable check and its reason in the pull request rather than leaving the row blank.

---

## Graph context

Repo-tooling metadata, not a code block (no marker in the source). This file is LAYER 2;
CI publishes LAYER 1 as `knowledge-graph-<commit SHA>`, and `graphify update .` creates the
same ignored `graphify-out/` layout locally.

**Nodes/edges this file contributes** (top symbols by cross-file degree)

- none — a shell script defines no symbol (INFERRED)

**Direct dependencies** (files this one's symbols reference)

- `scripts/sync-companion-code` — check 8, mechanical fence fidelity (INFERRED)
- `scripts/context-pack` — check 9, manifest and cross-repo registry (INFERRED)

**Direct dependents** (files whose symbols reference this one)

- none — invoked by npm and CI, not imported (INFERRED)

**Invariants** (the rules this file must keep true — restated here even if stated
elsewhere)

- Every check runs; the script never exits on the first failure.
- The companion path is the source path plus `.md`, matching `companion_for_source`.
- The `-prune` list stays in step with `.gitignore`.
- Only ```ts and ```tsx fences participate in the elision check.
- The only comment lines permitted in a source are `// md:` markers.
- A review-ledger state outside `open`/`resolved`/`dismissed`/`advisory` fails; a typo must not
  read as a state nothing recognizes.
- The bounded-history anchor is matched as a whole line. A near-miss is a failure, not a pass.
- A non-zero exit means the contract is broken; there is no warning level.

---

## Coverage checklist

| # | Block (source order) | Marker in code |
|---|----------------------|----------------|
| 1 | whole script | `# md:check-docs` |
