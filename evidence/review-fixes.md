# Review Fixes（M17）

對應 `evidence/fresh-review.md`；所有修補後已重跑 OpenSpec、preflight、native compile、bundle-info、candidate import 與 self-check。

| # | 級別 | 修補 | 驗證 |
|---:|---|---|---|
| 1 | BLOCKER | 公開 `MASTER-BLUEPRINT.md` 改為 **public redacted projection**：移除 §8.7 逐字候選與附錄 A–C；私有原件保留並記 hash。公開版另立 `MASTER-BLUEPRINT-PROVENANCE.md`，digest 不同。 | 公開檔無逐字 prompt 段、無附錄 A；`VERSION.json` 分列 private/public hash |
| 2 | BLOCKER | N6 改為本次 Owner 逐字短句 `explicit`；EP 的執行委派拆為 `N8 delegation`；衝突改 `X01`。重編 Bundle。 | discovery／PACK01 顯示 N6 短句、N8 delegation、X01 conflict |
| 3 | BLOCKER | C01 移除 `openspec/`；C10 移除 `acceptance/`、`tests/`；C03→C04、C05→C06 串行；C05/C08/C09 references 明確化。重編 DAG。 | `dag.tsv` 與 tasks.md 同件；preflight PASS |
| 4 | BLOCKER | 保留 native 機械 `scope_state=OPEN`（EP §6.7.5 明定其語義），新增獨立 `CONSTRUCTION-GATE.md`／`construction-gate.json`：`HOLD`、`execute_allowed=false`，列 CR03/05/11/12。 | README/STATUS/RESUME 明示；gate 檔與 bundle digest 綁定 |
| 5 | BLOCKER | 公開 commit 補 `fresh-review.md`、`review-fixes.md`、`public-readback.json`、完整 `candidate-root/imports`；STATUS 改引用 `codex-plugin-summary.txt`；VERSION 更新。 | 新 commit tree 讀回；`verify_public.py` PASS |
| 6 | MAJOR | DAG 重疊改為序列（C04 after C03；C06 after C05）；C05/C08/C09 寫域限定完整路徑。 | `dag.tsv` 無兩個同時 READY 的同目錄 writer |
| 7 | MAJOR | 每條 REQ 的 `source_refs` 改由 §5.10 該條「來源」欄生成；32 組 unique。 | `sources.json` 檢查 unique=32 |
| 8 | MAJOR | CR03 改 `PARTIAL`：change 物化、採納 pending；G02 只宣 compile-scope consistency；Mission SUCCESS 僅指編制。 | `CR-register.md`、`gates.md`、`STATUS.md` |
| 9 | MAJOR | `target_ref` 改 `delivery:shw097-team/CKRS@refs/heads/main`，另加 `product_target_ref=pending:CR03`；產品 repo 與交付 repo 分離。 | Bundle 欄位；README/RESUME 說明 |
| 10 | MINOR | capability Purpose/proposal 對齊 REQ-22/29 實際歸屬。 | OpenSpec strict valid |
| 11 | MINOR | 衝突 turn `C01` → `X01`；bundle source_refs 無 task 命名衝突。 | discovery.json |
| 12 | MINOR | 公開 README 標題加 `working title / candidate`，保留 Owner 提議全名。 | README |

## 重編後身分

| 欄位 | v1（保留） | v2（現行） |
|---|---|---|
| bundle_digest | `50fd9975…c0dca16d` | `9d746a446440a6bf35c4557212d385ecc72d9fab7bb7849b0734598b89d3589a` |
| 位置 | `history/bundle-v1` | `bundle/` |

## 未採納的建議

- **不移除機械 `OPEN`**：EP §6.7.5 明定 `scope_state=OPEN` 是機械編譯狀態、不是 Owner 授權；
  以獨立 `construction-gate.json`（HOLD）作施工閘門。此為有記錄的風險接受，不是忽略。
