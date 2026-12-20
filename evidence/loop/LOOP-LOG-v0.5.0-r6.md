# AES v0.5.0 Engineering LOOP Log — AMBP 2026.12.20-r6

> 工程全棧 LOOP 上限 5 iterations（本輪授權 cap 3）；產品 L3 delivery rounds ≤3，兩者分層。所有結果 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；R2-P7-PG 與 R2-P8 仍 PLANNED。v0.1–v0.5 歷史 log 保留，不改寫。

## Iteration 1 — Runtime implementation audit and first full regression

- **execute**：依 AMBP v0.5.0/r5 的 R2-P0..R2-P7 施工，將 `control_ledger.py`、`host_adapter.py`、`plan_registry.py`、`orchestrator.py`、`delegation.py`、`effects_v2.py`、`research_adapter.py`、`paases_evidence.py`、CLI vNext 命令與 PA/CKRS candidate 接縫落盤；保留 v0.4 baseline 契約。
- **research**：整理 vNext 契約、狀態權威、grant/lease、worktree/native parallelism、effect/recovery、CKRS v0.5 handoff、PA assure/deliver evidence 的實作邊界；P7-PG/P8 不越權。
- **test**：完整 pytest 首跑 `140 passed, 1 skipped, 3 failed`；doctor live 顯示 CAB 基準與 candidate plugin tree 不同；E2E 直接讀 candidate sibling 造成 CKRS tree mismatch。
- **review**：確認失敗非 v0.4 runtime regression：缺 `evidence/vnext/e2e/e2e-summary.json`、缺本 LOOP log、AC-33 expected 仍寫 r5／16 turns；另發現 E2E live readback 應驗 frozen baseline tag，不應把 candidate plugin tree 當 baseline。
- **rca**：根因為 broad 文件替換造成 AMBP sources/status 不一致、acceptance 兩個 expected 未同步、以及 AES-CKRS candidate branch 改動 plugin tree 後 live readback 指到 candidate checkout；屬文件帳務與證據生成順序，不是核心 runtime 行為。
- **repair**：還原受汙染 docs/sources，重建 r6 metadata（17 turns／58 AC；AC-48..56 本地 PASS_TESTED、AC-57..58 PLANNED），同步 AC-01／AC-33 expected 與 non_goals；E2E 對 baseline tag `baseline-aes-ckrs-2ec7090` 做唯讀 git archive 驗證；以 PA-ASES Blueprint Compiler 重編 bundle。
- **regression**：待 Iteration 2 重跑完整 pytest／doctor／E2E／secret scan。
- **acceptance**：未最終驗收；R2-P7-PG／R2-P8 保持 PLANNED／OPEN。

## Iteration 2 — Rebuild, evidence generation, regression

- **execute**：重新編譯 AMBP bundle（`bundle_digest=5e9f8704882e1963626b710ecccc36f956026eaa292b97399471eb26ad5440cf`、`content_digest=b764e757c1a36746475fd546ba12528523e6b7452fae5e9ec7a950e1ea961c14`），同步 `core/AES.lock.json`；執行 `scripts/e2e_demo.py` 產生 `evidence/vnext/e2e/`（r6 summary、bundle verify、CKRS v0.5 binding、live baseline readback）。
- **review**：手動檢視不會以文件冒充 runtime；PA/CKRS candidate 只作 additive 接縫；host raw 證據只為 `LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`（`TEST_ENV_ONLY`）。
- **test**：重跑完整 pytest 與候選 PA/CKRS 測試；raw 寫入 `evidence/tests/pytest-v06.txt`，receipt 寫入 `evidence/tests/pytest-v06-receipt.json`。
- **research**：r2 方案與原始意圖僅作 provenance；規範全文仍內嵌 AMBP；external CKRS run 只作結構 binding。
- **rca**：如仍有失敗，按狀態漂移／bundle digest／缺失證據三類定位，不以改 expected 偷渡。
- **repair**：只修補本輪 docs/metadata/evidence 與必要 runtime；歷史證據不改寫。
- **regression**：覆核 legacy v0.4 suite、vNext runtime tests、PA candidate strict gate、CKRS candidate handoff。
- **acceptance**：待 fresh-context review 與 final manifest/readback／clean clone。

## Iteration 3 — Fresh review / RCA / repair / regression / acceptance

- **review**：fresh-context 唯讀 code reviewer（Godel）與 docs reviewer（Franklin）審查 r6 變更；初始回報 code lane 2 個 P0（caller raw 可升 HOST_RAW_VERIFIED_LOCAL；effects_v2 未驗 grant/lease）及多項 P1（plan payload rehash、activation policy、stale activation、stop/terminal transitions、active children cap、reviewer raw_digest、fixture 過度宣稱），docs lane 回報狀態矛盾／stale trace matrix／missing evidence。
- **rca**：根因是 local raw 僅以檔案存在判定而無信任根、effects_v2 未接上 grant/lease fence、activate/stop 規則分散、文件廣域替換殘留與 acceptance 文案把 local structural fixture 說成真 host/native 證據。
- **repair**：host_adapter 加 `AES_HOST_RAW_ROOT` pinned-root 與 verify 重解析 metadata；effects_v2 加 active grant/lease/scope/fencing/activation/cross-mission 檢查；orchestrator 加 plan 重驗、single-lane/M3/CKRS policy、active children cap、stale activation 取代、terminal/stop 防護、raw payload 全文比對、reviewer raw_digest 必填、ACCEPTED mission state；research_adapter pin baseline/candidate CKRS tree；同步 sources DAG 實際 test paths、AC-37/48..56 誠實 local structural 文案、blueprint/spec/design/master/qualification/CR 狀態；新增 `tests/conftest.py` 設定測試用 pinned root。
- **test**：回歸 `143 passed, 1 skipped`；raw/receipt 寫入 `evidence/tests/pytest-v06.txt` 與 `pytest-v06-receipt.json`；E2E 以最終 bundle 重跑。
- **research**：殘餘限制明示：local raw root 非 OS attestation；native/PA evidence 屬 local structural fixtures；R2-P7-PG／R2-P8 仍 PLANNED/OPEN。
- **regression**：重跑 v0.4 baseline、vNext runtime／CLI／parallel／research／PA candidate 測試全綠；delivery wheel/install/restore drill 已完成並存 `evidence/vnext/delivery`。
- **acceptance**：本輪最大本地結構驗收通過（TEST_ENV_ONLY）；fresh review 初始 findings 已修補主要 P0/P1，殘餘 P1 結構性限制已明示；不作 host attestation、正式 qualification 或 release 宣稱。
