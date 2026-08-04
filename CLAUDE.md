# Claude Code instructions

Read [`AGENTS.md`](AGENTS.md) completely before working in this repository. It is the
provider-neutral canonical source for project commands, the companion contract, Graphify,
cross-repo compatibility, frontend invariants, completion criteria and review policy. Do
not duplicate those rules here.

Claude Code may enable the optional Graphify hooks by copying
`.claude/settings.example.json` to `.claude/settings.local.json`. The guarded example is a
no-op when Graphify is unavailable.

## Tool setup specific to this repository

The companion tooling in `scripts/` uses only the Python standard library, so no
environment setup is needed beyond `python3` (3.11+) and `npm ci`.

After editing any `.ts` or `.tsx` file, run `./scripts/sync-companion-code` to repair fence
drift, then re-read the companion prose: the tool synchronizes code, never explanations. A
synchronized fence with stale prose passes CI and misleads the next reader, which is the
failure mode this repository is most exposed to.
