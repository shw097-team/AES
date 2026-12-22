# HANDOFF — AES 全棧 v0.11.0 / AMBP 2026.12.22-r12（新 SESSION 移交）

## 0. 一句話狀態

AES `0.11.0` / AMBP `2026.12.22-r12` 的 r12 全量檢查、FSAR-R12-43/50/51 trust hardening、首頁文件重構與 GPT 升級包均已完成。**驗收與遠端交付的最終狀態一律以 repo `evidence/r12/` 的實際收據為準**：`AMBP/r12/FULL-SCOPE-ACCEPTANCE.json`、`evidence/r12/full-scope/fsar-review.json`、`acceptance-result.json`、`mission-acceptance-e2e.json`、`evidence/r12/RELEASE-RECEIPT.json`、`evidence/r12/remote-readback.json` 與 `research/aes-fullstack-r12-2026-12-22/delivery-evidence/remote-readback.json`。**不要改寫 r11 及更早的 tags／ZIP bytes／歷史 evidence。**

> 重要：本輪最後會以 fresh FSAR 對最終 snapshot 重審；FSAR 於 pre-FSAR snapshot 看到 `AMBP/r12/FULL-SCOPE-ACCEPTANCE.json = PENDING_FSAR_FINALIZATION` 是正常的中間狀態；ACCEPT 後由 Main finalize 寫入新的 `FULL_SCOPE_ACCEPTED` 與 E2E 收據，然後才交付。

## 1. 新 SESSION 先讀（順序）

1. `CLOSEOUT.md` → `README.md` → `AGENTS.md` → `AMBP/README.md` → `AMBP/GOAL.md` → `AMBP/MASTER-BLUEPRINT.md`
2. `AMBP/r12/SELF-CHECK-REPORT.md`、`AMBP/r12/DESTRUCTIVE-GAP-TESTS.json`、`AMBP/r12/TOOLCHAIN-COVERAGE.tsv`、`AMBP/r12/SBB-DECISIONS.json`
3. `evidence/r12/RELEASE-RECEIPT.json`、`evidence/r12/SELF-CHECK.json`、`evidence/r12/loop-audit.json`、`evidence/r12/install-probe.json`、`evidence/r12/full-scope/`（fsar-review、ledger、binding、raw、acceptance-result、mission-acceptance-e2e）、`evidence/r12/state.db`
4. `AMBP/full_scope/scope.json`、`AMBP/full_scope/oracle-lock.json`、`AMBP/full_scope_spec.json`
5. `AMBP/governance/CR-REGISTER.md`（`CR-AES-029`）、`AMBP/OWNER-AUTHORIZATION-2026-12-22-r14.md`
6. 外部 anchor：`C:\Projects\Agent_Workspace\AES_Workspace\trust-store\r12-anchor.json`（`root_mode` 由 build 時指定：FSAR 候選 snapshot 用 `snapshot`；repo finalize／測試用 `repo`；兩者不可混用）。
7. 工作區交付索引與記錄：`C:\Projects\Agent_Workspace\AES_Workspace\README.md`、`CLOSEOUT.md`、`HANDOFF.md`、`CLEANUP-MANIFEST-2026-12-22-r12.json`、`research\aes-fullstack-r12-2026-12-22\`（FINAL-DELIVERY-SUMMARY.md、STATUS-LATEST.md、delivery-evidence/）。

## 2. 現行版本與位置

- AES `0.11.0`（AMBP `2026.12.22-r12`）：tag `v0.11.0`、GitHub Release（4 assets）、CI `AES candidate validation`；狀態以 readback 收據為準。
- Plugin bindings：Blueprint Compiler `0.5.0`、FDE Stack `0.4.0`、CKRS `0.7.0`（product pin `0.6.0`）。
- 工具鏈 8/8 `QUALIFIED_ACTIVE_CONSUMED`（`core/toolchains/r12-toolchain.json`）。
- Release ZIP：`release/aes-0.11.0-plugin.zip`（83 files；392,118 bytes；SHA-256 `abf8318a1c7c5e1aac5017834f83d22b78d2ae82b86abbdacc3af292edd856ee`）。
- GPT 升級包：`gpt-upgrade-2026-12-22-v0110/aes-0.11.0-plugin.zip`（workspace 與 repo 同步；README＋SHA256SUMS＋整包 archive）。
- 本地 Codex 外掛 staged：`codex-local-plugins\aes-0.11.0`（extracted plugin `aes/`＋`.agents/plugins/marketplace.json`）。
- AMBP digest：bundle `532f425b870fd474fb3af29e3d22c66d1c5b4f029209f5f7bd2b59555366dc9c`；content `91ad99e4996aaa9e155807946c1030ebf719879b276cd9ef16f712a9f560541f`；scope `317968a9b75464b8b00bacb78306ed8616e56c6d64ad5e511de6eecc435b60bf`；oracle `a594d19381d4744ea5b38b4427a75c8d15784b24a941876e76508212e019d0e3`。
- 封裝：`plugin-dist/aes/` 與 zip 同步；`DELIVERY-MANIFEST.json` 重建並驗證；`evidence/r12/state.db` 為 trusted full-scope evidence SQLite。
- 歷史 r10/r11 artifacts 與 v0.5.0–v0.10.0 ZIP bytes 保留不改寫；`gpt-upgrade-2026-12-21-v090/` 僅為歷史 0.9.0 套件。

## 3. 開工驗證（唯讀；先確認目前狀態）

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "C:\Projects\Agent_Workspace\AES_Workspace\AES\src"
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
python -B -m aes version                      # 0.11.0 / 2026.12.22-r12
python -B -m aes loop audit --out evidence\r12\loop-audit.json   # STRUCTURAL_PASS_ONLY（需 trust-store anchor）
python -B -m pytest -o addopts='' -q -p no:cacheprovider        # exit 0；數字以執行結果為準（anchor 存在時）
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
git status --short ; git log --oneline -3
```

注意：
- GitHub Actions 的乾淨 clone 無 `trust-store\r12-anchor.json`，anchor-dependent 測試（loop audit／full-scope acceptance／anchor 相關）會 skip；這是預期的 CI 相容設計，CI 以 exit 0 為 gate。
- 不要把 `AES_TRUST_ANCHOR` 指向 repo 內或 snapshot 內；anchor 必須在 root 外。
- 在 pre-FSAR 階段 `AMBP/r12/FULL-SCOPE-ACCEPTANCE.json` 為 `PENDING_FSAR_FINALIZATION`，`evidence/r12/full-scope/fsar-review.json` 尚不存在，post-FSAR 測試會 skip；ACCEPT 後 finalize 會寫入 accepted 收據。

## 4. 如果要再做任何變更（重要流程；r12 契約）

**in-subject 檔變更**（`src/`、`tests/`、`scripts/`、`README.md`、`AGENTS.md`、`CLOSEOUT.md`、`HANDOFF.md`、`RELEASE-v0.11.0.md`、`AMBP/` 非排除檔、`core/` 非 pin 檔等）→ subject digest 改變，舊 acceptance 失效。必須完整重跑：

1. 編輯檔案；如涉 src/scripts/封裝：`python -B research\aes-fullstack-r12-2026-12-22\sync_r12.py`（更新 plugin-dist、zip、lock/profile）→ 更新 `core/release-pin.json` → `build_r12_prep.py` → `finalize_r12_evidence.py` → `render_r12_docs.py`（若只是 README/AGENTS 不要跑 render，以免覆蓋）。
2. 進入 pre-FSAR 狀態：備份／移除舊 `evidence/r12/full-scope/fsar-review*`、`acceptance-result.json`、`mission-acceptance-e2e.json`、`evidence/r12/remote-readback.json`；設定 `AMBP/r12/FULL-SCOPE-ACCEPTANCE.json = PENDING_FSAR_FINALIZATION`、`evidence/r12/SELF-CHECK.json` 清除舊 fsar digest、`evidence/r12/RELEASE-RECEIPT.json` full_scope_status=PENDING／remote_delivery_state=PENDING_AFTER_MISSION_ACCEPTANCE（避免 pre-FSAR 文件與 stale 收據漂移）。
3. `python -B scripts\full_scope_gate.py run --plan-revision 12 --maker-context-id main-aes-r12` → 全 22 cases PASS；記下新 subject_digest、ledger_digest。
4. 更新 `core/ledger-pin.json`（ledger_digest、raw_digest＝canonical_digest(sorted raw [{path,sha256}]））。
5. 重建 `DELIVERY-MANIFEST.json`（exclude：MANIFEST.json、REVIEW-BRIEF.json、snapshot-MANIFEST.json、evidence/r12/full-scope/snapshot-MANIFEST.json、prior-round1 fsar 兩檔；**若 pre-FSAR 舊 fsar-review 仍存在於 repo，需先移除或事後從 manifest rows 移除並重算 file_count/total_bytes**）→ `verify-manifest --run-dir .`
6. 建立 repo-mode anchor（用上一個 snapshot dir 的 manifest/brief pins）：`build_anchor_r12.py --snapshot <snap_prev> --root-mode repo`；跑 loop audit（寫 evidence\r12\loop-audit.json）；full pytest 輸出到 repo 外檔再 copy 到 `evidence\r12\pytest-aes.txt`（勿執行中直接 redirect 該檔；pre-FSAR 期望 274 passed, 3 skipped）；`python -B scripts\secret_scan.py --out evidence\r12\secret-scan.json`。
7. 重建 manifest；`build_snapshot_r12.py --round <N> --reviewer-context-id fsar-r12-round<N-1>`（新 snapshot 在 repo 外 `research\aes-fullstack-r12-2026-12-22\snapshot-r12-round<N>`）；`build_anchor_r12.py --snapshot <new_snap> --root-mode snapshot`（TCB=全部 src/aes/*.py+3 scripts；snapshot 模式必須三個 root harness 檔齊全）。
8. 派 fresh 獨立 subagent 做 FSAR（唯讀 snapshot；schema 見 `full_scope.py` require_review 區塊：kind `AES_FULL_SCOPE_REVIEW`、verdict `ACCEPT`/`FAIL`、full_scope true、independent_context true、isolation_mechanism `IMMUTABLE_SNAPSHOT_READ_ONLY_INSTRUCTIONS`、host_authenticity_verified false、claim_ceiling `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`、frozen_scope_digest／oracle_digest／candidate_digest＝build_digest／ledger_digest／plan_digest／plan_revision 12／snapshot_digest／covered_outcomes=OUT-REQ-AES-093..106／missing_outcomes []／unsupported_acceptances []／blocking_findings []／raw_ref `evidence/r12/full-scope/fsar-review-raw.md`／raw_sha256／review_digest）。要求 fresh context、reviewer_context_id ≠ maker、唯讀、temp copies 做攻擊測試。
9. ACCEPT 後：複製 raw md＋review json 到 `evidence/r12/full-scope/`；`build_anchor_r12.py --snapshot <new_snap> --root-mode repo --review-json evidence\r12\full-scope\fsar-review.json`；`finalize_acceptance_r12.py`（內含 `full_scope_gate finalize --state evidence/r12/state.db`、複製 acceptance-result → AMBP/r12/FULL-SCOPE-ACCEPTANCE.json、更新 SELF-CHECK/RELEASE-RECEIPT/SELF-CHECK-REPORT）；`scripts\e2e_mission_acceptance_r12.py`（ok true、mission_state ACCEPTED、idempotent reuse true；temp bundle 在 evidence/r12/full-scope 並 finally 刪除）。
10. 更新 `evidence/r12/secret-scan-post.json`（secret_scan 新檔，不覆寫 pinned 的 secret-scan.json）；重跑 loop audit；final pytest → repo 外檔→ copy 到 pytest-aes.txt（期望 275 passed, 2 skipped 或更新後真實數字）；重建 manifest＋verify。
11. 本地 commit；經 Owner 核准後 push main → 強制／建立 tag v0.11.0 → Release 更新／上傳 assets → 等 CI success → remote readback → 可加 follow-up readback commit（只動 evidence/manifest，不改 subject digest）；再 force-tag 到 follow-up main 並確認 CI。
12. 交付後同步：workspace README／CLOSEOUT／HANDOFF、CLEANUP-MANIFEST、GPT 升級包（`gpt-upgrade-*`）、codex-local-plugins staged folder（新版本）、readback。

## 5. 本輪證據、腳本與紀錄

- 研究／施工腳本與 PLAN：`research\aes-fullstack-r12-2026-12-22\`（`PLAN.md`、`PLAN-R12-43-RCA.md`、`rca-r12-43\`、`upgrade_r12.py`、`sync_r12.py`、`build_r12_prep.py`、`finalize_r12_evidence.py`、`finalize_acceptance_r12.py`、`build_snapshot_r12.py`、`build_anchor_r12.py`、`render_r12_docs.py`、`deliver_r12_final.py`、`push_r12.py`）。
- 每輪 FSAR 報告：`research\aes-fullstack-r12-2026-12-22\fsar-round*\`；最終 FSAR 報告與 repo `evidence\r12\full-scope\fsar-review*` 為權威收據。
- 快照：`research\aes-fullstack-r12-2026-12-22\snapshot-r12-round*\`（最終 accepted snapshot 保留；舊回合快照依 CLEANUP-MANIFEST 之生命週期處理）。
- 遠端交付證據：`research\aes-fullstack-r12-2026-12-22\delivery-evidence\remote-readback.json`、`release-assets-upload.json`、`SHA256SUMS.txt`。
- 破壞性缺漏／來源反向／回歸／漂移／覆蓋／防降級／可行性／Owner／衝突／阻斷／鏈路／殘留檢查：`AMBP/r12/DESTRUCTIVE-GAP-TESTS.json`、`AMBP/r12/SELF-CHECK-REPORT.md`、`evidence/r12/full-scope/`。

## 6. 尚未完成或後續接棒
- 本輪 FSAR 的 advisory findings 為非阻斷，見最終 `fsar-review.json.advisory_findings`（例如 repo-mode 不重驗被排除 evidence、`.git/` 內容不影響 snapshot digest、allowed-summary pin 為語法性檢查、本地獨立性為程序性、歷史 CR 範圍漂移）。
- 若未來要改任何 in-subject 檔（含 README／AGENTS），依第 4 節完整重跑 oracle→snapshot→FSAR→finalize→E2E，再 push／tag／Release；不要只改文件就宣稱 accepted。
- 不要把舊 snapshot 的 anchor／review 混用到新候選；repo-mode anchor（含 review pin）與 snapshot-mode anchor 由 `build_anchor_r12.py --root-mode` 明確生成。
