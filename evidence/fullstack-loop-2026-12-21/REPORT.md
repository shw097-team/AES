# REPORT — AES 全棧 LOOP 續作（2026-12-21）

## 1. 本輪目標與 Owner 裁定

- 任務：接續 `HANDOFF.md`／`CLOSEOUT.md` 尚未完成項目，以 JIT + HARNESS + LOOP + 動態 DAG 進行可自動完成的施工、研究、RCA、修補、回歸與證據留存。
- Owner 追加裁定（全部**非阻斷**，已記錄於 `OWNER-DECISIONS-2026-12-21.md`）：
  - 作品授權維持現狀（全部權利保留）。
  - 只跑自動測試與新功能，不改 GitHub rules／branch protection／required checks，不影響已發布版本。
  - 外部獨立評測不做（僅個人／社群使用）。
  - J5／宿主簽章維持待簽。
- 未重做既有 promotion、未改版號、未移動 tag、未重建或覆寫 release ZIP。

## 2. 執行結構

- 唯一 Native Goal：thread `01a2976a-c390-7e72-a339-7ba82b9a1a15`。
- 檔案：`GOAL.md`、`PLAN.md`、`TASKS.tsv`、`LOOP-LOG.md`。
- 三個唯讀原生子代理並行研究：
  - T04：R2-P8／CKRS PLANNED 缺口與最小 additive 切片。
  - T06：授權／依賴事實包。
  - T07：外部工具 qualification 事實清單。
- Main 維持唯一 canonical writer；所有工程變更在獨立候選分支。

## 3. 本輪施工與驗證

### 3.1 AES-PA-ASES：時鐘相依測試修補（T02/T03）

- 基準重現：`delivery/tools/tests/test_adjudication_merge.py::test_cli_exit_codes` 在 2026-12-21 失敗（records 固定 `2026-12-10` 簽章，超過 policy `max_age_hours=72`，CLI 使用真實時鐘）。
- 根因：測試 fixture 綁死過期時間；此外 CLI 測試未傳 `--observation-root`，此前只以「退出碼可為 1」寬鬆通過。
- 最小修補：測試使用相對於實際時間的新鮮 `signed_at`，傳入 `--observation-root`，並強化斷言 `verdict == PASS`、union cases=10。
- 結果：
  - 修正後 `test_adjudication_merge.py`：**38 passed**（fresh review 後鎖定 `rc == 0`）。
  - AES-PA-ASES 全量（最終）：**675 passed, 1 skipped**（97.29s）。
- 不改 production 行為、不改規則、不改 release。

### 3.2 AES：CEE 退役 claim 寫入邊界 fail-closed（T04/T05）

- T04 盤點：`AMBP/acceptance/cases.tsv` 仍有 14 案 `PLANNED`（含 AC-63 CEE 描述性／退役 claim）；`cee.py` 目前寫入路徑接受任意額外欄位，`synergy` 與 `claim_scope="1+1>2"`／`"NOT_PROVEN"` 可被寫入 prereg／trial 並綁入 digest。
- Negative-first：先新增 `test_cee.py` 負測，實跑 RED（2 failed）：
  - prereg 帶 `synergy`、涵蓋巢狀結構、`claim_scope=1+1>2`／`NOT_PROVEN` 應拒。
  - trial 的頂層／`metrics`／`judge_provenance` 退役欄位或非法 `claim_scope` 應拒，且 trial_count 保持 0。
- 最小 additive 修補：
  - `src/aes/cee.py`：新增 `_validate_claim_scope`，拒絕歷史退役欄位 `synergy`，且任何 `claim_scope` 只允許 `DESCRIPTIVE_ONLY`；套用於 `_validate_preregistration` 與 `record_trial`。
  - 同步 `plugin-dist/aes/runtime/src/aes/cee.py` 鏡像。
  - 不改 `evaluate()` 輸出、不改 schema、不動 AMBP／profile／lock／release ZIP。
- 結果：
  - `tests/test_cee.py`：**33 passed**。
  - AES 全量：**160 passed, 1 skipped**（28.76s）。
  - `aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs`：**ok=true**，bundle r7 `210291a5…`、CKRS live binding `VERIFIED_READBACK`。
  - `scripts/e2e_demo.py`：**ok=true**（r7，CEE synthetic `DESCRIPTIVE_ONLY`，CKRS binding verified）；e2e 產生之歷史證據檔已還原，不覆寫既有 `evidence/vnext/e2e`。
- 範圍標示：此為 **AC-AES-63 的退役 claim 輸入硬化子切片**，不宣稱 AC-63 全部完成；AMBP 狀態維持 `PLANNED`，需另案 CR／完整 receipt 才能升格。

### 3.3 AES-CKRS：metadata drift 修正（T08 研究附帶）

- T06 發現 `VERSION.json` 的 `toolchain.blueprint_compiler` 仍為 `0.3.4`，與目前 PA plugin `0.3.5` 不一致。
- 候選分支僅修正 `VERSION.json` 為 `0.3.5`；未改 plugin-dist／plugin.json／ZIP／tag／AES lock。
- 驗證：AES doctor 仍讀回 CKRS plugin tree `dd09fa9781……`、version `0.5.1`、`VERIFIED_READBACK`；plugin tree 未變。
- CKRS 回歸：
  - 沙箱內全量：105 passed、1 failed；唯一失敗為 Windows junction fixture 無法在沙箱建立（環境權限限制）。
  - 同測試於沙箱外短 TEMP 單獨重跑：**1 passed**。
  - 沙箱外全量重跑：**106 passed in 147.91s**。

## 4. Fact packs

- `license-dependency-facts/FACTS-PACK.md` 與 `license-dependency-facts.json`：
  - AES／CKRS 維持 `LICENSE-PENDING`／All rights reserved；PA 維持 Private Product License v1（禁止第三方再散布）。
  - CKRS `defusedxml` 為實際 runtime import 但未列入 `dependencies.json`；`httpx` 宣告與實作不一致；無 lockfile。
  - 測試 fixture provenance、QMD 模型權重授權維持 `UNKNOWN`。
  - 不修改既有 LICENSE／NOTICE／release bytes。
- `TOOL-QUALIFICATION-FACTS.md`／`.tsv`：
  - `gh`、`actionlint`、`zizmor`、Scorecard、Promptfoo、Inspect AI、Docling、MarkItDown 目前未安裝／候選，無 Active grant，`auto_install=false`。
  - QMD `2.9.0 (aa247d0)` 為既有 CKRS wired scope `READY`、models 3/3；不重裝。

## 5. 邊界與未完成狀態

- 既有 release：AES `0.6.0`／`v0.6.0`；AES-CKRS `0.5.1`／`v0.5.1`；PA plugin `0.3.5`／`0.1.1` 均未改動。
- GitHub main／tags／release assets 未改；rulesets／branch protection 未改。
- `TEST_ENV_ONLY`、`host_authenticity_verified=false`、PA `PRODUCT_HOLD`／J5 pending、`DESCRIPTIVE_ONLY`、R2-P8 其他 runtime 仍 `PLANNED`；不冒充正式資格。
- Owner 裁定的非阻斷項目不再阻擋本輪工作，也不主動重複提醒。

## 6. 發布與 readback

- 推送目標：既有 `shw097-team/AES` repo 的獨立候選分支，不改 `main`／既有 tag／Release assets。
  - AES：`candidate/aes-fullstack-loop-2026-12-21`
  - AES-PA-ASES 對應分支：`aes-series/aes-pa-ases/candidate-aes-fullstack-loop-2026-12-21`
  - AES-CKRS 對應分支：`aes-series/aes-ckrs/candidate-aes-fullstack-loop-2026-12-21`
- 既有同名 `AES` repo 已含不可覆寫的 `v0.5.0`／`v0.6.0` release；因此不建立會衝突／破壞歷史的新同名 repo，而使用既有 repo 的可追溯候選分支推送。
- `DELIVERY-MANIFEST.json` 於所有受管檔案凍結後重建並驗證（341/341 files verified、無 missing／unlisted／mismatch／unsafe path／duplicate），最終 secret scan 0 findings，doctor ok（bundle r7、CKRS live binding `VERIFIED_READBACK`）。
- 遠端 readback 與 commit SHA 保存在工作區 `research/aes-ckrs-v06-fullstack-loop-2026-12-21/remote-readback.json`；不寫回已發布版本或歷史 evidence。

## 7. Fresh review 與修正

- T09 唯讀子代理審查：無 P0；1 個 P1（manifest／secret-scan hash 中間狀態不一致）、1 個 P2（PA 測試 `rc in (0,1)` 過寬）。
- 修正：最終 secret scan → manifest rebuild → verify 凍結順序；PA 測試改為 `assert rc == 0` 並重跑全量 675 passed。
- 詳見 `REVIEW.md`。

