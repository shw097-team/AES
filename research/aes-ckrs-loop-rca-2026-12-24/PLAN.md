# PLAN — AES、AES-CKRS LOOP RCA

## 執行原則

- 唯一 canonical writer：Main；子代理只寫各自 `lanes/<lane>/`。
- 動態 DAG：先固定 T01；T02／T03／T04／T05 並行；T06 依四路結果整合並可新增缺口節點；T07 fresh adversarial review；T08 驗證、封裝、secret scan、push、remote readback。
- 每次狀態變更記錄證據 locator；不以子代理摘要代替 Main 核對。

## 掛載與基線

- 新外掛 marketplace：`aes-fullstack-v100`（工作區本地來源，再以官方 `codex plugin add` 掛載）。
- 已掛載版本：AES `1.0.0`、CKRS `0.7.0`、Compiler `0.5.0`、FDE `0.4.0`。
- 研究基線：AES `1.0.0` / AMBP `2026.12.23-r14`，bundle digest `3bfb9bf05124b225904afa37799c16b7329733fbdec2563c053c5d0099d4dde4`。
- 已知對照點：舊宿主配置仍同時存在 AES `0.11.0`／CKRS `0.6.0`／Compiler `0.4.0`／FDE `0.2.0`；研究需判定這是否為歷史漂移證據或僅相容殘留。

## 動態 DAG

| Task | 依賴 | 角色 | 並行 lane | 輸出 |
|---|---|---|---|---|
| T01 | — | Main | 掛載、基線、 provenance | `evidence/mount-and-baseline.json`, GOAL/PLAN/TASKS |
| T02 | T01 | researcher | history-intent | `lanes/history-intent/report.md`, `claims.jsonl` |
| T03 | T01 | researcher | codex-sessions | `lanes/codex-sessions/report.md`, `sessions.jsonl`, `timeline.md` |
| T04 | T01 | researcher | ckrs-chain | `lanes/ckrs-chain/report.md`, `matrix.json` |
| T05 | T01 | researcher | compiler-fde-chain | `lanes/compiler-fde-chain/report.md`, `matrix.json` |
| T06 | T02,T03,T04,T05 | Main（動態加節點） | 交叉比對、反證、RCA | `evidence/crosswalk.json`, `deliverable/AES_CKRS_LOOP_RCA.md` |
| T07 | T06 | fresh reviewer | adversarial verification | `evidence/review.md`, `review.json` |
| T08 | T07 | Main | 驗證、manifest、secret scan、push | `delivery/`, `REMOTE-READBACK.json` |

## T06 動態缺口節點

- G1：若歷史原意與 AMBP r14 條文不一致 → 新增 `REQ ↔ intent ↔ package delta` 缺口表。
- G2：若版本字串一致但 bytes／tree／commit 不一致 → 新增 artifact provenance 對照與歧義判定。
- G3：若 session 顯示只改 AES repo → 逐 repo `git status / HEAD / diff / artifact hash` 驗證。
- G4：若存在相反證據（例如內鏈 repo 確有獨立 commit/release/test）→ 必須降級或拆分結論，不可維持單一全稱判斷。
- G5：若宿主安裝、repo dist、ZIP、cache、live CLI 任一不同 → 建 live mount matrix 並以實際讀回為準。

## 驗證與交付

- 主報告必含：Executive verdict、範圍／方法、意圖重建、全部 AMBP session 清單、內鏈逐項鑑定、跨來源交叉表、RCA 五問、根因樹、最小修補方案、保留分歧／限制、證據索引。
- 驗證命令：Python 結構驗證、artifact hashes、JSON parse、source locator 存在檢查、secret scan、git diff／remote readback。
- 遠端：推送到 AES repo 的新研究分支；不改 main、不改歷史 tags、不 force-push。
