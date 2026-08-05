#!/usr/bin/env bash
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
