# Documentation templates

Which template applies to a file depends on whether that file carries a **mechanical
contract** — that is, whether `scripts/check-docs.sh` verifies its companion.

| File | Template | Enforced by CI |
|---|---|---|
| `*.ts`, `*.tsx`, `*.d.ts` | [`source-module.md`](source-module.md) | yes — structure and byte-exact fences |
| `*.sh`, extensionless shell scripts | [`source-module.md`](source-module.md) | yes — `# md:` markers, whole-file fence |
| `package.json`, `tsconfig.json`, `index.html`, dotfiles | [`config-file.md`](config-file.md) | no — convention only |
| `*.css` | none | no — documented in the consuming module's companion |

## The distinction that matters

For a **supported source**, the companion embeds the code verbatim and
`scripts/sync-companion-code` proves it byte for byte. Duplicating code there is safe,
because drift is impossible: it fails CI in the commit that causes it.

For a **configuration file**, nothing verifies anything. Pasting the file into its
companion therefore creates a copy that will silently diverge and then actively mislead a
reader who trusts it. `config-file.md` is built around that constraint: document the
decisions, the cross-file couplings and the failure modes, and quote only the individual
keys under discussion.

## CSS

Stylesheets have no companion. `src/styles/tokens.css` and `src/styles/global.css` carry
their own file-level comment blocks — CSS is not subject to RULE 9, which governs
TypeScript sources only — and a component's `.module.css` is documented in the companion of
the component that imports it. Splitting a component's styling rationale across two files
would put it where nobody reading the component would look.

## Amending a template

`source-module.md` is a contract, not a suggestion: `scripts/check-docs.sh` and
`scripts/companion_tool.py` implement its rules. Changing a HARD RULE means changing all
three in one pull request, and the change needs an ADR — see
[`docs/adr/0001-companion-contract-for-typescript.md`](../adr/0001-companion-contract-for-typescript.md),
which established the current version.
