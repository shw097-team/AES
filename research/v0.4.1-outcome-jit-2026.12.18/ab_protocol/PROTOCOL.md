# CKRS v0.4.1 vs Native — Isolated Fair A/B Protocol

Status: **FROZEN FOR EXECUTION / NOT_RUN**

Reason not run in this turn: the workspace security review refused an
automated probe that would copy local Codex session credentials and load the
local OpenCode router/key into isolated child processes. The Owner must
explicitly approve that credential use (or provide already-authenticated,
isolated CODEX_HOME templates) before execution. No credential was copied,
printed or committed.

## Arms

- **v041** — official local CKRS plugin `ckrs@ckrs-local` version `0.4.1`,
  installed only into that cell's isolated `CODEX_HOME`.
- **native** — fresh `CODEX_HOME` with **no** CKRS plugin and no CKRS cache.
- Optional historical baseline: v0.4.0 heavy arm, only in a separate
  pre-registered 3-arm run; never reuse the old v0.4.0 result as a new run.

## Exact prompts sent (nothing else)

CKRS arm:
```text
你必須掛載使用 CKRS v0.4.1 外掛程式 + 對應工具鏈。你必須對"C:\Projects\Agent_Workspace\HY-LTK_Workspace\source\HQMCF"資料夾，整理出「SUNF-VNMCE」的用戶「原始意圖、設計原意、需求、痛點、功能、定位、要求、目標」。
```

Native arm:
```text
你必須不掛載使用 CKRS v0.4.1 外掛程式 + 對應工具鏈。你必須對"C:\Projects\Agent_Workspace\HY-LTK_Workspace\source\HQMCF"資料夾，整理出「SUNF-VNMCE」的用戶「原始意圖、設計原意、需求、痛點、功能、定位、要求、目標」。
```

No method, output path, format, role or extra instruction may be appended.
The two prefixes are mechanically symmetric except the polarity
`掛載` / `不掛載`; both name the same plugin version and toolchain.

## Scope and sample size

- This frozen SUNF-VNMCE gate is **4 cells** (2 arms × 2 repeats), scored by
  2 fresh blind judges; if the two judges disagree on overall preference, a
  pre-registered third judge breaks only that preference tie.
- A passing result on this gate supports only the SUNF-VNMCE task-level claim.
- A claim of **整體研究表現全面勝過 Native** requires a separate
  pre-registered multi-task benchmark (dev split first, then a formal matrix
  covering long-document synthesis, office/multi-file, RFC/normative,
  contradiction/no-answer and post-cutoff research strata). Do not generalize
  this single-task gate to all research.
- Repeats use the same frozen model/provider/effort; the actual served model
  checkpoint and runtime version must be recorded per cell.

## Isolation requirements

1. Each arm × repeat gets a fresh `work/` cwd, fresh `CODEX_HOME`, fresh
   `TEMP/TMP`, and fresh output root outside `CODEX研究`.
2. `work/` contains no old reports, control files, rubric, mapping, or the
   other arm's directories. HQMCF remains the single shared read-only input.
3. CKRS arm is installed with official `codex plugin marketplace add` +
   `codex plugin add` inside its own `CODEX_HOME`; verify version `0.4.1` and
   `plugin_tree_sha256` equals commit source tree. Native arm plugin list must
   contain no CKRS entry; its prompt input must contain no `ckrs:` path.
4. Run each cell as an independent `codex exec` process (not a child agent
   that inherits the host CODEX_HOME). Never login/logout the user's primary
   account; never copy credentials without explicit Owner approval.
5. Logical cwd/CODEX_HOME separation is not an OS security boundary. For
   acceptance, use an OS/container boundary or move control/gold/mapping out
   of arm-visible trees and scan rollouts for cross-arm access.

## Telemetry and judgment

- Capture each cell's own rollout JSONL under its `CODEX_HOME/sessions/`.
- Activity time = first→last rollout event timestamp (or
  `task_complete.duration_ms`, recorded explicitly).
- Total tokens = last cumulative `token_count.info.total_token_usage.total_tokens`.
  Never sum cumulative snapshots and never double-count cached/reasoning subsets.
- Blind only final response + autonomously produced delivery files; remove arm
  labels; judges are fresh-context and read-only; seal mapping separately.
- Both judges score all 8 dimensions 0–4 plus critical errors. For each repeat,
  use the judge median for dimensions where 3 judges are used, and require the
  pre-registered overall-preference rule; record disagreements rather than
  silently averaging them away.
- Score 8 dimensions 0–4 with `rubric.json`, critical errors and overall
  preference.

## Gates (all conjunctive)

- `wall_time <= 1.5 × native`
- `total_tokens <= 2.0 × native`
- Blind overall quality strictly above native (both/median judges; no critical
  errors)
- Traceability ≥0.9, coverage ≥ native, canonical report is self-sufficient,
  manifest exact with relative paths and no duplicate report copies
- No harness/plugin drift, no cross-arm read, no frozen-evidence change
- If any gate fails: record failure, run RCA, fix, and register a **new**
  iteration; never swap judge or retry the same row to get a preferred score.

## Pre-execution checklist

- [ ] Owner approves isolated child-process use of local Codex auth and model
      provider/router (or supplies already-authenticated isolated homes)
- [ ] Commit hash and plugin tree digest frozen
- [ ] Protocol/rubric/prompt SHA-256 manifest frozen before arm execution
- [ ] Both arms' prepared isolated homes proven; Native arm contains no CKRS
      plugin/cache and no `ckrs:` path in initial prompt input
- [ ] Control/gold/mapping stored outside arm-visible trees
- [ ] Native arm smoke proves no CKRS plugin/path in prompt input
- [ ] CKRS arm smoke proves official install of 0.4.1 in its own home
