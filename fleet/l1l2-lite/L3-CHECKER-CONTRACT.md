# L3 Checker Contract（簡易版）

本契約只定版 L3 檢查席的派工與判定介面；它不是 runtime、不是第二帳本、不是常駐服務。

## 1. 正式路與呈現路

- **正式路**：第二席直接 CLI（`fleet/seat2-claude-code/claude/claude-seat2.ps1`）唯讀執行。
- **Orca 路**：只作**呈現／派工台**（Orca-managed terminal）；同一 brief、同一 subject 可經 Orca 終端再跑一次作對照，判定 diff 入帳。
- 兩路判定都不是完成權威；判定回到 AES 帳本＋第二席 checker，L2 只派工。

## 2. 模型硬門（不變）

- 只准經 OpenCode Go 使用 `deepseek-v4.1-flash`（DeepSeek V4.1 Flash 1214；canonical `deepseek/deepseek-v4.1-flash-1214`）。
- 全部模型槽釘版：`model`、`ANTHROPIC_MODEL`、`ANTHROPIC_DEFAULT_OPUS_MODEL`、`ANTHROPIC_DEFAULT_SONNET_MODEL`、`ANTHROPIC_DEFAULT_HAIKU_MODEL`、`CLAUDE_CODE_SUBAGENT_MODEL`、`ANTHROPIC_SMALL_FAST_MODEL`。
- 任何 observed model 不符，**停工、該次判定無效**；不得為了工具或結果改判定或改模型。
- `SAME_MODEL_BOUNDED` 必須明文標示（fresh context／異 harness，不是異家族）。

## 3. 唯讀以工具清單強制

- 第二席：Manual／`defaultMode=plan`＋deny `Edit,Write,NotebookEdit,Bash,WebFetch,WebSearch,Task,Agent`，派工命令再加 `--tools Read,Glob,Grep`；不得依賴提示詞。
- 第三席 OpenCode：專用 agent `seat3-readonly` 的 `tools` 與 `permission` 只允許 `read/glob/grep/list`；`bash/edit/apply_patch/task/webfetch/websearch/skill/todowrite` 全部 deny。
- 若實際工具面不是唯讀，判定無效；不得以「模型說有遵守」代替工具面證據。

## 4. 雙指紋綁定與失效

- 每份判定必須回顯並綁定：
  - **標準指紋**：`PRIVATE-ENOUGH-STANDARD-v3` + SHA-256 `3f1abb48267978863c60d8bc82511255822b2cd17b4cc55744a7969e9941d05e`
  - **subject 指紋**：subject manifest 的 canonical SHA-256
- 換版（標準或 subject 任一變更）→ 舊判定自動失效，不得補丁沿用；需重派新 brief。
- `brief` 模板必須有標準版本／指紋欄、subject 指紋欄，並告知「已有先行分類存在、內容不給」。

## 5. 判定 envelope（harness 落盤）

模型只回傳 `L3_CHECKER_DECISION_V1` JSON；harness 在其外包上：

- `route`, `seat_id`, `model_observed`, `model_usage_keys`, `model_gate_pass`
- `brief_sha256`, `subject_sha256`, `standard_sha256`
- `raw_stdout_sha256`, `raw_stderr_sha256`, `raw_result_sha256`
- `read_only_surface_evidence`
- `decision_digest`（canonical JSON）
- `claim_ceiling=TEST_ENV_ONLY`、`host_authenticity_verified=false`、`same_model_bounded=true`

任一必填欄位缺失、指紋不符、model gate false、工具面非唯讀 → 該判定 `INVALID`，不得入完成帳。
