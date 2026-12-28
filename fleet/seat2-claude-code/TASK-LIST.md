# Seat 2 (Claude Code) — Task List

| ID | 任務 | 依賴 | 狀態 | 證據／收據 |
|---|---|---|---|---|
| T0 | Recon、規格包缺席記錄、官方來源查證 | — | DONE | `specs/SPEC-PACK-STATUS.md`, `evidence/sources/` |
| T1 | Claude Code 設定模板、包裝器、唯讀 profile | T0 | DONE | `claude/`, `specs/CONFIG-TEMPLATE.md` |
| T2 | AES 1.1.2 薄適配、穩定版掛載、掛載收據 | T0 | DONE | `aes-adapter/`, `mount/`, `receipts/MOUNT-RECEIPT.*` |
| T3 | Orca Manual＋唯讀 profile、Owner 開啟清單 | T0 | DONE（靜態；live BLOCKED_OWNER_MUST_OPEN） | `orca/`, `specs/ORCA-READONLY-PROFILE.md` |
| T4 | Harness／JIT DAG／六項 runner | T1,T2,T3 | DONE | `harness/`, `specs/TRIAL-CHECKLIST.md` |
| T5 | 隔離試跑 Claude Code→Go 1214 | T4 | DONE | `trial/`, `logs/`, `receipts/TRIAL-RECEIPT.*` |
| T6 | 掛載收據＋試跑收據＋白話摘要＋MANIFEST | T5 | DONE | `receipts/`, `README.md`, `MANIFEST.sha256` |
| T7 | 獨立審查／回歸 | T6 | DONE（23/23 checks，PASS_WITH_NOTES，ok=true） | `review/verdict.json`, `review/REVIEW-REPORT.md`, `review/DISPOSITION.md` |

## 六項驗收摘要
- **V1** 工具鏈版本回報
- **V2** Go 端點／1214 模型目錄／額度讀取（env-only 金鑰）
- **V3** Claude Code 設定（端點＋1214 全釘＋零金鑰）
- **V4** AES 1.1.2 薄適配＋四組指紋＋掛載收據
- **V5** Orca Manual＋唯讀 profile（live 待 Owner 開啟）
- **V6** 隔離 headless 試跑（唯讀、模型 1214）

## 停點
試跑收據落盤、逐項結果與白話摘要完成即停；不擴張艦隊、不接 GENIE、不結 P0 案。

