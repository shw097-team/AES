# PLAN — AES 全棧 LOOP 續作（2026-12-21）

## Goal bind

- Native Goal thread：`01a2976a-c390-7e72-a339-7ba82b9a1a15`
- Objective 見 `GOAL.md`。
- 唯一 canonical writer：Main；子代理僅做唯讀研究、独立審查與可重放诊断。

## Execution strategy

- 模式：JIT orchestration + HARNESS + LOOP + 動態 DAG。
- 每輪：`freeze → implement → test/review → RCA → repair → regression → acceptance`。
- 施工僅在 candidate branch；不改 rules、不改既有 release/tag、不重發版號。
- 同根因最多兩種策略；UNKNOWN effect 不重送；外部待簽／非阻斷項目不阻塞可自動完成工作。

## Workstreams

1. **Baseline & automation**：唯讀盤點三個 repo、Codex 插件版本、GitHub repo 狀態；跑既有自動測試取得 baseline。
2. **Clock-dependent test repair**：重現 PA `test_cli_exit_codes` 於 2026-12-21 的 stale 失敗，做最小可測試修補，保留 stale 拒絕語義。
3. **R2-P8 / CKRS candidate slice**：從 `PLANNED` 範圍找出最小、可回退、additive 的 runtime 切片，補 negative-first tests 與文件。
4. **Fact packs**：產生授權／依賴事實包與外部工具資格資料；不自動安裝工具、不改授權檔。
5. **Independent review & regression**：子代理 fresh review、完整回歸、secret scan、manifest/doctor/e2e 檢查。
6. **Publish & readback**：候選分支推送 GitHub、遠端 readback、保存 closeout/report。

## Dynamic DAG

```text
O0 freeze ──┬─▶ O1 clock test repair ────────────────┐
            ├─▶ O2 R2-P8 gap analysis ─▶ O2b slice ──┤
            ├─▶ O3 license facts ────────────────────┤
            ├─▶ O4 tool qualification facts ────────┤
            └─▶ O5 GitHub read-only audit ───────────┤
                                                     ▼
                          O6 fresh review / RCA / repair
                                                     ▼
                          O7 full regression / secret scan / manifest
                                                     ▼
                          O8 commit + push candidate refs + readback
                                                     ▼
                          O9 report / closeout / HANDOFF update
```

## Stop conditions

- 所有可自動完成項已實作並有真實測試／raw；或被具體 blocking evidence 明確隔離為 HOLD。
- 不得因外部簽章、外部評測、ruleset 或法律選擇未關閉而停止其他可自動工作（Owner 已裁定非阻斷）。
- 任何 secret 掃描命中、release bytes 變動、既有 tag 移動或 ruleset 變動均立即停止並回報。

