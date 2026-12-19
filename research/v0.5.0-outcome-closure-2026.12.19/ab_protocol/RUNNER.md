# Isolated A/B Runner

`run_fair_ab.py` executes the frozen `prompts.json` against four fresh,
pre-authenticated, isolated `CODEX_HOME` directories supplied by the Owner:

```text
<homes-root>/
  native-01/
  native-02/
  ckrs-01/
  ckrs-02/
```

The runner **never reads, copies, prints, or stores credentials**. Prepare the
four homes yourself (or explicitly authorize their preparation). Each CKRS home
receives only the official local plugin install; Native homes must contain no
CKRS cache or config entry.

## Run

```powershell
python -B run_fair_ab.py `
  --homes-root <prepared-homes-root> `
  --product <CKRS product root> `
  --out-root <fresh-run-root> `
  --install-ckrs `
  --max-parallel 2 `
  --timeout 3600
```

Use `--check-only` first to validate the four homes, official CKRS install,
per-tree SHA-256, Native no-CKRS condition, and prompt freeze without invoking
the model. `--self-test` validates rollout telemetry parsing (last cumulative
tokens, `task_complete.duration_ms`, no double counting).

The runner:

1. validates prompts/freeze values and homes;
2. launches independent `codex exec` cells in neutral `cell-01..04` work dirs
   with separate `TEMP/TMP` and CODEX_HOME, preserving exact prompts;
3. captures raw stdout/stderr, last message, delivery files, and new rollouts;
4. computes activity time (`task_complete.duration_ms`, fallback first→last
   timestamp) and last cumulative `total_token_usage.total_tokens`;
5. writes a shuffled blind copy under `out-root/blind/` with no arm labels and
   a private `control/mapping.json`;
6. writes `summary.json` with ratios and telemetry-only gates; quality remains
   `PENDING` until fresh-context blind judges score `blind/` with `rubric.json`.

## Non-negotiables

- Do not append method/location/format instructions to the frozen prompts.
- Keep control/mapping/gold outside arm-visible trees; logical CODEX_HOME
  separation is not an OS security boundary.
- Judge blind copies in fresh contexts; do not expose mapping before scoring.
- If any gate fails, record the failure, run RCA, and register a new iteration.
- A single SUNF-VNMCE gate supports only task-level evidence; a broad claim
  needs a separate multi-task benchmark.
