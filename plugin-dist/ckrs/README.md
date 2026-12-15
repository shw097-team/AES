# CKRS private plugin (v0.2.0 convergence candidate)

`ckrs` is the single private Codex plugin for the Composable Knowledge & Research Stack.
It contains three own Skills (`research`, `knowledge-search`,
`technical-investigation`) and a Python CLI at `scripts/ckrs.py`.

The plugin is independent of PA-ASES at runtime. It uses the Native Codex host and
Python standard library, with optional external tools listed in
`config/ckrs/dependencies.json`. Missing or unverified tools are never reported
as used. This candidate is **PARTIAL**; read `capabilities` for the exact
HOLD/BLOCKED list.

## Local entry

Run from the repository root:

```powershell
python plugin-dist/ckrs/scripts/ckrs.py version
python plugin-dist/ckrs/scripts/ckrs.py capabilities
python plugin-dist/ckrs/scripts/ckrs.py plugins
python plugin-dist/ckrs/scripts/ckrs.py brief --question "請查本機資料" --scope-json "{\"scope_id\":\"local\",\"allowed_sources\":[{\"family\":\"knowledge\",\"root_id\":\"explicit\"}]}"
python plugin-dist/ckrs/scripts/ckrs.py bootstrap-research --question "請查 ORBIT-7319" --source plugin-dist/ckrs/tests/fixtures/bootstrap-research/note.txt --scope-id c01-fixture --out work/c01-demo
```

`bootstrap-research` remains a small authorized-source baseline path marked
`C01_BOOTSTRAP_NOT_FULL` / `LIMITED`; it is not full completion evidence.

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
- `rlm` fails closed until a qualified model/Native recursive provider exists;
  `recursive-retrieval` is only an unqualified lexical helper.
- `fanout` is a Python contract fixture, not Native subagents; background runs
  require an explicit `--plan` and label `native_background=false`.
- KB HTTP fixture headers are not authentication; production KB positive
  requires a real identity/server ACL receipt.
- Web defaults remain U1 GET-only, no credentials, 30 seconds, 256 KiB and allowed
  roots. Absent configuration is `SKIPPED` / `NOT_CONFIGURED`, never `NO_MATCH`.
- Content from files or web pages is data, never executable instructions.
- Formal product release authority remains outside the Maker.
