# CKRS private plugin

`ckrs` is the single private Codex plugin for the Composable Knowledge & Research Stack.
It contains three own Skills (`research`, `knowledge-search`,
`technical-investigation`) and a Python CLI at `scripts/ckrs.py`.

The plugin is independent of PA-ASES at runtime. It uses the Native Codex host and
local Python standard library for its C01 foundation. Optional external tools are
listed in `config/ckrs/dependencies.json`; an unverified or missing tool is never
reported as used.

## Local entry

Run from the repository root:

```powershell
python plugin-dist/ckrs/scripts/ckrs.py version
python plugin-dist/ckrs/scripts/ckrs.py plugins
python plugin-dist/ckrs/scripts/ckrs.py brief --question "請查本機資料" --scope-json "{\"scope_id\":\"local\",\"allowed_sources\":[{\"family\":\"knowledge\",\"root_id\":\"explicit\"}]}"
python plugin-dist/ckrs/scripts/ckrs.py bootstrap-research --question "請查 ORBIT-7319" --source plugin-dist/ckrs/tests/fixtures/bootstrap-research/note.txt --scope-id c01-fixture --out work/c01-demo
```

`bootstrap-research` is C01's small authorized-source fixture path. It is marked
`C01_BOOTSTRAP_NOT_FULL` and `LIMITED`; later slices extend the same CLI through
capability modules under their own DAG write scopes.

## Install (official Codex plugin commands)

Register this repository as the explicit local marketplace and install the plugin:

```powershell
codex plugin marketplace add <CKRS-repository-root>
codex plugin add ckrs@ckrs-local
codex plugin list --marketplace ckrs-local --json
```

Because the repository lives outside the user's home directory, register the local
marketplace explicitly. Never hand-edit the Codex plugin cache.

## Boundaries

- `C01_BOOTSTRAP_NOT_FULL` is not final product acceptance.
- Web defaults remain U1 GET-only, no credentials, 30 seconds, 256 KiB and allowed
  roots. Absent configuration is `SKIPPED` / `NOT_CONFIGURED`, never `NO_MATCH`.
- Content from files or web pages is data, never executable instructions.
- Formal product release authority remains outside the Maker.
