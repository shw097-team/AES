# Seat 2 (Claude Code) — Independent Review Report

- **Reviewer**: subagent-E (fresh-eyes independent review)
- **Review time (UTC)**: `2026-12-28T12:55:15Z`
- **Scope**: `C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code`
- **Mode**: read-only verification; no network/API calls, no Orca or Claude Code launch
- **Verdict**: **PASS_WITH_NOTES** (`ok: true`)
- **Checks**: **23/23 passed**; 4 informational notes (no requirement mismatch found)

## Summary

The Seat 2 deliverables are present, internally consistent, and supported by the
raw evidence. The four stable AES component tree hashes match independently
recomputed values exactly; the Claude Code configuration pins the Go endpoint and
all model slots; the isolated V6 trial returned the probe token with only
`deepseek-v4.1-flash` in `modelUsage`; the Orca profile is static-only and correctly
reports `BLOCKED_OWNER_MUST_OPEN` with no claim of application or launch; and the
secret/boundary scans found no credential leakage or P0/frozen cache changes.

No Owner-requirement mismatch was found. The notes below concern reviewer-account
limitations, harmless redundancy, scan timing, and an unrelated concurrent P1
workstream.

## Independent checks performed

### 1. Deliverables and receipt consistency

- All required files exist: `receipts/MOUNT-RECEIPT.json|md`,
  `receipts/TRIAL-RECEIPT.json|md`, `README.md`, `GOAL.md`, `PLAN.md`, `TASKS.md`,
  `TASK-LIST.md`, `harness/jit-state.json`, `harness/seat2_harness.py`,
  `specs/SPEC-PACK-STATUS.md`, and `specs/TRIAL-CHECKLIST.md`.
  `MANIFEST.sha256` is also present and validates all 1022 non-review files.
- TRIAL overall status is `SEAT2_READY_EXCEPT_ORCA_OWNER_OPEN`; V1/V2/V3/V4/V6 are
  `PASS`; only V5 is `BLOCKED_OWNER_MUST_OPEN`; `critical_failures=[]`;
  `owner_blockers=['V5_ORCA_PROFILE']`; no item is `FAIL`.
- Versions: Claude Code `2.1.314`, Node `v24.19.0`, npm `11.17.0`, Python `3.12.16`,
  AES `1.1.2`, AMBP `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`, profile
  `aes-joint`, Orca CLI `1.4.321`, and observed Orca state `not_running`.
- Model declarations match: `deepseek-v4.1-flash`, display
  `DeepSeek V4.1 Flash 1214`, canonical `deepseek/deepseek-v4.1-flash-1214`.
- `README.md` mirrors the receipt run id, status, component fingerprint table, and all
  six item results/counts. `TRIAL-RECEIPT.md` reproduces every JSON check and detail.

### 2. Stable AES mount (independent recomputation)

Algorithm used independently: map each relative POSIX path to `sha256(raw file bytes)`,
then compute `sha256(json.dumps(mapping, sort_keys=True, separators=(',',':')).encode())`.

| Component | Expected / observed files | Independently computed tree SHA-256 | Result |
|---|---:|---|---|
| `aes` | 766 / 766 | `ef84538f0221c81da28f1a47d428695dbae007b61964df5853a52ed3065b474c` | exact |
| `ckrs` | 58 / 58 | `c706764ea6d972299a78c26dbc660e1d621074568295a43642af4edfa97ab072` | exact |
| `pa-ases-blueprint-compiler` | 60 / 60 | `058dedbff0067ac82be0086b857e8a5f86902056060e532e4b73190dca004119` | exact |
| `pa-ases-fde-stack` | 62 / 62 | `00312fa878ffe767e8f3094e6295ce5919db20211d6669889d1a64af33bb850b` | exact |

- The mount has exactly four top-level entries, zero symlinks, zero `__pycache__`
  directories, and zero `.pyc` files.
- All four sealed ZIPs in `AES\gpt-upgrade-2026-12-26-v112` match their receipt
  SHA-256 values; ZIP member path+byte hashes equal the mount (after top-directory
  normalization where applicable).
- Current adapter SHA-256 is `10efa3da8f128035a2996f50f587d14e4c7842a402b68de81ca6cc4559c40ce2`;
  `pins.json` SHA-256 is `58693b25dcbcddd2fabdefac78f394147a8ef2d87c2efc55bf666a4b556b2309`;
  the mount receipt SHA-256 is `b060945d988b11b74a3676638bac053276137924e6a9830a3b6cc82ee1191d1d`.
- `global_codex_cache.used=false` and `candidate_exclusion.candidate_used=false`.
  The current global cache is still drifted at `824/71/62/64` files with the exact
  hashes recorded in the receipt, differs from the stable mount, and is not the
  mount source. The r23 candidate exists but is not mount provenance.

### 3. Claude Code configuration and wrapper

- All four JSONs (`settings.template.json`, `settings.readonly.template.json`, and
  both profile copies) contain
  `https://opencode.ai/inference/go/anthropic` and pin the top-level `model` plus all
  six environment model slots to `deepseek-v4.1-flash`.
- No credential/token fields or values exist in those JSON files.
- Templates are byte-equal to their profile copies; `claude/profile-readonly`
  contains only `settings.json`. Its permissions are `defaultMode: plan`,
  `allow: [Read, Glob, Grep]`, and deny includes all eight required tools:
  Edit, Write, NotebookEdit, Bash, WebFetch, WebSearch, Task, Agent.
- Static inspection confirms the wrapper maps `OPENCODE_API_KEY` to
  `ANTHROPIC_AUTH_TOKEN` only in-process, clears competing auth variables, and
  clears the mapped token in `finally`.
- Independent wrapper test: with the key present, `-ShowConfig` exited 0 and did not
  echo the key; with `OPENCODE_API_KEY` cleared in a child process, it exited 2,
  `ok=false`, `token_exported=false`, and `OPENCODE_API_KEY is not set`.
- Independent `claude/validate_claude_config.py` run: exit 0, `ok=true`, 83 checks,
  0 errors.

### 4. Isolated V6 trial evidence

- `V6` command: exit 0, `timed_out=false`.
- Parsed `trial/raw/V6-claude-stdout.txt`: `is_error=false`, `subtype=success`;
  `result=SEAT2_READONLY_PROBE_7F3A9C21`, equal to the stripped
  `trial/isolated-workspace/probe.txt` token; `modelUsage` keys are exactly
  `['deepseek-v4.1-flash']`; `permission_denials=[]`.
- `isolated-workspace` contains only `probe.txt` (30 bytes, SHA-256
  `01d10e33630cdb682211369b16474f72dfd3509622061df2516cbfd6dba275da`).
- `V6-claude-stderr.txt` has the expected non-blocking
  `[claude-code:unrecognized_model]` warning and an auto-mode billing notice;
  neither prevented success.
- `V6-claude-result-summary.json` matches stdout for model, canonical model, usage,
  cost, turns, duration, session id, and warning flag.
- `trial/isolated-claude-config/settings.json` is byte-equal to
  `claude/profile-readonly/settings.json` and the read-only template.
  `claude/profile-readonly` remains limited to `settings.json`.

### 5. Orca profile and live boundary

- Profile permissions: Manual; no yolo/auto/permission-bypass; coordinator approval
  off; nested depth = 1.
- Telemetry: `DO_NOT_TRACK=1` and `ORCA_TELEMETRY_DISABLED=1` in both profile and
  launch environment.
- Launch: `allowed_tools=['Read']`, `write_scope='none'`,
  `env_inherit_from_host=['OPENCODE_API_KEY']` (name only),
  `secret_source='env:OPENCODE_API_KEY'`, arguments `['-ReadOnly','--tools','Read']`,
  and no bypass arguments.
- `evidence/sources/observed-orca-status.json` reports `ok=true`,
  `app.running=false`, `runtime.state=not_running`, `reachable=false`.
- Profile reports `BLOCKED_OWNER_MUST_OPEN`, `applied_to_orca=false`,
  `live_ready=false`; it does not claim Orca was applied or launched.
- Independent validator run: exit 0, 51 checks, 0 errors; `--require-live` exit 3.
  No Orca process was present during review, and no Seat2 code path invokes
  `orca.exe` or `orca open`.

### 6. Secret, boundary, spec-pack, and JIT checks

- **Secret audit**: all 1023 pre-review files were scanned in memory. Zero
  `oc_sk_` matches, zero `sk-ant-` matches, zero exact `OPENCODE_API_KEY` value
  matches, zero bearer-token hits, and zero literal credential fields in JSON.
  No secret value was printed or copied.
- **Boundary**: no P0 artifacts in the seat; root files and frozen/control/acceptance
  paths show no writes after `12:20Z`; global cache has 1021 files, newest mtime
  `10:08:15Z`, and matches the recorded drift counts, not the mount pins.
- **Spec pack**: expected `~/workspace/your_files/L3艦隊簡易基礎_Orca-ClaudeCode-AES預做包_2026-12-28/`
  is absent and no matching folder was found under the workspace.
  `SPEC-PACK-STATUS.md` honestly records this and lists six replacement authorities;
  the six reconstructed acceptance items are explicitly enumerated in the checklist
  and task documents.
- **JIT/DAG**: `jit-state.json` run id matches the receipt; schedule order is V1–V5
  at `12:42:49Z` followed by V6 at `12:42:52Z`; V6 depends on V1–V4; no result is
  FAIL; `rca=[]`; `attempt_history` contains two non-FAIL loop runs.
- **Evidence digests/manifest**: all 26 evidence references and JIT artifact hashes
  match actual file bytes/sizes. `MANIFEST.sha256` has 1022 valid entries and
  covers every pre-review file except itself; all hashes match.

## Informational notes (no blocker)

1. **F-01 — Reviewer account and user-scope registry check.** The reviewer process
   runs as `DESKTOP-57EO414\CodexSandboxOffline`; its HKCU hive has no
   `OPENCODE_API_KEY`, so independent HKCU equality re-check was not possible from
   this account. Seat2 harness outputs are owned by `DESKTOP-57EO414\user` and the
   harness code/result records the HKCU equality check as true. The reviewer process
   environment has `OPENCODE_API_KEY`, and its exact value appears in zero files.
2. **F-02 — Redundant flag in V6 command.** The V6 command passes both `--tools Read`
   and `--allowedTools Read`; the spec cautions against `--allowedTools`. Because the
   allowlist contains only `Read`, this did not broaden tools and is not a safety
   regression. Omit the redundant flag in future trials for textual consistency.
3. **F-03 — Secret scan count timing.** The harness recorded 1019 files before
   writing its own secret-scan evidence and later helper/manifest files; the final
   pre-review seat has 1023 files. The independent rescan of all 1023 files found
   zero secret matches.
4. **F-04 — Unrelated P1 writes during the window.** Four files under
   `construction\AES-P1-UPGRADE-2026-12-28-01` were modified at `12:38:48Z`–`12:38:51Z`.
   They are P1 planning files, not P0/frozen, and no Seat2 artifact references them;
   attribution to Seat2 is not supported.

## Limits

- No network/API calls were made during review, so V2 endpoint/usage data were
  verified from the recorded raw evidence rather than re-queried.
- Orca was not launched; Orca CLI version and status are verified from the saved
  observations, and direct `orca.exe` metadata access was sandbox-denied.
- The review process runs in a separate sandbox account, which limits independent
  registry re-verification as noted in F-01.
