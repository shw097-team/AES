# AES Full-Stack LOOP Log（2026-12-19，上限 5 次迭代）

> 本日誌只記實際執行；每輪皆走 Execute → Review/Test → Research → RCA → Repair → Regression → Acceptance。未執行或未達者明列 partial／HOLD，不補寫。所有證據在 `evidence/`。
> 範圍：AES v0.1.0 / AMBP 2026.12.19-r1；PA-ASES_Workspace、CKRS_Workspace 全程唯讀；AES 交付僅 first usable candidate，非 formal release。

## Iteration 1 — 首次建構與真測試（完成，partial → repaired）

- **Execute**：閱讀 `AES_Workspace/source` 藍圖、前輪研究報告、lane-3 design；建立 staging repo；撰寫 `AMBP/sources.json`（mission AES / 12 REQ / T01–T12 DAG / acceptance cases）、`core/`（profile、JSON schema、policies）、`src/aes/`（orchestration、round_guard、ckrs_bridge、paases_bridge、evidence、cli）；呼叫外部唯讀 PA-ASES Blueprint Compiler 產生 `AMBP/bundle`（bundle_digest 初始 `320464046283f7d5…`，6 成員）；撰寫 `tests/` 初始測試。
- **Review / Test**：`PYTHONPATH=src python -B -m pytest -q -p no:cacheprovider` → 64 tests collected、**2 failed / 62 passed**：
  - `tests/test_ckrs_bridge.py::test_bind_rejects_tampered_lane_and_activation`：`FileNotFoundError`（測試 helper `make_run(tmp_path/"second")` 的 `run.mkdir()` 未建 parent）。
  - `tests/test_orchestration.py::test_probe_host_native_plan_and_blocked`：`assert r["ok"] is True` 失敗（測試 fixture 用 `send_input` 而 probe 依實際 host 命名規則需 `send` + `agent|multi_agent`，故正確回報 send 缺失）。
- **Research**：重讀 CKRS 0.6.1 `orchestration.py` 的 tool-group 命名規則與 PA-ASES `compiler.py`/`bundle.py` 的 digest/成員驗證契約，確認兩者實作語意；本機 host probe 確認 `goal/spawn/send/wait/close` 可用、`plan_available=false`。
- **RCA**：兩個失敗皆為測試 fixture 缺陷（路徑 parent 未建；工具名不符實際 multi-agent 命名），非產品契約缺陷。真正契約（probe 標 `BLOCKED`/portable fallback；bundle digest 驗證）行為正確。
- **Repair**：`make_run` 改 `run.mkdir(parents=True)`；native-plan fixture 改用 `multi_agent_v1__send_input`、`wait_agent`、`close_agent` 等實際命名。
- **Regression**：重跑 pytest → **64 passed / 0 failed**；`scripts/e2e_demo.py` 真 CLI 執行成功（host-probe、plan validate、round/strategy/effect demo、CKRS binding、CEE synthetic demo、AMBP bundle verify）。
- **Acceptance**：Iteration 1 修補後通過 64 tests；待後續 fresh review、AMBP 文件對齊、LOOP log、secret scan、manifest 與 push。狀態：`PASS_TESTED (iteration 1 scope)`。

## Iteration 2 — 文件—實作漂移、activation gap 與 bundle 重建（完成，partial → repaired）

- **Execute**：並行 lane 完成 AMBP 藍圖（01–04）、OpenSpec `build-aes`、CR register；Main 讀回並與 `src/aes`、`tests/` 逐項交叉比對；套用 Owner 追加「Reuse-first / 最小自建」原則。
- **Review / Test**：人工交叉比對 + 測試收集發現多個真實漂移／缺口：
  1. **P0** 文件（03/04/design/tasks）描述 `validate_activation`（M1–M4 需 GoalCard/ExecPlan/HostReceipt、portable fallback 限制）但 `orchestration.py` 尚未實作，屬計畫與實作不一致。
  2. **P0** REQ 編號在 02-domain-requirements 與 OpenSpec/04 之間不一致（001–012 主題位移）；acceptance case 數量 18 vs 22 不一致；多處測試 node 名稱/錯誤碼（`ROUND_LIMIT_EXHAUSTED`、`STRATEGY_CAP_EXCEEDED`、`EFFECT_UNKNOWN_RECONCILE_REQUIRED`、`test_effects.py` 等）與實際實作/測試不符。
  3. **P1** 缺 profile/schema/治理、OpenSpec/bundle traceability、E2E evidence 的專屬測試；LOOP log 尚未存在。
  4. **P1** 並行子代理曾改寫部分文件造成版本競態，需以 Main 為唯一 canonical writer 重新對齊。
- **Research**：對照前輪 lane-3 設計、當前 `spec.md`/`04`/測試節點與 `src/aes` 實際錯誤碼；確認本機 host 無 native Plan（`plan_available=false`），portable ExecPlan 為合法 fallback。
- **RCA**：獨立 lane 各自起草而無單一 canonical requirement map；驗證章節以「計畫節點」而非實際測試 node 命名；`validate_activation` 僅在設計中、未落代碼；測試覆蓋未含新契約。
- **Repair**：
  - 在 `src/aes/orchestration.py` 實作 `validate_activation`（M0–M4、Goal/Plan/Host receipt 要求、portable strict claim 標記、`ACTIVATION_REQUIRED`/`BLOCKED_HOST_CAPABILITY`）並加 3 組 tests。
  - 新增 `tests/test_profile_contract.py`（profile 值、schema 9 `$defs`、治理/唯讀/stdlib-only）、`tests/test_evidence_acceptance.py`（E2E/binding/synthetic label、LOOP≤5）；擴充 round/effect/strategy、manifest/OpenSpec traceability 測試；全套變 **77 tests**。
  - 以 OpenSpec/04 的 canonical mapping 重寫 02 §4 REQ 001–012 並對齊 `AMBP/sources.json`、`AMBP/blueprint/02`、`04`、`acceptance/cases.tsv`（18 cases AC-AES-01..18，實際 node 與 `PASS_TESTED` 狀態；AC-AES-18 暫 `HOLD` 至 push readback）、OpenSpec 文件錯誤碼/測試檔名；`tasks.md` 依證據勾選。
  - 重建 AMBP bundle（PA-ASES compile，bundle_digest → `211287ecc55b…`，6 成員），`aes doctor` 與 `verify_bundle` 通過；重跑 `scripts/e2e_demo.py` 更新 `evidence/e2e/`（真 CKRS 0.6.1 COMPLETED run binding、portable fallback、round3 EXHAUSTED、fourth begin TERMINAL_STATE、CEE synthetic 標示）。
  - 新增 `docs/REUSE-DECISIONS.md`（重用 vs 最小自建 vs 不採用）並更新 README/MASTER-BLUEPRINT（Reuse-first §8）；新增 `scripts/secret_scan.py`。
- **Regression**：pytest → **72 passed / 1 failed**；唯一失敗為 `tests/test_evidence_acceptance.py::test_loop_log_bounded_and_complete_stages`（LOOP-LOG 尚未寫入）；e2e 重跑成功；bundle/e2e digest 一致。
- **Acceptance**：所有功能/契約測試通過；剩餘僅本 LOOP log、fresh reviewer、secret scan、final tests raw、manifest 與 push readback（移交 Iteration 3）。狀態：`PASS_TESTED (72/73; 1 待本檔)`。

## Iteration 3 — Fresh Review #1 FAIL → 根因修補與回歸（完成；F1/F2 待終態證據封存）

- **Execute**：fresh-context reviewer 子代理對 staging snapshot 進行唯讀審計並寫出 `evidence/review/fresh-review-1.md`。裁決 **FAIL**（first usable candidate，非 formal release）：7 項 finding（F1 P0；F2–F6 P1；F7 P2）。Main 逐項核實，不把 review 當形式簽核。
- **Review / Test**：核查 reviewer 的實際命令與快照：其 pytest 當時 72/73（LOOP log 尚未生成）；並確認：
  - **F1（P0）**：T11/T12 已勾 `[x]`、AC-14/16/17 標 `PASS_TESTED` 但當時缺 fresh review（其後才生成）、manifest、push readback 與 LOOP-REPORT；屬時序/證據真實性問題，需在所有 artifact 就緒或標 HOLD 後才可勾選。
  - **F2（P1）**：stored receipt 只覆蓋舊 64 tests；需以最終 77 tests 重跑重存。
  - **F3（P1，真缺陷）**：`effect_begin` 未檢 `mission_id`，m2 可重用 m1 的 `effect_id`；其他 effect 操作未帶 mission scope。
  - **F4（P1，真缺陷）**：`effect_complete` 之 `attempt_id` 可省略（`None`），略過 stale-attempt 檢核。
  - **F5（P1，真缺陷）**：`validate_lanes(ckrs_full=True)` 未強制 `read_only=true`（原條件分支為空操作）。
  - **F6（P1，真缺陷）**：`ckrs_bridge` 只比自報 hash，未驗 `host-activation.json`/`host-completion.json` 的 `receipt_ref` 檔存在與 SHA，且 `brief_sha_matches_card` 對 `None` 過寬。
  - **F7（P2，契約落差）**：CEE 實作為 percentile bootstrap，spec 卻寫 bias-corrected bootstrap。
- **Research**：對照 CKRS 0.6.1 gate 實作（host-activation/host-completion `receipt_ref`/`receipt_sha256`）與本 run 複本；確認原 `host-receipt-activation.json`/`host-receipt-completion.json` 在外部 run 目錄真實存在且 hash 相符；確認 CEE 確定性 seed bootstrap 行為。
- **RCA**（真缺陷根因）：
  - F3/F4：effects 表以 `effect_id` 全域主鍵，API 未把 mission/attempt 當必要所有權輸入。
  - F5：lane read_only 只做文件聲明，驗證器漏負向約束。
  - F6：bridge 只信 receipt 內互相對照欄位，未把 ref 檔案本身納入 provenance 鏈。
  - F7：規格沿用了前輪設計字眼（bias-corrected），實作選了較簡單的 percentile；未同步合約。
  - F1/F2：並行建置期間過早更新狀態/勾選，證據封存順序錯誤（應最後才封存 manifest/勾選）。
- **Repair**：
  - F3：`effect_begin` 檢查既有 row 的 `mission_id`，不符→`EFFECT_MISSION_MISMATCH`；`effect_complete/unknown/reconcile/status` 加 optional `mission_id`（CLI `--mission`）並驗證；加負測（m1/m2 共用 effect 被拒）。
  - F4：`effect_complete` 強制非空 `attempt_id`（Python API 與 CLI `--attempt-id` required），缺→`ATTEMPT_REQUIRED`；加負測。
  - F5：`ckrs_full=True` 時 `read_only is not True` → `LANES_READ_ONLY`；加負測。
  - F6：`ckrs_bridge` 驗證 `receipt_ref` 檔在 run dir 內存在且 sha256 等於 gate/activation/completion 記錄，`brief_sha256` 必須顯式等於 brief hash；把 `host-receipt-activation.json`/`host-receipt-completion.json` 複本加入 `evidence/external/ckrs-run-2026-12-19/`；加負測（缺 ref 檔、tamper completion ref、card 缺 brief_sha256）；重跑 E2E → `activation_receipt_ref_verified=true`、`completion_receipt_ref_verified=true`。
  - F7：spec 改為 **percentile paired bootstrap CI（seed 固定）**；`test_cee.py` 加 deterministic percentile bootstrap 測試（constant interaction → CI [1.0,1.0]）。
  - F1/F2：文件計數更新為 8 模組 / 77 tests；`tasks.md` T11/T12 暫退回 `[ ]` 待 review 2 / push；AC-18 維持 `HOLD`；重建 AMBP bundle（PA-ASES compile，bundle_digest `5eee036e7efd919cdd0483642f4ad9a0ae7cee881372f3227c21eb7324491911`，6 成員）；再跑 e2e、secret scan（0 findings）、doctor（exit0）。
- **Regression**：`python -B -m pytest -q -p no:cacheprovider --junitxml=...` → **77 tests collected, 77 passed, 0 failed, 0 errors, 0 skipped**（`evidence/tests/pytest-receipt.json`，session time 約 7.0s）；E2E `ok=true`；doctor `ok=true`；secret scan `ok=true`。
- **Acceptance**：F3–F7 已修並有負測／文件對齊；F1/F2 待終態封存（fresh review 2、manifest、push readback、LOOP-REPORT、最終重跑）→ 移交 Iteration 4。狀態：`73→77 tests passing；review #1 findings 5/7 closed + 2 process pending`。

## Iteration 4 — Fresh Review #2 FAIL（N1：push commit ≠ reviewed tree）→ commit/push、clean clone 發現 CRLF → `.gitattributes` 修補

- **Execute**：收到 fresh-context Reviewer #2 報告（`evidence/review/fresh-review-2.md`）：**FAIL**；F3–F7 全數 closed、local 77 passed／doctor ok、manifest 93 files verify ok；唯一 P1 `N1`：pushed commit `8684c3f` 不是 reviewed tree（`.git`-skip 修正、測試、manifest、push-readback 未 commit）；另 P2 文件殘留（EVIDENCE-MAP 6→8 tests、AC-18 待更新、secret scan 覆蓋數）。
- **Review / Test**：reproduce N1：`git status` 確認 working tree 有未 commit 變更；pushed commit 的 manifest 110 檔含 `.git/*`，clean archive 驗證失敗（18 missing）。先 commit B（`76b0d91`）並 push，重整 manifest 為 94 files，再以遠端 clean clone 驗證。
- **Research**：clean clone B（Windows 預設 `core.autocrlf=true`）中 `verify-manifest` 全部文字檔 hash mismatch、doctor false、pytest bundle tests 失敗；原因是 checkout 自動 LF→CRLF 改 bytes。Need byte-exact cross-platform checkout。
- **RCA**：N1＝修補晚於 push 的交付順序錯誤（working tree 有修補未 commit/push）；clean clone 失敗＝repo 無 `.gitattributes` 鎖行尾，Windows autocrlf 造成 blob checkout bytes 漂移（manifest/bundle digest 建立在原始 bytes 上）。
- **Repair**：commit B push 後加 `.gitattributes`（`* -text`：停用所有行尾轉換，checkout 保持 blob bytes）；加入 fresh-review-2 至 `evidence/review/`；修正 P2 文件（EVIDENCE-MAP ckrs bridge 8 tests）；重建 manifest（commit C，含本輪）。clean clone 與 readback 結果於 Iteration 5 封存（commit C 之後）。
- **Regression**：target repo 重跑 pytest → 77 passed/0 failed；E2E ok；doctor ok；secret scan 0；manifest verify（working tree）94 files OK（C 前重建為新檔數）。clean clone C 結果見 Iteration 5。
- **Acceptance**：F3–F7 closed；N1 的 commit/push 已修（C），clean clone bytes 修補 .gitattributes 待 Iteration 5 clean clone 驗證後把 T11/T12、AC-18 勾選/更新。狀態：`代碼/文件已封存，clean-clone 最終驗收 pending`。

## Iteration 5 — 最終封存（clean clone 逐 byte 驗證、AC-18 與 T11/T12 收尾）

- **Execute**：push commit C（`8463f095e8fbe75eea23624f7e1f94bbef88e16f`，tree `892001462f48d4b928fa088363a9c401e11e5944`）至 `shw097-team/AES`；由 GitHub API 與 `git ls-remote` 讀回 SHA/tree 一致。
- **Review / Test**：在 **Windows 預設 `core.autocrlf=true`** 的全新遠端 clone（clean-clone-C）執行：`aes verify-manifest` → `ok=true`, **95/95 files**, missing/unlisted/hash/bytes/unsafe 皆空；`aes doctor` → `ok=true`；`pytest -q` → **77 passed, exit 0**（dot 輸出 77 dots）。證明 `.gitattributes * -text` 修補有效、推送的 commit 與 reviewed tree byte 一致。
- **Research**：確認 N1（review #2 FAIL）唯一 P1 已由 commit B/C 與 clean-clone 取代；F3–F7 closed 由 review #2 確認；F1/F2 的終態證據現在齊全（fresh reviews、LOOP-REPORT、95-file manifest、push readback、clean-clone verify）。
- **RCA**：先前 clean clone B 失敗根因是 Windows autocrlf 將文字檔 LF→CRLF 改 bytes；`.gitattributes * -text` 鎖定 byte-exact checkout 後解決；不是內容語意錯誤。
- **Repair**：final commit 收錄 `evidence/delivery/readback-C.json`、`evidence/delivery/clean-clone-verify-C.json`；`AMBP/acceptance/cases.tsv` AC-AES-18 更新 `PASS_TESTED`；`tasks.md` T11/T12 依真證據勾選；04 移除 stale AC-18 待更新文字；重建 manifest 並驗證。
- **Regression**：target working tree pytest 77 passed；manifest 驗證通過；secret scan 0；doctor ok；clean clone C 通過（上列）。
- **Acceptance**：AES v0.1.0 first usable candidate 封存：AMBP 2026.12.19-r1、bundle_digest `5eee036e…`、77 tests、95-file manifest、commit C remote 一致；保留 `1+1>2 NOT_PROVEN`、native-plan E2E `LIMITED/NOT_PROVEN`、CKRS structural `TEST_ENV_ONLY`、PA-ASES `PRODUCT_HOLD`/J5 pending、CKRS license PENDING、AES LICENSE-PENDING、非 formal release。迭代數 = 5（已達 Owner 上限；不再新增 iteration）。