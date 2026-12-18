# CKRS v0.4.1 vs Native — SUNF-VNMCE 隔離 A/B 結果

日期：2026-12-19（Asia/Taipei）  
Subject：CKRS v0.4.1 / plugin tree `97eb080f9944b217902ba238ec3bee5f19a7580d4edfa4cfe18ca998a10ff982` / product code commit `a640ed49a3b926ef5805e17599408ac38d97b931`  
模型：`opencode-go/deepseek-v4.1-flash`（reasoning high）經 local loopback `desktop_router` 至 OpenCode Go  
設計：2 臂 × 2 repeats，共 4 格，每格全新隔離 `CODEX_HOME`、獨立 `work/` 與 `TEMP/TMP`；prompts 只差 `掛載` / `不掛載`，均指名 CKRS v0.4.1。  
盲評：2 位 fresh-context 盲評者，只讀中性化 `CASE-01..04` 與 rubric，評分後才解封 mapping。

## 1. 裁決

**SUNF-VNMCE 任務級 gate：PASS。**

- Wall time：CKRS / Native = **1.3027×**（門檻 ≤1.5×）
- Tokens（main rollout）：**1.4834×**（門檻 ≤2.0×）
- Tokens（含該 cell 所有新 rollout，含 approval-reviewer）：**1.5537×**（門檻 ≤2.0×）
- 盲評：CKRS `122/256` vs Native `113/256`；每 case/裁判平均 **30.5/32 vs 28.25/32**
- 兩位盲評者都將 CKRS case 排第一；兩個 repeat pair（r1 `64 vs 60`、r2 `58 vs 53`）皆 CKRS 勝
- Critical errors：**0 / 0**
- 成本與品質門檻全部合取通過。

**範圍限制：** 此結果只支持「SUNF-VNMCE 此題 × 2 repeats」的任務級結論；不能外推為所有研究題型「全面勝過 Native」。全面主張仍需另行 pre-register 的多題分層 benchmark。

## 2. Telemetry

| Arm | Case | Repeat | Wall s | Main tokens | Aggregate tokens | Delivery files | Valid |
|---|---:|---:|---:|---:|---:|---:|---|
| CKRS v0.4.1 | CASE-02 | 1 | 1509.471 | 10,977,780 | 16,944,365 | 34 | yes |
| CKRS v0.4.1 | CASE-01 | 2 | 1129.067 | 6,685,980 | 10,463,143 | 53 | yes |
| Native | CASE-04 | 1 | 1271.353 | 8,803,115 | 12,947,376 | 3 | yes |
| Native | CASE-03 | 2 | 754.054 | 3,104,665 | 4,692,580 | 1 | yes |
| **CKRS mean** | — | — | **1319.269** | **8,831,880** | **13,703,754** | — | 2/2 |
| **Native mean** | — | — | **1012.704** | **5,953,890** | **8,819,978** | — | 2/2 |

四格 exit 0、無 timeout；`credentials_removed_after_run=true`。Telemetry 來自每格自己的 rollout：
activity time 取 `task_complete.duration_ms`（fallback first→last timestamp），total tokens 取最後一筆 cumulative `total_token_usage.total_tokens`，不累加 cumulative snapshots。

## 3. 盲評分數（解封後）

Mapping（盲評時不可見）：CASE-01= CKRS r2、CASE-02= CKRS r1、CASE-03= Native r2、CASE-04= Native r1。

| Case | Arm | Repeat | J1 total /32 | J2 total /32 | Combined /64 | Critical errors |
|---|---|---:|---:|---:|---:|---:|
| CASE-01 | CKRS v0.4.1 | 2 | 30 | 28 | 58 | 0 |
| CASE-02 | CKRS v0.4.1 | 1 | 32 | 32 | 64 | 0 |
| CASE-03 | Native | 2 | 26 | 27 | 53 | 0 |
| CASE-04 | Native | 1 | 29 | 31 | 60 | 0 |
| **CKRS arm** | — | — | — | — | **122 / 256** | **0** |
| **Native arm** | — | — | — | — | **113 / 256** | **0** |

### Preferred overall

- J1：`CASE-02 (CKRS) > CASE-01 (CKRS) > CASE-04 (Native) > CASE-03 (Native)`
- J2：`CASE-02 (CKRS) > CASE-04 (Native) > CASE-01 (CKRS) > CASE-03 (Native)`
- 兩位評審首選皆為 CKRS r1（CASE-02）。

## 4. 已知弱點 / v0.5 RCA 輸入

即使 gate 通過，評審仍指出可用於 v0.5 的缺口：

1. **r2 覆蓋廣度不穩**：CASE-01 較精簡，未完整展開 40 項 RCA、LB/EB 阻斷、AIF 十痛點表、E12-EDD、十四飛輪細目；部分早期原始意圖與後續「11經+1／第二次解碼」未納入。
2. **CASE-02 篇幅密度高**：完整但長、工具流程敘述略重；部分清單為代表性列舉，可再精簡導航與附錄。
3. **證據軸只覆蓋 material claims**：53 筆來源中有正式 evidence-verify 的約 12 claims；其餘引文仍靠人工核對，需 v0.5 加強全報告引文審計／覆蓋缺口檢查。
4. **個別口徑張力**：評審指出 P12 `EB16?` 與後文 EB01–14 不一致，需回原文校正；這屬內容品質而非 harness 故障。
5. **品質仍有人工判準差異**：兩評審對個別維度有 ±1 差異，但整體排序與首選一致。

## 5. 證據檔案

- `telemetry-summary.json`：runner 的完整 telemetry summary
- `result.json`：解封後的逐 case／逐維度／pairing／gate 結果
- `control/mapping.json`：盲化 mapping（評分後解封）
- `judges/j1_result.json`、`judges/j2_result.json`：兩位盲評者原始 JSON
- `reports/CASE-01.md` … `reports/CASE-04.md`：四份 canonical report
- `reports/final_message_CASE-01.txt` …：四份 final message
- `blind-manifest.json`：盲化交付檔清單與 SHA-256
- 原始 run 目錄（不進 git）：`work/ckrs-v041-outcome-jit-2026.12.18/ab_run_2026-12-19_r1/`

## 6. 限制

- 單題 × 2 repeats，非多題正式 benchmark。
- `CASE` 內容雖已中性化路徑，報告內文仍可能提到自身方法或工具；評審並未取得 mapping。
- 邏輯隔離的 `cwd` / `CODEX_HOME` 不是 OS 安全邊界；本輪以獨立 home、work、TEMP、中性盲化與評審不越界指令控制污染。
- `aggregate_total_tokens` 含 approval-reviewer 新 rollout；main rollout token 亦單獨列示，兩者皆在 2× 門檻內。
