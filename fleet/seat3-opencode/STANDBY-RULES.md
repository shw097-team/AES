# 第三席（seat3-opencode）待命與故障接手規則

> **席位**：`seat3-opencode`（OpenCode CLI，釘版 `1.19.6`）  
> **模型**：`deepseek-v4.1-flash`（DeepSeek V4.1 Flash 1214；canonical `deepseek/deepseek-v4.1-flash-1214`）  
> **宣稱上限**：`TEST_ENV_ONLY`；`same_model_bounded=true`

## 0. 預設狀態：待命，不派工

- 第三席**平時不派工**、不輪詢、不常駐、不建立 daemon／scheduler／listener。
- 不得作為第二席的平行常規 worker；不得因「有空」自動接手。
- 不得派三軌工作、不得寫三軌檔／AES 本體／答案卷／P1 檔。
- 不佔 Go/checker 優先序；需要模型呼叫時仍排在答案卷封存＞checker 校準＞分類抽查＞RCA 互援之後。

## 1. 唯一可啟動條件（故障接手）

只有下列之一成立才可啟動一次接手：

1. **第二席／第一席故障**：有真實失敗收據（wrapper exit≠0、模型硬門失敗、席位不可用、環境被隔離），且失敗綁定同一票／subject。
2. **Owner 明文授權**（另案；本票不代簽）。

啟動前必須有 `takeover-trigger.json`：

- `schema=SWNF_SEAT3_TAKEOVER_TRIGGER_V1`
- `primary_seat`（`seat2-claude-code` 或 `codex-main`）
- `reason_code`（例如 `PRIMARY_WRAPPER_EXIT_NONZERO`、`PRIMARY_MODEL_GATE_FAIL`、`PRIMARY_UNAVAILABLE`）
- `failure_receipt_ref` + `failure_receipt_sha256`
- `ticket_id`、`subject_sha256`、`work_order_ref`
- `controlled_fault_injection`（true/false；T6 試跑若用注入故障必須照實 true）
- `routine_dispatch=false`

沒有上述 trigger、或 `routine_dispatch=true`、或僅為一般工作 → **拒派**，回 `TAKEOVER_DENIED_NOT_A_FAILURE`。

## 2. 接手輸出（同格式判定）

- 使用同一 `CHECKER-BRIEF.template.md`（同標準版本／指紋、subject 指紋、先行分類存在但內容不給）。
- 只回 `L3_CHECKER_DECISION_V1` 格式的 JSON；必須回顯 `standard_version`、`standard_sha256`、`subject_sha256`、`model`、`same_model_bounded`、`read_only`。
- 判定由 harness 落盤到 AES 帳本事件段與 seat3 receipts；第三席程序本身無寫入工具，不自行改帳。
- 同一時間最多 1 個接手；完成即退出；不得留背景程序。
- T6 試跑通過≠正式啟用第三席；正式常態故障接手政策待 Owner 授權。

## 3. 工具面與安全

- OpenCode agent `seat3-readonly`：只允許 `read/glob/grep/list`；`edit/write/bash/apply_patch/task/webfetch/websearch/skill/todowrite/question` 全部 deny（以 `tools`＋`permission` 強制，不靠提示詞）。
- wrapper 拒絕 `--auto`、`--yolo`、任何 permission bypass 參數。
- 金鑰只從 `OPENCODE_API_KEY` 環境變數在子程序繼承；不寫檔、不印出、不進 argv。
- 隔離 XDG（state/cache/config/data）在 `fleet/seat3-opencode/runtime/**`，不污染使用者 profile。

