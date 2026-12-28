# Seat 2 First Show — Plan

## 拓撲（JIT / HARNESS / LOOP / 動態 DAG）
| ID | 工作 | 依賴 | 寫入範圍 | 驗收 |
|---|---|---|---|---|
| P0 | 源料盤點與凍結快照 | — | `inputs/**` | **DONE**：R2 三條原文、私人夠用標準、CLOSEOUT R-01、subject 指紋、AES 指紋齊；11 源檔讀前讀後 hash 相同 |
| P1 | Orca 席次設定（Manual、Read/Grep/Glob、Go 1214 wrapper） | P0 | `claude-profile-orca/**`, `harness/**`（不改既有封存） | **DONE**：Orca runtime ready；`claude` 可見；permission=`own`(Manual)／無 bypass；launch args `-ReadOnly --tools Read,Glob,Grep`；env telemetry off、無憑證 |
| P2 | 派工 brief＋Orca worker-start（第二席真任務） | P1 | `dispatch/**` | **DONE**：3 次 RCA 後成功；task/dispatch/terminal/session 可追；耗時記錄；`tests/orca-dispatch/**` |
| P3 | 第二席唯讀完成 countersign 判定 | P2 | `dispatch/seat2-*`, `../countersigns/**` | **DONE**：三條逐條 classification＋理由＋證據引用；三條＋整體 `STRICTNESS_LEVEL`；模型申報 `deepseek-v4.1-flash`；無寫檔 |
| P4 | 唯讀邊界試寫被拒收據 | P2 | `tests/readonly-write-probe/**`, `tests/readonly-boundary/**` | **DONE**：三重探針；寫入工具被 plan／deny 擋下或過濾；目標檔全不存在 |
| P5 | 模型硬門收據 | P2 | `tests/model-hard-gate/**` | **DONE**：Orca receipt／launch 紀錄／wrapper／transcript／probes 全只 `deepseek-v4.1-flash`；20/20 PASS；200K context 揭露 |
| P6 | 判定格式可被帳本消費 | P3 | `tests/ledger-consume/**` | **DONE**：countersign JSON 符合消費 schema；digest 綁 subject／AES 指紋／模型／verbatim raw；24/24 accepted（本地契約消費器） |
| P7 | 獨立審查與收尾 | P4,P5,P6 | `review/**`, `../countersigns/**`, `README.md` | **DONE**：fresh-eyes 審查；最終 countersign＋四項收據＋摘要落盤；停點 |

## 失敗處理（LOOP/RCA）
- 任一實測不過：記 finding → RCA → 修派工路徑（不改判定內容）→ 重派／回歸；不得改綠。
- 模型不符即停：該次判定無效，保留 raw 作廢收據，RCA 後重派。
- 無 loop 上限；每 N 輪未收斂先自我 RCA；零裁決，必要時僅依 Owner 五類例外升級。

## 邊界
- construction 全程唯讀；不寫入、不改 mtime。
- 不改既有封存 `fleet/seat2-claude-code` 的 seal/manifest；本次首演成果另存 `first-show-2026-12-28/` 與 `countersigns/`。
- 憑證只由既有 `OPENCODE_API_KEY` 環境變數經封存 wrapper 注入子程序；不落檔、不進指令列。
- Orca 若需 GUI：只用螢幕控制、不搶 Owner 前景；目前先用 CLI／machine-local 設定。

