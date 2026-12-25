# FROZEN EVIDENCE BUNDLE — AES split-LF fix round 10 (fresh independent FSAR pre-finalization review)
The nested Codex runtime cannot execute shell tools; this bundle is complete for review. Do not call tools.
## Facts
```json
{
  "aes_zip": {
    "path": "AES/release/aes-1.0.0-loop1-20261224-plugin.zip",
    "sha256": "3c8f7f033071a0051f7b1e42c47c9276ce82bb3f98cd25d1d73e7ad32af89a92",
    "bytes": 839427
  },
  "subject_digest": "ae4665ae6dc6e17ef2d6e47dfd0fffd86bdcb5fd8affb3e5257ae236b9e332fe",
  "subject_files": 339,
  "plan_digest": "4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1",
  "scope_digest": "d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759",
  "oracle_digest": "5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9"
}
```

## git status --short
```
 M AGENTS.md
 M AMBP/r14/FULL-SCOPE-ACCEPTANCE.json
 M CLOSEOUT.md
 M DELIVERY-MANIFEST.json
 M HANDOFF.md
 M README.md
 M RELEASE-v1.0.0.md
 M core/AES.lock.json
 M core/ledger-pin.json
 M core/release-pin.json
 M evidence/r14/full-scope/acceptance-result.json
 M evidence/r14/full-scope/binding.json
 M evidence/r14/full-scope/fsar-review-raw.md
 M evidence/r14/full-scope/fsar-review.json
 M evidence/r14/full-scope/ledger.json
 M evidence/r14/full-scope/mission-acceptance-e2e.json
 M evidence/r14/full-scope/raw/AC-AES-178.json
 M evidence/r14/full-scope/raw/AC-AES-179.json
 M evidence/r14/full-scope/raw/AC-AES-180.json
 M evidence/r14/full-scope/raw/AC-AES-181.json
 M evidence/r14/full-scope/raw/AC-AES-182.json
 M evidence/r14/full-scope/raw/AC-AES-183.json
 M evidence/r14/full-scope/raw/AC-AES-184.json
 M evidence/r14/full-scope/raw/AC-AES-185.json
 M evidence/r14/full-scope/raw/AC-AES-186.json
 M evidence/r14/full-scope/raw/AC-AES-187.json
 M evidence/r14/full-scope/raw/AC-AES-188.json
 M evidence/r14/full-scope/raw/AC-AES-189.json
 M evidence/r14/full-scope/raw/AC-AES-190.json
 M evidence/r14/full-scope/raw/AC-AES-191.json
 M evidence/r14/full-scope/raw/AC-AES-192.json
 M evidence/r14/full-scope/raw/AC-AES-193.json
 M evidence/r14/full-scope/raw/AC-AES-194.json
 M evidence/r14/full-scope/raw/AC-AES-195.json
 M evidence/r14/full-scope/raw/AC-AES-196.json
 M evidence/r14/full-scope/raw/AC-AES-197.json
 M evidence/r14/full-scope/raw/AC-AES-198.json
 M evidence/r14/full-scope/raw/AC-AES-199.json
 M evidence/r14/full-scope/raw/AC-AES-200.json
 M evidence/r14/full-scope/raw/AC-AES-201.json
 M evidence/r14/full-scope/raw/AC-AES-202.json
 M evidence/r14/full-scope/raw/AC-AES-203.json
 M evidence/r14/full-scope/raw/AC-AES-204.json
 M evidence/r14/full-scope/raw/AC-AES-205.json
 M evidence/r14/full-scope/raw/AC-AES-206.json
 M evidence/r14/full-scope/raw/AC-AES-207.json
 M evidence/r14/full-scope/raw/AC-AES-208.json
 M evidence/r14/full-scope/raw/AC-AES-209.json
 M evidence/r14/full-scope/raw/AC-AES-210.json
 M evidence/r14/full-scope/raw/AC-AES-211.json
 M evidence/r14/full-scope/raw/AC-AES-212.json
 M evidence/r14/full-scope/raw/AC-AES-213.json
 M evidence/r14/full-scope/raw/AC-AES-214.json
 M evidence/r14/full-scope/raw/AC-AES-215.json
 M evidence/r14/full-scope/raw/AC-AES-216.json
 M evidence/r14/full-scope/raw/AC-AES-217.json
 M evidence/r14/full-scope/raw/AC-AES-218.json
 M evidence/r14/full-scope/raw/AC-AES-219.json
 M evidence/r14/full-scope/raw/AC-AES-220.json
 M evidence/r14/full-scope/raw/AC-AES-221.json
 M evidence/r14/full-scope/raw/AC-AES-222.json
 M evidence/r14/full-scope/raw/AC-AES-223.json
 M evidence/r14/full-scope/raw/AC-AES-224.json
 M evidence/r14/full-scope/raw/AC-AES-225.json
 M evidence/r14/full-scope/raw/AC-AES-226.json
 M evidence/r14/full-scope/raw/AC-AES-227.json
 M evidence/r14/full-scope/raw/AC-AES-228.json
 M evidence/r14/full-scope/run-summary.json
 M evidence/r14/full-scope/snapshot-MANIFEST.json
 M evidence/r14/full-scope/state.db
 M evidence/v1/audits/blocker-linkage.json
 M evidence/v1/audits/destructive-gap-tests.json
 M evidence/v1/audits/drift.json
 M evidence/v1/audits/feasibility.json
 M evidence/v1/audits/governance-weight.json
 M evidence/v1/audits/integration-regression.json
 M evidence/v1/audits/internal-conflict.json
 M evidence/v1/audits/native-e2e-autonomy.json
 M evidence/v1/audits/requirements-coverage.json
 M evidence/v1/audits/single-owner.json
 M evidence/v1/audits/source-reverse.json
 M evidence/v1/audits/summary.json
 M evidence/v1/audits/tool-coverage-anti-degradation.json
 M evidence/v1/audits/unattended-resume.json
 M evidence/v1/checker-negative-tests.json
 M evidence/v1/delivery/install-probe.json
 M evidence/v1/delivery/install-root-loop1/installed.lkg/install-receipt.json
 M evidence/v1/delivery/install-root-loop1/installed/aes/README.md
 M evidence/v1/delivery/install-root-loop1/installed/aes/runtime/core/AES.lock.json
 M evidence/v1/delivery/install-root-loop1/installed/aes/runtime/src/aes/binding_v1.py
 M evidence/v1/delivery/install-root-loop1/installed/aes/runtime/src/aes/trust_anchors.py
 M evidence/v1/delivery/install-root-loop1/installed/install-receipt.json
 M evidence/v1/delivery/install-root-loop1/rollback-receipt.json
 M evidence/v1/delivery/install-root-loop1/rolled-back/aes/README.md
 M evidence/v1/delivery/install-root-loop1/rolled-back/aes/runtime/core/AES.lock.json
 M evidence/v1/delivery/install-root-loop1/rolled-back/aes/runtime/src/aes/binding_v1.py
 M evidence/v1/delivery/install-root-loop1/rolled-back/aes/runtime/src/aes/trust_anchors.py
 M evidence/v1/delivery/install-root-loop1/rolled-back/install-receipt.json
 M evidence/v1/delivery/manifest-verify.json
 M evidence/v1/delivery/rollback-receipt.json
 M evidence/v1/process/scripts/build_anchor_v1.py
 M evidence/v1/review/fsar-raw.md
 M evidence/v1/review/review.json
 M evidence/v1/review/reviewer-output.json
 M evidence/v1/security/secret-scan.json
 M gpt-upgrade-2026-12-24-v100-loop1/SHA256SUMS.txt
 M gpt-upgrade-2026-12-24-v100-loop1/aes-1.0.0-loop1-20261224-plugin.zip
 M plugin-dist/aes/README.md
 M plugin-dist/aes/runtime/core/AES.lock.json
 M plugin-dist/aes/runtime/src/aes/binding_v1.py
 M plugin-dist/aes/runtime/src/aes/trust_anchors.py
 M release/aes-1.0.0-loop1-20261224-plugin.zip
 M src/aes/binding_v1.py
 M src/aes/trust_anchors.py
 M tests/test_binding_ckrs_archive_pin.py
?? tests/test_anchor_shipped_bytes_lf.py

```

## In-subject git diff
```diff
diff --git a/AGENTS.md b/AGENTS.md
index 0708f6b..6b6ac7e 100644
--- a/AGENTS.md
+++ b/AGENTS.md
@@ -5,7 +5,7 @@
 ## 1. 狀態
 | 項目 | 值 |
 |---|---|
-| Product | AES `1.0.0`；AMBP `2026.12.23-r14`；build `loop1-20261224` |
+| Product | AES `1.0.0`；AMBP `2026.12.23-r14`；build `loop1-20261224`；split-LF additive tag `v1.0.0-loop1-20261224-r2` |
 | Runtime | `V100_FULLSTACK_R14_IMPLEMENTED_LOCAL_TESTED`；release status 以 lock／release-pin／readback 收據為準 |
 | Scope | 130 REQ / 208 DAG / 228 AC / 78 named workstreams + 11 gates / 229 tools / 30 ADR / 20 CR / 89 workstream-evidence rows |
 | Bundle | `4e0ae29859211e2defa45867e18bfd9ad203f78dac995849845e756d6dfbac9b`（content `97ba39a8…`） |
@@ -14,6 +14,8 @@
 | Evidence / FSAR | `TEST_ENV_ONLY`；`host_authenticity_verified=false`；FSAR `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`；唯一有效 review 以 current subject 的 `evidence/v1/review/review.json` 為準 |
 | 主用本地展開 | `codex-local-plugins/current-v100-20261224/`、`codex-local-plugins/fullstack-v100/`；舊版資料夾僅 LKG |
 
+Split-workspace LF 修補：`binding_v1` 同時 pin CKRS 原始 CRLF 與官方 LF manifest/tree 雙變體；`trust_anchors` 的 TCB 與 plugin-dist tree pins 由出貨 ZIP bytes 重算並支援 exact LF whole-tree 變體。官方 ZIP 於非作者 split workspace 的 doctor/loop 必須 ok；混合／未知樹與竄改必 FAIL_CLOSED。回歸測試為 `tests/test_binding_ckrs_archive_pin.py`、`tests/test_anchor_shipped_bytes_lf.py`。
+
 ## 2. 不可違反
 1. 單一 Owner／Main 唯一 canonical state writer；子代理只在互斥 write scope 或唯讀 lane 工作。
 2. 無第四 runtime／plugin／scheduler／daemon／第二 planner／第二 Goal-Plan ledger。
@@ -35,7 +37,9 @@
 - `tests/` 與 `v1/tests/`：legacy 回歸、v1 正反 exact nodes（含狀態機、ownership、archive pin、DAG scope audit）。
 - `plugin-dist/aes/`、`release/aes-1.0.0-loop1-20261224-plugin.zip`、`gpt-upgrade-2026-12-24-v100-loop1/`：loop1 封裝。
 - `evidence/v1/`、`evidence/r14/full-scope/`、`evidence/loop1-2026-12-24/process/`：current 證據與本輪過程。
+- `evidence/loop1-lf-fix-2026-12-24/process/`：split-workspace LF／出貨 bytes anchor 修補完整過程與實測證據。
 - workspace `research/aes-fullstack-1.0.0-operational-loop-2026-12-24/`：本次 LOOP 完整工作副本（含 reviewer-round1..4 歷史）。
+- workspace `research/aes-fullstack-1.0.0-split-lf-loop-2026-12-24/`：split-LF 修補工作副本與最終 reviewer lane。
 
 ## 4. 快速命令
 ```powershell
@@ -60,6 +64,7 @@ python -B -m pytest -q -p no:cacheprovider --basetemp="$ws\tmp\pt_check" v1/test
 6. **任何 in-subject 變更**（含 README/AGENTS/code/tests/AMBP）必須重算 subject digest，重建 snapshot、fresh independent FSAR review、sealed full-scope ledger／binding／ledger-pin、final gate、acceptance、Mission E2E、DELIVERY-MANIFEST、anchor；未完成不得宣稱 current。
 7. push 前確認 secret scan 0、manifest verified、loop status ok；使用憑證只留在記憶體／暫存 helper，不改 ruleset；push 後寫 remote-readback 並重建 anchor（anchor pin readback），再 commit/push readback。
 8. 本地主用資料夾與 GPT upgrade ZIP 只能從已驗收 ZIP 展開；舊版留在 LKG，候選/暫存不得混入主用。
+9. Split-LF 修補後重建 release/evidence/anchor 時，anchor 的 TCB 與 plugin-dist raw/LF pins 必須由出貨 ZIP bytes 計算，不得改回作者本地樹指紋；歷史 `v1.0.0-loop1-20261224` tag/Release assets 保留，修補以 additive `v1.0.0-loop1-20261224-r2` 發布。
 
 ## 6. 常見失敗與處置
 | 症狀 | 先查 | 處置 |
diff --git a/CLOSEOUT.md b/CLOSEOUT.md
index 39d8e36..afb3350 100644
--- a/CLOSEOUT.md
+++ b/CLOSEOUT.md
@@ -6,4 +6,5 @@
 - 治理收斂：AMBP `sources.json` verification 可執行化、root/r14 mirror 同步、CR closure 指 child canonical 證據、v1 write scope 收窄、`WORKSTREAMS-EVIDENCE.tsv` 89 rows、`OWNERSHIP-ENFORCEMENT.json`。
 - 驗收收據：51 v1 exact nodes、legacy 回歸、13 類審計、checker negative、fresh independent review、FSAR、Mission E2E、toolchain 8/8、install/readback/LKG rollback、secret scan 0、manifest verify；有效範圍以 current digest 的 `evidence/v1/` 與 `evidence/r14/full-scope/` 收據為準。
 - 交付：`release/aes-1.0.0-loop1-20261224-plugin.zip`、`gpt-upgrade-2026-12-24-v100-loop1/`、`core/release-pin.json`、workspace `research/aes-fullstack-1.0.0-operational-loop-2026-12-24/`；remote readback 於 `evidence/v1/delivery/remote-readback.json`。
+- Split-LF additive 修補：`binding_v1` 補齊 CKRS 原始 CRLF／官方 LF manifest+tree 雙變體 exact pin；`trust_anchors` 的 TCB 與 plugin-dist tree pins 由出貨 ZIP bytes 重算並驗 whole-tree raw/LF 與 ZIP bytes；官方 ZIP 解壓非作者 split workspace 的 `doctor`／`loop status` 均 `ok=true`，竄改與未知／混合樹 FAIL_CLOSED。以 additive tag `v1.0.0-loop1-20261224-r2` 發布，歷史 loop1 Release bytes 不動。
 - 邊界：`TEST_ENV_ONLY`、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`、CEE `DESCRIPTIVE_ONLY`；外部獨立評測／J5／作品授權為非阻斷可選。
diff --git a/HANDOFF.md b/HANDOFF.md
index dcc4874..1b08f2d 100644
--- a/HANDOFF.md
+++ b/HANDOFF.md
@@ -8,6 +8,7 @@
 - 驗證入口：`v1/tests/`（51 AC）、`evidence/v1/audits/`（13 類 + summary + final-gate）、`evidence/v1/review/review.json`（fresh independent review 收據，verdict 以 current digest 收據為準）、`evidence/r14/full-scope/`（FSOC／Oracle／ledger／binding／FSAR／acceptance／E2E）、`trust-store/r14-anchor.json`。
 - 封裝交付：`release/aes-1.0.0-loop1-20261224-plugin.zip`；`gpt-upgrade-2026-12-24-v100-loop1/`；`evidence/v1/delivery/`（install／readback／LKG rollback）；`evidence/v1/security/secret-scan.json`；`DELIVERY-MANIFEST.json`；remote readback 以 `evidence/v1/delivery/remote-readback.json` 為準。
 - 過程資料：workspace `research/aes-fullstack-1.0.0-operational-loop-2026-12-24/`（GOAL／PLAN／TASKS／DAG、lane 報告、重建腳本與 evidence）。
+- Split-LF 修補交付：`binding_v1.py` 的 CKRS raw/LF manifest+tree 雙 pin 檢查、`trust_anchors.py` 的出貨 ZIP TCB/plugin-dist raw+LF pins 與 whole-tree 驗證；證據在 `evidence/loop1-lf-fix-2026-12-24/`、workspace `research/aes-fullstack-1.0.0-split-lf-loop-2026-12-24/`；additive tag `v1.0.0-loop1-20261224-r2` 與新 Release，不改舊 loop1 tag/Release bytes。
 
 ## 新 SESSION 先讀
 1. `README.md` → `AGENTS.md` → `HANDOFF.md` → `RELEASE-v1.0.0.md`
diff --git a/README.md b/README.md
index f6fdb19..013953e 100644
--- a/README.md
+++ b/README.md
@@ -6,6 +6,7 @@
 **證據邊界**：所有本地證據為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、FSAR `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`、CEE `DESCRIPTIVE_ONLY`。外部獨立評測／J5／宿主簽章／作品授權是非阻斷可選。
 
 > 版本／摘要的最終有效值一律以 current subject 對應的 `core/AES.lock.json`、`core/release-pin.json`、`DELIVERY-MANIFEST.json`、`evidence/v1/audits/final-gate.json`、`evidence/v1/review/review.json`、`evidence/r14/full-scope/fsar-review.json` 與 `evidence/v1/delivery/remote-readback.json` 為準。歷史 tags、已發布 ZIP bytes、`release/aes-1.0.0-plugin.zip` 與 r12 以前 evidence 保留唯讀。
+> Split-workspace LF 修補另以 additive tag `v1.0.0-loop1-20261224-r2` 發布；歷史 `v1.0.0-loop1-20261224` Release bytes 保留不覆寫。
 
 ## 1. 快速使用
 
@@ -66,6 +67,10 @@ Get-FileHash AES-CKRS\releases\ckrs-0.7.0-loop1-20261224-skills-plugin.zip -Algo
    - `AMBP/WORKSTREAMS-EVIDENCE.tsv` 89 rows 逐 row 綁 owner／implementation／test node／evidence。
    - `AMBP/governance/OWNERSHIP-ENFORCEMENT.json` 定義 Owner→Main→child canonical/adapters；`audit_single_owner` 驗證 mandatory schema、child canonical paths、adapter forbidden tokens、CR child closure、strict DAG write scope（canonical path、無 placeholder/alias、duplicate/malformed row 拒收、DAG views 一致）。
    - `AMBP/governance/CR-REGISTER.tsv` 20/20 `CLOSED_V1_LOCAL_TESTED`，child-domain CR 指向 child canonical 檔與 tests；r12 CR-AES lineage 保留於 MD register。
+5. **Split-workspace LF 雙變體與出貨 bytes anchor 修補**
+   - `binding_v1._ckrs_dist_lock_errors` 同時鎖定 CKRS 原始 CRLF checkout manifest/tree 與官方 LF ZIP manifest/tree 的 exact pins；只接受兩種 pinned 變體，混合行尾、額外檔案、缺 pin 或內容竄改均 fail-closed。
+   - `trust_anchors` 的 TCB 與 `plugin-dist` metadata tree pins 改由出貨 AES ZIP bytes 直接重算（raw 與 LF-normalized 雙 digest）；`verify()` 對 TCB 接受 raw 或 LF-normalized exact 檔，對 `plugin-dist` 僅接受 whole-tree raw 或 whole-tree LF exact 樹與 ZIP bytes 一致，混合／未知樹仍 FAIL_CLOSED。
+   - 官方 CKRS/AES ZIP 解壓到非作者 split workspace 後，raw 與 LF-normalized AES dist 的 `aes doctor` 及 `aes loop status` 均通過；對 CKRS dist／tree、AES plugin-dist、TCB、anchor pins 的竄改負例仍 FAIL_CLOSED。回歸測試見 `tests/test_binding_ckrs_archive_pin.py`、`tests/test_anchor_shipped_bytes_lf.py`。
 
 ## 4. 快速驗證
 
@@ -90,7 +95,9 @@ python -B -m pytest -q -p no:cacheprovider --basetemp="$ws\tmp\pt_check" v1/test
 - `evidence/v1/`：audits（13 類＋summary）、review、security、knowledge、tools、sbb、governance、jit、prefab、cee、delivery、cr-closure
 - `evidence/r14/full-scope/`：ledger、binding、FSAR review、snapshot、acceptance-result、mission-acceptance-e2e
 - `evidence/loop1-2026-12-24/process/`：本輪 GOAL／PLAN／TASKS／DAG、lane 報告、四輪 FSAR 歷史、重建腳本與 raw 證據
+- `evidence/loop1-lf-fix-2026-12-24/process/`：split-workspace LF 雙變體／出貨 bytes anchor 修補之 GOAL、PLAN、TASKS、reviewer lane、split 正反實測與最終收據
 - workspace `research/aes-fullstack-1.0.0-operational-loop-2026-12-24/`：完整過程副本；`research/aes-v1.0.0-release-2026-12-24/` 為前輪 ownership RCA 歷史
+- workspace `research/aes-fullstack-1.0.0-split-lf-loop-2026-12-24/`：本次 split-workspace LF／anchor 修補完整過程副本
 
 ## 6. 歷史與非阻斷邊界
 
diff --git a/RELEASE-v1.0.0.md b/RELEASE-v1.0.0.md
index c32f91f..ce0fcc2 100644
--- a/RELEASE-v1.0.0.md
+++ b/RELEASE-v1.0.0.md
@@ -8,5 +8,6 @@
 - loop1 修補：依賴死鎖（PA DAG 拓撲排序）、lease／grant 不釋放（expiry reaper、merge 出口、MISSION ACCEPTED 原子清理）、scope 大小寫／順序正規化、effect scope／attempt 綁定、revise 撤銷一致性；`final_gate` sealed FSAR 收據強制驗證；bundle scope/payload 檢查；secret scan 加入 bearer/JWT/generic secret 與 ZIP member。
 - 治理：AMBP v1 verification 可執行化、root/r14 mirror 同步、CR closure 指 child canonical、v1 write scope 收窄、`WORKSTREAMS-EVIDENCE.tsv` 89 rows、`OWNERSHIP-ENFORCEMENT.json`。
 - 封裝：`release/aes-1.0.0-loop1-20261224-plugin.zip`；GPT/Codex 四插件升級包 `gpt-upgrade-2026-12-24-v100-loop1/`；`core/release-pin.json`。
+- Split-LF additive 修補（tag `v1.0.0-loop1-20261224-r2`）：`binding_v1` 接受且僅接受 pinned CRLF 或 LF-normalized CKRS manifest/tree 雙變體；`trust_anchors` 的 TCB 與 plugin-dist metadata tree pins 改以出貨 AES ZIP bytes 重算（raw + LF normalized），`verify()` 對 whole-tree LF 與 ZIP bytes 同時驗證，混合／未知樹與竄改仍 FAIL_CLOSED。官方 ZIP 解壓到非作者 split workspace 的 `doctor`／`loop status` 均需 `ok=true`；歷史 loop1 tag/Release bytes 不覆寫。
 - 驗證：51 個 v1 AC 節點；legacy 回歸；13 類審查；checker negative；真實 toolchain 8/8；真 install→readback→LKG rollback→reinstall；secret scan 0；manifest verify；fresh independent review verdict 與 r14 full-scope acceptance／Mission E2E 均以 `evidence/v1/review/`、`evidence/v1/audits/final-gate.json`、`evidence/r14/full-scope/` 實測收據為準。
 - 邊界：本地證據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`；外部獨立評測／J5／作品授權為非阻斷可選；歷史版本、tags、bytes、evidence 保留不動。
diff --git a/core/AES.lock.json b/core/AES.lock.json
index 208e6c1..bdb16db 100644
--- a/core/AES.lock.json
+++ b/core/AES.lock.json
@@ -80,6 +80,7 @@
       "plugin_id": "ckrs",
       "plugin_tree_sha256": "266f35a8d579ba48bb667f7e7101d6f627ef1852d0e895259edb031995924f7b",
       "plugin_manifest_sha256": "a81978bf378d5f172d8b3e123686ba17f259914d7980425f51dc3619bcb1b596",
+      "plugin_manifest_lf_sha256": "e6a613a97d36ef766e7d1e41188eb1c3b09cf79233b4c8ad32a4aed23fdb8d7f",
       "release_tag": "v0.7.0-loop1-20261224",
       "baseline_tag": "baseline-aes-ckrs-2ec7090",
       "upstream_remote": "removed",
diff --git a/evidence/v1/process/scripts/build_anchor_v1.py b/evidence/v1/process/scripts/build_anchor_v1.py
index e1e1869..a4c3f3b 100644
--- a/evidence/v1/process/scripts/build_anchor_v1.py
+++ b/evidence/v1/process/scripts/build_anchor_v1.py
@@ -19,16 +19,6 @@ def sha(path: Path) -> str:
     return hashlib.sha256(path.read_bytes()).hexdigest()
 
 
-def tree_digest(root: Path) -> str:
-    entries = []
-    for p in sorted(root.rglob("*")):
-        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
-            entries.append({"path": p.relative_to(root).as_posix(), "sha256": sha(p)})
-    return hashlib.sha256(
-        json.dumps(entries, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
-    ).hexdigest()
-
-
 def main() -> int:
     fs = AES / "evidence/r14/full-scope"
     scope = json.loads((AES / "AMBP/full_scope/scope.json").read_text(encoding="utf-8"))
@@ -38,9 +28,15 @@ def main() -> int:
     review = json.loads((fs / "fsar-review.json").read_text(encoding="utf-8"))
     snap = json.loads((fs / "snapshot-MANIFEST.json").read_text(encoding="utf-8"))
     subj, _ = full_scope._subject_from_root(AES)
+    zp = trust_anchors.release_zip_path(AES)
+    if not zp.is_file():
+        raise SystemExit(f"current release ZIP missing: {zp}")
     tcb_files = [f"src/aes/{p.name}" for p in sorted((AES / "src/aes").glob("*.py"))]
     tcb_files += ["scripts/full_scope_gate.py", "scripts/secret_scan.py"]
-    tcb = {rel: sha(AES / rel) for rel in tcb_files if (AES / rel).is_file()}
+    # Derive TCB and plugin-dist pins from the shipped release ZIP bytes,
+    # never from the author's Windows working tree.
+    tcb, tcb_lf = trust_anchors.zip_tcb_pins(zp, tcb_files)
+    release_pins = trust_anchors.zip_plugin_dist_pins(zp)
     raw = {p.name: sha(p) for p in sorted((fs / "raw").glob("*.json"))}
     evidence_pins = {}
     for rel in (
@@ -76,9 +72,6 @@ def main() -> int:
             for p in sorted(d.rglob("*")):
                 if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                     evidence_pins[p.relative_to(AES).as_posix()] = sha(p)
-    zp = trust_anchors.release_zip_path(AES)
-    if not zp.is_file():
-        raise SystemExit(f"current release ZIP missing: {zp}")
     anchor = {
         "schema_version": 1,
         "kind": "AES_EXTERNAL_TRUST_ANCHOR",
@@ -86,6 +79,7 @@ def main() -> int:
         "revision": "2026.12.23-r14",
         "product_version": "1.0.0",
         "tcb_sha256": tcb,
+        "tcb_sha256_lf": tcb_lf,
         "contract": {
             "sources_sha256": scope["source_manifest_sha256"],
             "scope_digest": full_scope.scope_digest(scope),
@@ -100,7 +94,8 @@ def main() -> int:
         "release": {
             "sha256": sha(zp),
             "bytes": zp.stat().st_size,
-            "plugin_dist_tree_digest": tree_digest(AES / "plugin-dist/aes"),
+            "plugin_dist_tree_digest": release_pins["plugin_dist_tree_digest"],
+            "plugin_dist_tree_lf_digest": release_pins["plugin_dist_tree_lf_digest"],
         },
         "ledger": {
             "ledger_digest": full_scope.ledger_digest(ledger),
diff --git a/src/aes/binding_v1.py b/src/aes/binding_v1.py
index d64d455..4566f2e 100644
--- a/src/aes/binding_v1.py
+++ b/src/aes/binding_v1.py
@@ -184,6 +184,33 @@ def _verify_ckrs_archive_lock(ckrs_lock: dict, archive: Path | None) -> list[str
     return errors
 
 
+def _ckrs_dist_lock_errors(ckrs_dist: Path, ckrs_lock: dict) -> list[str]:
+    """Accept only exact pinned CRLF-checkout or LF-official-CKRS ZIP bytes.
+
+    The official CKRS GPT Chat ZIP is LF-normalized while the author checkout
+    has a small set of CRLF files.  Both exact identities are pinned in
+    AES.lock.json; mixed/unpinned variants still fail closed.
+    """
+    errors: list[str] = []
+    raw_manifest = str((ckrs_lock or {}).get("plugin_manifest_sha256") or "")
+    lf_manifest = str((ckrs_lock or {}).get("plugin_manifest_lf_sha256") or "")
+    if not raw_manifest:
+        errors.append("LOCK_MISSING:CKRS_MANIFEST_SHA256")
+    elif not lf_manifest:
+        errors.append("LOCK_MISSING:CKRS_MANIFEST_LF_SHA256")
+    elif sha256_file(ckrs_dist / "plugin.json") not in (raw_manifest, lf_manifest):
+        errors.append("LOCK_MISMATCH:CKRS_MANIFEST_SHA256")
+    raw_tree = str((ckrs_lock or {}).get("plugin_tree_sha256") or "")
+    lf_tree = str((ckrs_lock or {}).get("plugin_tree_lf_sha256") or "")
+    if not raw_tree:
+        errors.append("LOCK_MISSING:CKRS_PLUGIN_TREE")
+    elif not lf_tree:
+        errors.append("LOCK_MISSING:CKRS_PLUGIN_TREE_LF")
+    elif ckrs_tree_digest(ckrs_dist) not in (raw_tree, lf_tree):
+        errors.append("LOCK_MISMATCH:CKRS_PLUGIN_TREE")
+    return errors
+
+
 def _plugin_entry(
     plugin_id: str,
     declared: str,
@@ -382,18 +409,11 @@ def build_version_matrix(repo_root: str | Path, workspace_root: str | Path | Non
     }
     # Lock metadata is part of the live binding, never a decorative copy:
     # manifest/ZIP hashes and child commit/tree/dirty state must agree.
-    locked_ckrs_manifest = str(ckrs_lock.get("plugin_manifest_sha256") or "")
-    actual_ckrs_manifest = sha256_file(ckrs_root / "plugin-dist/ckrs/plugin.json")
-    if locked_ckrs_manifest and locked_ckrs_manifest != actual_ckrs_manifest:
-        plugins["ckrs"]["errors"].append("LOCK_MISMATCH:CKRS_MANIFEST_SHA256")
+    plugins["ckrs"]["errors"].extend(
+        _ckrs_dist_lock_errors(ckrs_dist, ckrs_lock))
     ckrs_archive = Path(str(plugins["ckrs"].get("archive_path") or ""))
     plugins["ckrs"]["errors"].extend(
         _verify_ckrs_archive_lock(ckrs_lock, ckrs_archive))
-    locked_ckrs_tree = str(ckrs_lock.get("plugin_tree_sha256") or "")
-    if not locked_ckrs_tree:
-        plugins["ckrs"]["errors"].append("LOCK_MISSING:CKRS_PLUGIN_TREE")
-    elif ckrs_tree_digest(ckrs_dist) != locked_ckrs_tree:
-        plugins["ckrs"]["errors"].append("LOCK_MISMATCH:CKRS_PLUGIN_TREE")
     locked_pa_zips = pa_lock.get("plugin_zip_sha256") or {}
     for pid in ("pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
         actual_zip = Path(str(plugins[pid].get("archive_path") or ""))
diff --git a/src/aes/trust_anchors.py b/src/aes/trust_anchors.py
index 899ce33..7e1286a 100644
--- a/src/aes/trust_anchors.py
+++ b/src/aes/trust_anchors.py
@@ -12,6 +12,7 @@ from __future__ import annotations
 import hashlib
 import json
 import os
+import zipfile
 from pathlib import Path
 
 from .control_ledger import canonical_digest
@@ -36,13 +37,72 @@ def _sha(p: Path) -> str:
     return hashlib.sha256(p.read_bytes()).hexdigest()
 
 
+_TEXT_SUFFIXES = {
+    ".md", ".json", ".py", ".txt", ".tsv", ".yaml", ".yml", ".ps1", ".toml",
+}
+
+
+def _lf_normalize(data: bytes, suffix: str) -> bytes:
+    if suffix.lower() in _TEXT_SUFFIXES:
+        return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
+    return data
+
+
+def _entries_digest(entries: list[dict]) -> str:
+    ordered = sorted(entries, key=lambda e: e["path"])
+    return hashlib.sha256(
+        json.dumps(ordered, ensure_ascii=False, sort_keys=True,
+                   separators=(",", ":")).encode()
+    ).hexdigest()
+
+
+def zip_plugin_dist_pins(zip_path: str | Path) -> dict:
+    """Compute raw and LF-normalized plugin-dist tree pins from shipped ZIP bytes."""
+    zp = Path(zip_path)
+    raw_entries: list[dict] = []
+    lf_entries: list[dict] = []
+    with zipfile.ZipFile(zp) as zf:
+        names = sorted(n for n in zf.namelist() if not n.endswith("/"))
+        for name in names:
+            if not name.startswith("aes/"):
+                raise ValueError(f"unexpected release member: {name}")
+            rel = name[len("aes/"):]
+            data = zf.read(name)
+            raw_entries.append({"path": rel,
+                                "sha256": hashlib.sha256(data).hexdigest()})
+            lf = _lf_normalize(data, Path(rel).suffix)
+            lf_entries.append({"path": rel,
+                               "sha256": hashlib.sha256(lf).hexdigest()})
+    return {
+        "plugin_dist_tree_digest": _entries_digest(raw_entries),
+        "plugin_dist_tree_lf_digest": _entries_digest(lf_entries),
+        "file_count": len(raw_entries),
+    }
+
+
+def zip_tcb_pins(zip_path: str | Path, rels: list[str]) -> tuple[dict, dict]:
+    """Compute raw and LF-normalized TCB hashes from shipped AES ZIP bytes."""
+    raw: dict[str, str] = {}
+    lf: dict[str, str] = {}
+    with zipfile.ZipFile(zip_path) as zf:
+        names = set(zf.namelist())
+        for rel in rels:
+            member = ("aes/runtime/" + rel) if rel.startswith(("src/", "core/")) \
+                else ("aes/" + rel)
+            if member not in names:
+                raise KeyError(f"TCB member missing from release ZIP: {member}")
+            data = zf.read(member)
+            raw[rel] = hashlib.sha256(data).hexdigest()
+            lf[rel] = hashlib.sha256(_lf_normalize(data, Path(rel).suffix)).hexdigest()
+    return raw, lf
+
+
 def _tree_digest(base: Path) -> str:
     entries = []
-    for p in sorted(base.rglob("*")):
+    for p in base.rglob("*"):
         if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
             entries.append({"path": p.relative_to(base).as_posix(), "sha256": _sha(p)})
-    return hashlib.sha256(json.dumps(entries, ensure_ascii=False, sort_keys=True,
-                                     separators=(",", ":")).encode()).hexdigest()
+    return _entries_digest(entries)
 
 
 def release_zip_path(root: str | Path) -> Path:
@@ -85,6 +145,11 @@ def verify(anchor: dict, root: str | Path, *, scope_digest: str, oracle_digest:
         pass
     if anchor.get("kind") != "AES_EXTERNAL_TRUST_ANCHOR" or anchor.get("schema_version") != 1:
         return ["ANCHOR_SCHEMA_INVALID"]
+    anchor_digest = anchor.get("anchor_digest")
+    if not isinstance(anchor_digest, str) or canonical_digest(
+            {k: v for k, v in anchor.items() if k != "anchor_digest"}
+    ) != anchor_digest:
+        errors.append("ANCHOR_DIGEST_MISMATCH")
     # 0) reject bytecode caches and symlinked/junction directories anywhere in
     #    the candidate root: Python can load unchecked-hash .pyc even under -B,
     #    and pathlib.rglob does not descend symlink directories.
@@ -113,12 +178,33 @@ def verify(anchor: dict, root: str | Path, *, scope_digest: str, oracle_digest:
         errors.append("ANCHOR_ROOT_UNREADABLE")
     # 1) TCB code hashes
     tcb = anchor.get("tcb_sha256")
+    tcb_lf = anchor.get("tcb_sha256_lf")
     if not isinstance(tcb, dict) or not tcb:
         errors.append("ANCHOR_TCB_MISSING")
     else:
+        if not isinstance(tcb_lf, dict) or set(tcb_lf) != set(tcb):
+            errors.append("ANCHOR_TCB_MISMATCH:tcb_lf_pin_set")
+        zp_for_tcb = release_zip_path(rootp)
+        if zp_for_tcb.is_file():
+            try:
+                zip_raw, zip_lf = zip_tcb_pins(zp_for_tcb, list(tcb))
+            except Exception:  # noqa: BLE001
+                errors.append("ANCHOR_TCB_MISMATCH:zip_pin")
+            else:
+                for rel in tcb:
+                    if tcb.get(rel) != zip_raw.get(rel) or not isinstance(tcb_lf, dict) \
+                            or tcb_lf.get(rel) != zip_lf.get(rel):
+                        errors.append("ANCHOR_TCB_MISMATCH:" + str(rel))
         for rel, want in tcb.items():
             p = rootp / rel
-            if not p.is_file() or _sha(p) != want:
+            raw_ok = p.is_file() and _sha(p) == want
+            lf_ok = False
+            if not raw_ok and p.is_file() and isinstance(tcb_lf, dict) \
+                    and isinstance(tcb_lf.get(rel), str):
+                lf_ok = hashlib.sha256(
+                    _lf_normalize(p.read_bytes(), p.suffix)
+                ).hexdigest() == tcb_lf[rel]
+            if not raw_ok and not lf_ok:
                 errors.append("ANCHOR_TCB_MISMATCH:" + str(rel))
     # 2) contract pins
     con = anchor.get("contract") or {}
@@ -146,20 +232,35 @@ def verify(anchor: dict, root: str | Path, *, scope_digest: str, oracle_digest:
         if not isinstance(rel_a, dict) or rel_a.get("sha256") != _sha(zp) \
                 or rel_a.get("bytes") != zp.stat().st_size:
             errors.append("ANCHOR_RELEASE_MISMATCH")
-        if rel_a.get("plugin_dist_tree_digest") != _tree_digest(pd):
+        pin_raw = rel_a.get("plugin_dist_tree_digest") if isinstance(rel_a, dict) else None
+        pin_lf = rel_a.get("plugin_dist_tree_lf_digest") if isinstance(rel_a, dict) else None
+        pd_raw = _tree_digest(pd)
+        if not isinstance(pin_raw, str) or (
+                pd_raw != pin_raw
+                and not (isinstance(pin_lf, str) and pd_raw == pin_lf)):
             errors.append("ANCHOR_PLUGIN_TREE_MISMATCH")
+            variant = None
+        else:
+            variant = "raw" if pd_raw == pin_raw else "lf"
         try:
-            import zipfile
             with zipfile.ZipFile(zp) as zf:
-                names = set(zf.namelist())
+                names = {n for n in zf.namelist() if not n.endswith("/")}
                 files = [p for p in pd.rglob("*") if p.is_file()
                          and "__pycache__" not in p.parts and p.suffix != ".pyc"]
                 if len(names) != len(files):
                     errors.append("ANCHOR_ZIP_TREE_MISMATCH")
+                elif variant is None:
+                    errors.append("ANCHOR_ZIP_TREE_MISMATCH")
                 else:
                     for p in files:
                         rel = "aes/" + p.relative_to(pd).as_posix()
-                        if rel not in names or zf.read(rel) != p.read_bytes():
+                        if rel not in names:
+                            errors.append("ANCHOR_ZIP_TREE_MISMATCH")
+                            break
+                        expected = zf.read(rel)
+                        if variant == "lf":
+                            expected = _lf_normalize(expected, p.suffix)
+                        if expected != p.read_bytes():
                             errors.append("ANCHOR_ZIP_TREE_MISMATCH")
                             break
         except Exception:  # noqa: BLE001
diff --git a/tests/test_binding_ckrs_archive_pin.py b/tests/test_binding_ckrs_archive_pin.py
index f947712..963e0f2 100644
--- a/tests/test_binding_ckrs_archive_pin.py
+++ b/tests/test_binding_ckrs_archive_pin.py
@@ -28,3 +28,76 @@ def test_ckrs_archive_pin_rejects_tampered_bytes_and_missing_pin(tmp_path):
             {"plugin_archive_sha256": binding_v1.sha256_file(archive)}, archive))
     assert "ARCHIVE_MISSING:ckrs" in (
         binding_v1._verify_ckrs_archive_lock(lock, tmp_path / "missing.zip"))
+
+
+def _write(path: Path, data: bytes) -> None:
+    path.parent.mkdir(parents=True, exist_ok=True)
+    path.write_bytes(data)
+
+
+def _ckrs_dist_fixture(tmp_path):
+    raw = tmp_path / "ckrs_raw"
+    lf = tmp_path / "ckrs_lf"
+    files = {
+        "plugin.json": b'{\r\n  "name": "ckrs",\r\n  "version": "0.7.0"\r\n}\r\n',
+        "README.md": b"# CKRS\r\n\r\nline\r\n",
+        "scripts/ckrs_runtime/__init__.py": b"VALUE = 1\r\n",
+    }
+    for rel, data in files.items():
+        _write(raw / rel, data)
+        _write(lf / rel, data.replace(b"\r\n", b"\n").replace(b"\r", b"\n"))
+    lock = {
+        "plugin_manifest_sha256": binding_v1.sha256_file(raw / "plugin.json"),
+        "plugin_manifest_lf_sha256": binding_v1.sha256_file(lf / "plugin.json"),
+        "plugin_tree_sha256": binding_v1.ckrs_tree_digest(raw),
+        "plugin_tree_lf_sha256": binding_v1.ckrs_tree_digest(lf),
+    }
+    return raw, lf, lock
+
+
+def test_ckrs_dist_lock_accepts_exact_raw_or_lf_tree_only(tmp_path):
+    raw, lf, lock = _ckrs_dist_fixture(tmp_path)
+    assert binding_v1._ckrs_dist_lock_errors(raw, lock) == []
+    assert binding_v1._ckrs_dist_lock_errors(lf, lock) == []
+
+    # Mixed line endings are neither the pinned raw tree nor the pinned LF tree.
+    mixed = tmp_path / "ckrs_mixed"
+    for src in raw.rglob("*"):
+        if not src.is_file():
+            continue
+        rel = src.relative_to(raw)
+        data = src.read_bytes()
+        if rel.as_posix() == "README.md":
+            data = data.replace(b"\r\n", b"\n")
+        _write(mixed / rel, data)
+    assert "LOCK_MISMATCH:CKRS_PLUGIN_TREE" in (
+        binding_v1._ckrs_dist_lock_errors(mixed, lock))
+
+    # Missing second-variant pins or missing original pins fail closed.
+    no_lf = dict(lock)
+    no_lf.pop("plugin_manifest_lf_sha256")
+    no_lf.pop("plugin_tree_lf_sha256")
+    errors = binding_v1._ckrs_dist_lock_errors(raw, no_lf)
+    assert "LOCK_MISSING:CKRS_MANIFEST_LF_SHA256" in errors
+    assert "LOCK_MISSING:CKRS_PLUGIN_TREE_LF" in errors
+    no_raw = dict(lock)
+    no_raw.pop("plugin_manifest_sha256")
+    no_raw.pop("plugin_tree_sha256")
+    errors = binding_v1._ckrs_dist_lock_errors(lf, no_raw)
+    assert "LOCK_MISSING:CKRS_MANIFEST_SHA256" in errors
+    assert "LOCK_MISSING:CKRS_PLUGIN_TREE" in errors
+
+    # Unknown extra file and content tamper both fail.
+    extra = tmp_path / "ckrs_extra"
+    import shutil
+    shutil.copytree(raw, extra)
+    _write(extra / "unknown.txt", b"unknown\n")
+    assert "LOCK_MISMATCH:CKRS_PLUGIN_TREE" in (
+        binding_v1._ckrs_dist_lock_errors(extra, lock))
+    _write(raw / "README.md", b"# CKRS\r\n\r\ntampered\r\n")
+    assert "LOCK_MISMATCH:CKRS_PLUGIN_TREE" in (
+        binding_v1._ckrs_dist_lock_errors(raw, lock))
+    _write(raw / "plugin.json", b'{"version":"0.7.0"}\r\n')
+    errors = binding_v1._ckrs_dist_lock_errors(raw, lock)
+    assert "LOCK_MISMATCH:CKRS_MANIFEST_SHA256" in errors
+    assert "LOCK_MISMATCH:CKRS_PLUGIN_TREE" in errors

```

## Current file: AES/src/aes/binding_v1.py
```
"""AES v1.0.0 live binding and version-matrix verification.

This module closes CR-V1-01/CR-V1-02.  A label in a profile is never enough:
the live plugin-dist manifest, source/runtime tree and packaged archive bytes
must agree.  Metadata-only host caches are reported explicitly and are never
accepted as the runtime implementation.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

from .control_ledger import canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"


class BindingError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tree_digest(root: str | Path, *, exclude: tuple[str, ...] = (".git", "__pycache__")) -> str:
    base = Path(root).resolve()
    entries = []
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        if any(part in exclude for part in path.relative_to(base).parts):
            continue
        if path.suffix in (".pyc", ".pyo"):
            continue
        entries.append({
            "path": path.relative_to(base).as_posix(),
            "sha256": sha256_file(path),
        })
    return hashlib.sha256(
        json.dumps(entries, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def ckrs_tree_digest(root: str | Path) -> str:
    """Match CKRS's own version identity hash (path NUL sha newline)."""
    base = Path(root).resolve()
    skip_parts = {"tests", "__pycache__", ".pytest_cache", ".git"}
    rows = []
    for path in base.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(base)
        if any(part in skip_parts for part in rel.parts):
            continue
        rows.append(rel.as_posix() + "\0" + sha256_file(path) + "\n")
    return hashlib.sha256("".join(sorted(rows)).encode("utf-8")).hexdigest()


def _read_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        obj = json.loads(path.read_text(encoding="utf-8-sig"))
        return obj if isinstance(obj, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def _git(root: Path, *args: str) -> str:
    try:
        cp = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, timeout=15)
        return cp.stdout.strip() if cp.returncode == 0 else ""
    except Exception:  # noqa: BLE001
        return ""


def _archive_member_version(path: Path) -> str:
    if not path.is_file():
        return ""
    try:
        with zipfile.ZipFile(path) as zf:
            for name in zf.namelist():
                if name.endswith("/plugin.json") or name == "plugin.json":
                    try:
                        obj = json.loads(zf.read(name).decode("utf-8-sig"))
                    except Exception:  # noqa: BLE001
                        continue
                    if isinstance(obj, dict) and obj.get("version"):
                        return str(obj["version"])
    except Exception:  # noqa: BLE001
        return ""
    return ""


def _archive_members_verified(
    archive: Path, plugin_id: str, dist_dir: Path, rel_paths: list[str],
    archive_prefix: str | None = None,
) -> list[str]:
    errors: list[str] = []
    if not archive.is_file():
        return [f"ARCHIVE_MISSING:{plugin_id}"]
    try:
        with zipfile.ZipFile(archive) as zf:
            names = set(zf.namelist())
            for rel in rel_paths:
                prefix = plugin_id if archive_prefix is None else archive_prefix
                member = f"{prefix}/{rel}" if prefix else rel
                src = dist_dir / rel
                if member not in names:
                    errors.append(f"ARCHIVE_RUNTIME_MISSING:{plugin_id}:{rel}")
                elif src.is_file():
                    expected = src.read_bytes()
                    actual = zf.read(member)
                    if src.suffix.lower() in {
                        ".md", ".json", ".py", ".txt", ".yaml", ".yml", ".ps1", ".toml"
                    }:
                        expected = expected.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
                        actual = actual.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
                    if actual != expected:
                        errors.append(f"ARCHIVE_RUNTIME_MISMATCH:{plugin_id}:{rel}")
    except Exception:  # noqa: BLE001
        errors.append(f"ARCHIVE_INVALID:{plugin_id}")
    return errors


def _find_cache_dir(plugin_id: str, version: str, marker_rel: str) -> Path | None:
    cache = Path.home() / ".codex" / "plugins" / "cache"
    if not cache.is_dir():
        return None
    matches: list[Path] = []
    try:
        for market in sorted(cache.iterdir(), key=lambda p: p.name.casefold()):
            cand = market / plugin_id / version
            if cand.is_dir():
                matches.append(cand)
    except OSError:
        return None
    for cand in matches:
        if (cand / marker_rel).is_file():
            return cand
    return matches[0] if matches else None


def _active_archive_for(
    root: Path, plugin_id: str, manifest: dict, lock_component: dict
) -> Path | None:
    mapped = (lock_component.get("plugin_archives") or {}).get(plugin_id)
    if mapped:
        return root / mapped
    version = str(manifest.get("version") or "")
    revision = str(manifest.get("buildRevision") or "")
    if revision:
        if root.name == "AES-PA-ASES":
            return root / "plugin-dist" / f"{plugin_id}-{version}-{revision}.zip"
        if root.name == "AES-CKRS":
            return root / "releases" / f"ckrs-{version}-{revision}-skills-plugin.zip"
    if root.name == "AES-CKRS":
        return root / "releases" / f"ckrs-{version}-skills-plugin.zip"
    return root / "plugin-dist" / f"{plugin_id}.zip"


def _verify_ckrs_archive_lock(ckrs_lock: dict, archive: Path | None) -> list[str]:
    """Bind CKRS release archive bytes and size to the integration lock."""
    errors: list[str] = []
    pinned_sha = str((ckrs_lock or {}).get("plugin_archive_sha256") or "")
    if not pinned_sha:
        return ["LOCK_MISSING:CKRS_ARCHIVE_SHA256"]
    if archive is None or not archive.is_file():
        return ["ARCHIVE_MISSING:ckrs"]
    if sha256_file(archive) != pinned_sha:
        errors.append("LOCK_MISMATCH:CKRS_ARCHIVE_SHA256")
    pinned_bytes = (ckrs_lock or {}).get("plugin_archive_bytes")
    if not isinstance(pinned_bytes, int) or isinstance(pinned_bytes, bool):
        errors.append("LOCK_MISSING:CKRS_ARCHIVE_BYTES")
    elif archive.stat().st_size != pinned_bytes:
        errors.append("LOCK_MISMATCH:CKRS_ARCHIVE_BYTES")
    return errors


def _ckrs_dist_lock_errors(ckrs_dist: Path, ckrs_lock: dict) -> list[str]:
    """Accept only exact pinned CRLF-checkout or LF-official-CKRS ZIP bytes.

    The official CKRS GPT Chat ZIP is LF-normalized while the author checkout
    has a small set of CRLF files.  Both exact identities are pinned in
    AES.lock.json; mixed/unpinned variants still fail closed.
    """
    errors: list[str] = []
    raw_manifest = str((ckrs_lock or {}).get("plugin_manifest_sha256") or "")
    lf_manifest = str((ckrs_lock or {}).get("plugin_manifest_lf_sha256") or "")
    if not raw_manifest:
        errors.append("LOCK_MISSING:CKRS_MANIFEST_SHA256")
    elif not lf_manifest:
        errors.append("LOCK_MISSING:CKRS_MANIFEST_LF_SHA256")
    elif sha256_file(ckrs_dist / "plugin.json") not in (raw_manifest, lf_manifest):
        errors.append("LOCK_MISMATCH:CKRS_MANIFEST_SHA256")
    raw_tree = str((ckrs_lock or {}).get("plugin_tree_sha256") or "")
    lf_tree = str((ckrs_lock or {}).get("plugin_tree_lf_sha256") or "")
    if not raw_tree:
        errors.append("LOCK_MISSING:CKRS_PLUGIN_TREE")
    elif not lf_tree:
        errors.append("LOCK_MISSING:CKRS_PLUGIN_TREE_LF")
    elif ckrs_tree_digest(ckrs_dist) not in (raw_tree, lf_tree):
        errors.append("LOCK_MISMATCH:CKRS_PLUGIN_TREE")
    return errors


def _plugin_entry(
    plugin_id: str,
    declared: str,
    *,
    dist_dir: Path | None,
    archive: Path | None,
    source_version: str,
    runtime_source: Path | None,
    required_runtime_paths: list[str] | None = None,
    cache_dir: Path | None,
    archive_prefix: str | None = None,
) -> dict:
    dist_manifest = _read_json(dist_dir / "plugin.json") if dist_dir else {}
    cache_manifest = _read_json(cache_dir / "plugin.json") if cache_dir else {}
    dist_version = str(dist_manifest.get("version") or "")
    cache_version = str(cache_manifest.get("version") or "")
    archive_version = _archive_member_version(archive) if archive else ""
    cache_is_metadata_only = bool(
        cache_dir and cache_manifest and not (
            (cache_dir / "scripts").is_dir() or (cache_dir / "src").is_dir() or (cache_dir / "runtime").is_dir()
        )
    )
    errors: list[str] = []
    if dist_version != declared:
        errors.append(f"LABEL_MISMATCH:{plugin_id}:declared={declared}:dist={dist_version}")
    if archive is not None:
        if not archive.is_file():
            errors.append(f"ARCHIVE_MISSING:{plugin_id}")
        elif archive_version != declared:
            errors.append(
                f"ARCHIVE_VERSION_MISMATCH:{plugin_id}:declared={declared}:archive={archive_version}"
            )
    if cache_dir is not None and cache_manifest and cache_version != declared:
        errors.append(f"CACHE_VERSION_MISMATCH:{plugin_id}:declared={declared}:cache={cache_version}")
    if runtime_source is None or not runtime_source.is_file():
        errors.append(f"RUNTIME_SOURCE_MISSING:{plugin_id}")
    if runtime_source is not None and cache_dir is not None and runtime_source.resolve().is_relative_to(cache_dir.resolve()):
        errors.append(f"CACHE_USED_AS_RUNTIME:{plugin_id}")
    if cache_is_metadata_only:
        artifact_kind = "METADATA_ONLY_CACHE_NOT_RUNTIME"
    elif runtime_source is not None and runtime_source.is_file():
        artifact_kind = "LIVE_RUNTIME_SOURCE"
    else:
        artifact_kind = "MISSING"
    runtime_files_verified = False
    if dist_dir and archive and required_runtime_paths:
        rt_errors = _archive_members_verified(
            archive, plugin_id, dist_dir, required_runtime_paths,
            archive_prefix=archive_prefix)
        errors.extend(rt_errors)
        runtime_files_verified = not rt_errors
    elif dist_dir and required_runtime_paths:
        runtime_files_verified = all(
            (dist_dir / rel).is_file() for rel in required_runtime_paths)
        if not runtime_files_verified:
            errors.append(f"PLUGIN_RUNTIME_MISSING:{plugin_id}")
    return {
        "plugin_id": plugin_id,
        "declared_version": declared,
        "dist_version": dist_version,
        "archive_version": archive_version,
        "source_version": source_version,
        "cache_version": cache_version,
        "cache_is_metadata_only": cache_is_metadata_only,
        "artifact_kind": artifact_kind,
        "dist_dir": str(dist_dir) if dist_dir else None,
        "dist_tree_sha256": tree_digest(dist_dir) if dist_dir and dist_dir.is_dir() else "",
        "archive_path": str(archive) if archive else None,
        "archive_sha256": sha256_file(archive) if archive and archive.is_file() else "",
        "archive_bytes": archive.stat().st_size if archive and archive.is_file() else 0,
        "required_runtime_paths": list(required_runtime_paths or []),
        "runtime_files_verified": runtime_files_verified,
        "runtime_source": str(runtime_source) if runtime_source else None,
        "runtime_source_sha256": sha256_file(runtime_source) if runtime_source and runtime_source.is_file() else "",
        "cache_dir": str(cache_dir) if cache_dir else None,
        "cache_tree_sha256": tree_digest(cache_dir) if cache_dir and cache_dir.is_dir() else "",
        "errors": errors,
    }


def build_version_matrix(repo_root: str | Path, workspace_root: str | Path | None = None) -> dict:
    """Build one canonical v1 version matrix from real files."""
    repo = Path(repo_root).resolve()
    ws = Path(workspace_root).resolve() if workspace_root else repo.parent
    init_text = (repo / "src/aes/__init__.py").read_text(encoding="utf-8")
    aes_version = ""
    ambp_revision = ""
    for line in init_text.splitlines():
        if line.startswith("__version__"):
            aes_version = line.split("=", 1)[1].strip().strip('"\'')
        if line.startswith("AMBP_REVISION"):
            ambp_revision = line.split("=", 1)[1].strip().strip('"\'')
    profile = _read_json(repo / "core/profiles/aes-joint.json")
    lock = _read_json(repo / "core/AES.lock.json")
    bindings = profile.get("plugin_bindings") or {}
    aes_manifest = _read_json(repo / "plugin-dist/aes/plugin.json")
    release_pin = _read_json(repo / "core/release-pin.json")
    release_rel = release_pin.get("release_zip") or release_pin.get("path")
    if release_rel:
        release_zip = repo / str(release_rel)
    else:
        rev = aes_manifest.get("buildRevision")
        release_zip = repo / "release" / (
            f"aes-{aes_version}-{rev}-plugin.zip"
            if rev else f"aes-{aes_version}-plugin.zip"
        )
    plugin_dist = repo / "plugin-dist/aes"
    aes_entry = {
        "version": aes_version,
        "ambp_revision": ambp_revision,
        "profile_version": profile.get("product_version"),
        "profile_ambp_revision": profile.get("ambp_revision"),
        "lock_version": ((lock.get("components") or {}).get("AES") or {}).get("version"),
        "commit": _git(repo, "rev-parse", "HEAD"),
        "tree": _git(repo, "rev-parse", "HEAD^{tree}"),
        "release_zip": str(release_zip),
        "release_zip_sha256": sha256_file(release_zip) if release_zip.is_file() else "",
        "release_zip_bytes": release_zip.stat().st_size if release_zip.is_file() else 0,
        "plugin_dist_tree_sha256": tree_digest(plugin_dist) if plugin_dist.is_dir() else "",
    }
    pa_root = ws / "AES-PA-ASES"
    ckrs_root = ws / "AES-CKRS"
    lock_components = lock.get("components") or {}
    pa_lock = lock_components.get("AES-PA-ASES") or {}
    ckrs_lock = lock_components.get("AES-CKRS") or {}
    pa_bc_dist = pa_root / "plugin-dist/pa-ases-blueprint-compiler"
    pa_fde_dist = pa_root / "plugin-dist/pa-ases-fde-stack"
    pa_bc_manifest = _read_json(pa_bc_dist / "plugin.json")
    pa_fde_manifest = _read_json(pa_fde_dist / "plugin.json")
    ckrs_dist = ckrs_root / "plugin-dist/ckrs"
    ckrs_manifest = _read_json(ckrs_dist / "plugin.json")
    pa_bc_runtime = [
        "runtime.json",
        "src/pa_ases/__init__.py", "src/pa_ases/v1_common.py",
        "src/pa_ases/oirp_v1.py", "src/pa_ases/compiler_v1.py",
        "src/pa_ases/sbb_v1.py",
    ]
    pa_fde_runtime = [
        "runtime.json",
        "src/pa_ases/__init__.py", "src/pa_ases/v1_common.py",
        "src/pa_ases/fde_v1.py", "src/pa_ases/assure_v1.py",
        "src/pa_ases/delivery_v1.py", "src/pa_ases/sbb_v1.py",
    ]
    ckrs_runtime = [
        "scripts/ckrs_runtime/__init__.py",
        "scripts/ckrs_runtime/knowledge_v1.py",
        "scripts/ckrs_runtime/knowledge_cli.py",
        "scripts/ckrs_runtime/builtin.py",
    ]
    plugins = {
        "pa-ases-blueprint-compiler": _plugin_entry(
            "pa-ases-blueprint-compiler",
            str(bindings.get("pa-ases-blueprint-compiler") or ""),
            dist_dir=pa_bc_dist,
            archive=_active_archive_for(
                pa_root, "pa-ases-blueprint-compiler", pa_bc_manifest, pa_lock),
            source_version=str(pa_bc_manifest.get("version") or ""),
            runtime_source=pa_bc_dist / "src/pa_ases/compiler_v1.py",
            required_runtime_paths=pa_bc_runtime,
            cache_dir=_find_cache_dir(
                "pa-ases-blueprint-compiler",
                str(pa_bc_manifest.get("version") or ""),
                "src/pa_ases/compiler_v1.py",
            ),
        ),
        "pa-ases-fde-stack": _plugin_entry(
            "pa-ases-fde-stack",
            str(bindings.get("pa-ases-fde-stack") or ""),
            dist_dir=pa_fde_dist,
            archive=_active_archive_for(
                pa_root, "pa-ases-fde-stack", pa_fde_manifest, pa_lock),
            source_version=str(pa_fde_manifest.get("version") or ""),
            runtime_source=pa_fde_dist / "src/pa_ases/delivery_v1.py",
            required_runtime_paths=pa_fde_runtime,
            cache_dir=_find_cache_dir(
                "pa-ases-fde-stack",
                str(pa_fde_manifest.get("version") or ""),
                "src/pa_ases/delivery_v1.py",
            ),
        ),
        "ckrs": _plugin_entry(
            "ckrs",
            str(bindings.get("ckrs") or ""),
            dist_dir=ckrs_dist,
            archive=_active_archive_for(
                ckrs_root, "ckrs", ckrs_manifest, ckrs_lock),
            source_version=str(ckrs_manifest.get("version") or ""),
            runtime_source=ckrs_dist / "scripts/ckrs_runtime/knowledge_v1.py",
            required_runtime_paths=ckrs_runtime,
            cache_dir=_find_cache_dir(
                "ckrs", str(ckrs_manifest.get("version") or ""),
                "scripts/ckrs_runtime/knowledge_v1.py",
            ),
            archive_prefix="",
        ),
    }
    # Lock metadata is part of the live binding, never a decorative copy:
    # manifest/ZIP hashes and child commit/tree/dirty state must agree.
    plugins["ckrs"]["errors"].extend(
        _ckrs_dist_lock_errors(ckrs_dist, ckrs_lock))
    ckrs_archive = Path(str(plugins["ckrs"].get("archive_path") or ""))
    plugins["ckrs"]["errors"].extend(
        _verify_ckrs_archive_lock(ckrs_lock, ckrs_archive))
    locked_pa_zips = pa_lock.get("plugin_zip_sha256") or {}
    for pid in ("pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
        actual_zip = Path(str(plugins[pid].get("archive_path") or ""))
        locked_zip_sha = str(
            locked_pa_zips.get(actual_zip.name)
            or locked_pa_zips.get(f"{pid}.zip")
            or ""
        )
        if locked_zip_sha and (not actual_zip.is_file()
                               or locked_zip_sha != sha256_file(actual_zip)):
            plugins[pid]["errors"].append("LOCK_MISMATCH:PLUGIN_ZIP_SHA256")
    for pid, child_root, child_lock in (
        ("ckrs", ckrs_root, ckrs_lock),
        ("pa-ases-blueprint-compiler", pa_root, pa_lock),
        ("pa-ases-fde-stack", pa_root, pa_lock),
    ):
        if not (child_root / ".git").exists():
            continue
        actual_commit = _git(child_root, "rev-parse", "HEAD")
        actual_tree = _git(child_root, "rev-parse", "HEAD^{tree}")
        lock_prefix = "AES-CKRS" if pid == "ckrs" else "AES-PA-ASES"
        plugin_name = "ckrs" if pid == "ckrs" else pid
        # Both PA plugins share one repo commit; record the key per plugin if
        # present, otherwise use the repo-level source_commit/source_tree.
        expected_commit = str(
            child_lock.get(f"{plugin_name}_commit")
            or child_lock.get("source_commit") or "")
        expected_tree = str(
            child_lock.get(f"{plugin_name}_tree")
            or child_lock.get("source_tree") or "")
        if expected_commit and actual_commit != expected_commit:
            plugins[pid]["errors"].append(
                f"LOCK_MISMATCH:SOURCE_COMMIT:{lock_prefix}")
        if expected_tree and actual_tree != expected_tree:
            plugins[pid]["errors"].append(
                f"LOCK_MISMATCH:SOURCE_TREE:{lock_prefix}")
        plugins[pid]["source_commit"] = actual_commit
        plugins[pid]["source_tree"] = actual_tree
        dirty = _git(child_root, "status", "--porcelain")
        plugins[pid]["source_dirty"] = bool(dirty)
        if dirty:
            plugins[pid]["errors"].append(f"CHILD_REPO_DIRTY:{lock_prefix}")
        release_tag = str(child_lock.get("release_tag") or "")
        if release_tag and not _git(child_root, "tag", "--list", release_tag):
            plugins[pid]["errors"].append(
                f"LOCK_MISMATCH:RELEASE_TAG_MISSING:{release_tag}")
    matrix = {
        "schema_version": 1,
        "kind": "AES_V1_VERSION_MATRIX",
        "workspace_root": str(ws),
        "repo_root": str(repo),
        "aes": aes_entry,
        "plugins": plugins,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    # Git commit/tree metadata changes on every delivery commit while the
    # artifact bytes and live bindings stay identical.  Exclude those volatile
    # fields from the stable matrix digest so audit receipts remain bound to
    # the current artifact state across commits; the commit/tree fields remain
    # visible in the matrix for provenance.
    stable = json.loads(json.dumps(matrix, ensure_ascii=False))
    stable["aes"].pop("commit", None)
    stable["aes"].pop("tree", None)
    matrix["matrix_digest"] = canonical_digest(stable)
    return matrix


def verify_version_matrix(matrix: dict, *, require_release_zip: bool = False) -> list[str]:
    """Return all binding errors without trusting any caller-supplied status."""
    errors: list[str] = []
    if not isinstance(matrix, dict) or matrix.get("kind") != "AES_V1_VERSION_MATRIX":
        return ["MATRIX_INVALID"]
    stable = json.loads(json.dumps(matrix, ensure_ascii=False))
    provided_digest = stable.pop("matrix_digest", None)
    aes_stable = stable.get("aes") if isinstance(stable.get("aes"), dict) else {}
    aes_stable.pop("commit", None)
    aes_stable.pop("tree", None)
    if provided_digest != canonical_digest(stable):
        errors.append("MATRIX_DIGEST_MISMATCH")
    aes = matrix.get("aes") or {}
    if aes.get("version") != aes.get("profile_version"):
        errors.append("BINDING_MISMATCH:AES_VERSION_PROFILE")
    if aes.get("version") != aes.get("lock_version"):
        errors.append("BINDING_MISMATCH:AES_VERSION_LOCK")
    if aes.get("ambp_revision") != aes.get("profile_ambp_revision"):
        errors.append("BINDING_MISMATCH:AMBP_REVISION")
    if require_release_zip:
        if not aes.get("release_zip_sha256") or not aes.get("release_zip_bytes"):
            errors.append("BINDING_MISMATCH:RELEASE_ZIP_MISSING")
        elif aes.get("release_zip_sha256") != sha256_file(aes.get("release_zip", "")):
            errors.append("BINDING_MISMATCH:RELEASE_ZIP_SHA")
    plugins = matrix.get("plugins") or {}
    if set(plugins) != {"pa-ases-blueprint-compiler", "pa-ases-fde-stack", "ckrs"}:
        errors.append("BINDING_MISMATCH:PLUGIN_SET")
    for pid, entry in plugins.items():
        errors.extend(entry.get("errors") or [])
        if entry.get("artifact_kind") == "METADATA_ONLY_CACHE_NOT_RUNTIME":
            # A metadata cache is allowed as an observation, but it can never
            # satisfy the runtime requirement on its own.
            if not entry.get("runtime_source_sha256"):
                errors.append(f"BINDING_MISMATCH:CACHE_NOT_RUNTIME:{pid}")
        if entry.get("declared_version") != entry.get("dist_version"):
            errors.append(f"BINDING_MISMATCH:VERSION:{pid}")
        if entry.get("declared_version") != entry.get("archive_version"):
            errors.append(f"BINDING_MISMATCH:ARCHIVE_BYTES:{pid}")
        if entry.get("required_runtime_paths") and not entry.get("runtime_files_verified"):
            errors.append(f"BINDING_MISMATCH:RUNTIME_FILES:{pid}")
        rs = entry.get("runtime_source")
        dd = entry.get("dist_dir")
        if not rs or not dd or not Path(rs).resolve().is_relative_to(Path(dd).resolve()):
            errors.append(f"BINDING_MISMATCH:RUNTIME_NOT_IN_DIST:{pid}")
    return sorted(set(errors))


def check_live_bindings(repo_root: str | Path, workspace_root: str | Path | None = None,
                        *, require_release_zip: bool = False) -> dict:
    matrix = build_version_matrix(repo_root, workspace_root)
    errors = verify_version_matrix(matrix, require_release_zip=require_release_zip)
    return {
        "schema_version": 1,
        "kind": "AES_V1_LIVE_BINDING_RECEIPT",
        "ok": not errors,
        "status": "PASS" if not errors else "BINDING_MISMATCH",
        "errors": errors,
        "matrix": matrix,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def classify_artifact(plugin_dir: str | Path) -> str:
    """Classify a plugin directory as runtime vs metadata-only cache."""
    p = Path(plugin_dir)
    if not p.is_dir():
        return "MISSING"
    if (p / "scripts").is_dir() or (p / "src").is_dir() or (p / "runtime").is_dir():
        return "RUNTIME_CAPABLE"
    if (p / "plugin.json").is_file():
        return "METADATA_ONLY_CACHE_NOT_RUNTIME"
    return "UNKNOWN"

```

## Current file: AES/src/aes/trust_anchors.py
```
# -*- coding: utf-8 -*-
"""External detached trust anchor verification for AES v1.0.0 r14 full-scope evidence.

The anchor lives outside the candidate repo/snapshot (workspace trust-store) and
is never part of the candidate digest computation.  It pins the trusted
computing base (TCB) code hashes plus contract/candidate/release/execution/
evidence/snapshot identities so a candidate cannot re-seal tampered artifacts
inside its own root.
"""
from __future__ import annotations

import hashlib
import json
import os
import zipfile
from pathlib import Path

from .control_ledger import canonical_digest
from .child_runtime import load_pa_module as _load_pa_module

ANCHOR_ENV = "AES_TRUST_ANCHOR"
DEFAULT_ANCHOR = r"C:\Projects\Agent_Workspace\AES_Workspace\trust-store\r14-anchor.json"
_assure_v1 = _load_pa_module("assure_v1")
SUMMARY_RE = _assure_v1.SUMMARY_RE
ANSI_RE = _assure_v1.ANSI_RE
SUMMARYISH_RE = _assure_v1.SUMMARYISH_RE
_undecorate = _assure_v1._undecorate
pytest_summary_allowed = _assure_v1.pytest_summary_allowed


def anchor_path() -> Path:
    env = os.environ.get(ANCHOR_ENV)
    return Path(env) if env else Path(DEFAULT_ANCHOR)


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


_TEXT_SUFFIXES = {
    ".md", ".json", ".py", ".txt", ".tsv", ".yaml", ".yml", ".ps1", ".toml",
}


def _lf_normalize(data: bytes, suffix: str) -> bytes:
    if suffix.lower() in _TEXT_SUFFIXES:
        return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return data


def _entries_digest(entries: list[dict]) -> str:
    ordered = sorted(entries, key=lambda e: e["path"])
    return hashlib.sha256(
        json.dumps(ordered, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode()
    ).hexdigest()


def zip_plugin_dist_pins(zip_path: str | Path) -> dict:
    """Compute raw and LF-normalized plugin-dist tree pins from shipped ZIP bytes."""
    zp = Path(zip_path)
    raw_entries: list[dict] = []
    lf_entries: list[dict] = []
    with zipfile.ZipFile(zp) as zf:
        names = sorted(n for n in zf.namelist() if not n.endswith("/"))
        for name in names:
            if not name.startswith("aes/"):
                raise ValueError(f"unexpected release member: {name}")
            rel = name[len("aes/"):]
            data = zf.read(name)
            raw_entries.append({"path": rel,
                                "sha256": hashlib.sha256(data).hexdigest()})
            lf = _lf_normalize(data, Path(rel).suffix)
            lf_entries.append({"path": rel,
                               "sha256": hashlib.sha256(lf).hexdigest()})
    return {
        "plugin_dist_tree_digest": _entries_digest(raw_entries),
        "plugin_dist_tree_lf_digest": _entries_digest(lf_entries),
        "file_count": len(raw_entries),
    }


def zip_tcb_pins(zip_path: str | Path, rels: list[str]) -> tuple[dict, dict]:
    """Compute raw and LF-normalized TCB hashes from shipped AES ZIP bytes."""
    raw: dict[str, str] = {}
    lf: dict[str, str] = {}
    with zipfile.ZipFile(zip_path) as zf:
        names = set(zf.namelist())
        for rel in rels:
            member = ("aes/runtime/" + rel) if rel.startswith(("src/", "core/")) \
                else ("aes/" + rel)
            if member not in names:
                raise KeyError(f"TCB member missing from release ZIP: {member}")
            data = zf.read(member)
            raw[rel] = hashlib.sha256(data).hexdigest()
            lf[rel] = hashlib.sha256(_lf_normalize(data, Path(rel).suffix)).hexdigest()
    return raw, lf


def _tree_digest(base: Path) -> str:
    entries = []
    for p in base.rglob("*"):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
            entries.append({"path": p.relative_to(base).as_posix(), "sha256": _sha(p)})
    return _entries_digest(entries)


def release_zip_path(root: str | Path) -> Path:
    """Resolve the current release ZIP from release-pin, confined to root.

    Historical releases remain on disk, so verification must not hardcode the
    first v1.0.0 archive name.  A missing, malformed or unsafe pin resolves to
    a sentinel path inside the root that does not exist, which fails closed.
    """
    rootp = Path(root).resolve()
    pin_p = rootp / "core/release-pin.json"
    if not pin_p.is_file():
        return rootp / "release/__missing_release_pin__.zip"
    try:
        pin = json.loads(pin_p.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return rootp / "release/__invalid_release_pin__.zip"
    if not isinstance(pin, dict) or not isinstance(pin.get("release_zip"), str) \
            or not pin["release_zip"].strip():
        return rootp / "release/__invalid_release_pin__.zip"
    rel = pin["release_zip"].strip()
    candidate = (rootp / rel).resolve()
    try:
        candidate.relative_to(rootp)
    except ValueError:
        return rootp / "release/__unsafe_release_path__.zip"
    return candidate


def verify(anchor: dict, root: str | Path, *, scope_digest: str, oracle_digest: str,
           ledger: dict, ledger_digest_val: str, binding: dict, review,
           require_review: bool, subject_digest: str, cases_sha256: str,
           sources_sha256: str) -> list[str]:
    errors: list[str] = []
    rootp = Path(root).resolve()
    try:
        anchor_path().resolve().relative_to(rootp)
        errors.append("ANCHOR_INSIDE_ROOT")
    except Exception:  # noqa: BLE001
        pass
    if anchor.get("kind") != "AES_EXTERNAL_TRUST_ANCHOR" or anchor.get("schema_version") != 1:
        return ["ANCHOR_SCHEMA_INVALID"]
    anchor_digest = anchor.get("anchor_digest")
    if not isinstance(anchor_digest, str) or canonical_digest(
            {k: v for k, v in anchor.items() if k != "anchor_digest"}
    ) != anchor_digest:
        errors.append("ANCHOR_DIGEST_MISMATCH")
    # 0) reject bytecode caches and symlinked/junction directories anywhere in
    #    the candidate root: Python can load unchecked-hash .pyc even under -B,
    #    and pathlib.rglob does not descend symlink directories.
    try:
        for dirpath, dirnames, filenames in os.walk(rootp, followlinks=False):
            d = Path(dirpath)
            rel_dir = d.relative_to(rootp)
            if ".git" in rel_dir.parts:
                dirnames[:] = []
                continue
            for dn in list(dirnames):
                if dn == ".git":
                    continue
                dp = d / dn
                if dp.is_symlink() or bool(getattr(dp, "is_junction", lambda: False)()):
                    errors.append("ANCHOR_SYMLINK_PRESENT")
                    dirnames.remove(dn)
            if "__pycache__" in rel_dir.parts:
                errors.append("ANCHOR_PYCACHE_PRESENT")
                continue
            for fn in filenames:
                if fn.endswith((".pyc", ".pyo")):
                    errors.append("ANCHOR_PYCACHE_PRESENT")
                    break
    except OSError:
        errors.append("ANCHOR_ROOT_UNREADABLE")
    # 1) TCB code hashes
    tcb = anchor.get("tcb_sha256")
    tcb_lf = anchor.get("tcb_sha256_lf")
    if not isinstance(tcb, dict) or not tcb:
        errors.append("ANCHOR_TCB_MISSING")
    else:
        if not isinstance(tcb_lf, dict) or set(tcb_lf) != set(tcb):
            errors.append("ANCHOR_TCB_MISMATCH:tcb_lf_pin_set")
        zp_for_tcb = release_zip_path(rootp)
        if zp_for_tcb.is_file():
            try:
                zip_raw, zip_lf = zip_tcb_pins(zp_for_tcb, list(tcb))
            except Exception:  # noqa: BLE001
                errors.append("ANCHOR_TCB_MISMATCH:zip_pin")
            else:
                for rel in tcb:
                    if tcb.get(rel) != zip_raw.get(rel) or not isinstance(tcb_lf, dict) \
                            or tcb_lf.get(rel) != zip_lf.get(rel):
                        errors.append("ANCHOR_TCB_MISMATCH:" + str(rel))
        for rel, want in tcb.items():
            p = rootp / rel
            raw_ok = p.is_file() and _sha(p) == want
            lf_ok = False
            if not raw_ok and p.is_file() and isinstance(tcb_lf, dict) \
                    and isinstance(tcb_lf.get(rel), str):
                lf_ok = hashlib.sha256(
                    _lf_normalize(p.read_bytes(), p.suffix)
                ).hexdigest() == tcb_lf[rel]
            if not raw_ok and not lf_ok:
                errors.append("ANCHOR_TCB_MISMATCH:" + str(rel))
    # 2) contract pins
    con = anchor.get("contract") or {}
    for key, val in (("sources_sha256", sources_sha256), ("scope_digest", scope_digest),
                     ("oracle_digest", oracle_digest), ("cases_sha256", cases_sha256),
                     ("plan_digest", binding.get("plan_digest"))):
        if not isinstance(con, dict) or con.get(key) != val:
            errors.append("ANCHOR_CONTRACT_MISMATCH:" + key)
    # 3) candidate subject/build (must equal the anchor, the binding AND the
    #    caller-supplied digest, which must be an actual recomputed tree hash)
    cand = anchor.get("candidate") or {}
    if not isinstance(cand, dict) \
            or cand.get("subject_digest") != binding.get("subject_digest") \
            or cand.get("build_digest") != binding.get("build_digest") \
            or cand.get("subject_digest") != subject_digest \
            or cand.get("build_digest") != subject_digest:
        errors.append("ANCHOR_CANDIDATE_MISMATCH")
    # 4) release ZIP + plugin-dist tree
    rel_a = anchor.get("release") or {}
    zp = release_zip_path(rootp)
    pd = rootp / "plugin-dist/aes"
    if not zp.is_file() or not pd.is_dir():
        errors.append("ANCHOR_RELEASE_MISSING")
    else:
        if not isinstance(rel_a, dict) or rel_a.get("sha256") != _sha(zp) \
                or rel_a.get("bytes") != zp.stat().st_size:
            errors.append("ANCHOR_RELEASE_MISMATCH")
        pin_raw = rel_a.get("plugin_dist_tree_digest") if isinstance(rel_a, dict) else None
        pin_lf = rel_a.get("plugin_dist_tree_lf_digest") if isinstance(rel_a, dict) else None
        pd_raw = _tree_digest(pd)
        if not isinstance(pin_raw, str) or (
                pd_raw != pin_raw
                and not (isinstance(pin_lf, str) and pd_raw == pin_lf)):
            errors.append("ANCHOR_PLUGIN_TREE_MISMATCH")
            variant = None
        else:
            variant = "raw" if pd_raw == pin_raw else "lf"
        try:
            with zipfile.ZipFile(zp) as zf:
                names = {n for n in zf.namelist() if not n.endswith("/")}
                files = [p for p in pd.rglob("*") if p.is_file()
                         and "__pycache__" not in p.parts and p.suffix != ".pyc"]
                if len(names) != len(files):
                    errors.append("ANCHOR_ZIP_TREE_MISMATCH")
                elif variant is None:
                    errors.append("ANCHOR_ZIP_TREE_MISMATCH")
                else:
                    for p in files:
                        rel = "aes/" + p.relative_to(pd).as_posix()
                        if rel not in names:
                            errors.append("ANCHOR_ZIP_TREE_MISMATCH")
                            break
                        expected = zf.read(rel)
                        if variant == "lf":
                            expected = _lf_normalize(expected, p.suffix)
                        if expected != p.read_bytes():
                            errors.append("ANCHOR_ZIP_TREE_MISMATCH")
                            break
        except Exception:  # noqa: BLE001
            errors.append("ANCHOR_ZIP_TREE_MISMATCH")
    # 5) ledger / binding / raw exact set
    led_a = anchor.get("ledger") or {}
    if not isinstance(led_a, dict) \
            or led_a.get("ledger_digest") != ledger_digest_val \
            or led_a.get("binding_digest") != binding.get("binding_digest"):
        errors.append("ANCHOR_LEDGER_MISMATCH")
    raw_dir = rootp / "evidence/r14/full-scope/raw"
    raw_actual = {}
    if raw_dir.is_dir():
        for p in sorted(raw_dir.glob("*.json")):
            raw_actual[p.name] = _sha(p)
    raw_pin = led_a.get("raw") if isinstance(led_a, dict) else None
    if not isinstance(raw_pin, dict) or raw_pin != raw_actual:
        errors.append("ANCHOR_RAW_SET_MISMATCH")
    # 6) evidence pins (exact sha or allowed summary)
    ev = anchor.get("evidence") or {}
    if not isinstance(ev, dict) or not ev:
        errors.append("ANCHOR_EVIDENCE_MISSING")
    else:
        for rel, pin in ev.items():
            p = rootp / rel
            if not p.is_file():
                errors.append("ANCHOR_EVIDENCE_MISSING:" + rel)
                continue
            if isinstance(pin, str):
                if _sha(p) != pin:
                    errors.append("ANCHOR_EVIDENCE_MISMATCH:" + rel)
            elif isinstance(pin, dict) and isinstance(pin.get("allowed_summaries"), list):
                txt = p.read_text(encoding="utf-8", errors="replace")
                if not pytest_summary_allowed(txt, pin["allowed_summaries"]):
                    errors.append("ANCHOR_EVIDENCE_MISMATCH:" + rel)
            else:
                errors.append("ANCHOR_EVIDENCE_INVALID:" + rel)
    # 7) snapshot digest / manifest bytes / REVIEW-BRIEF bytes.
    #    The root layout is declared explicitly in the anchor (root_mode) and
    #    is NEVER inferred from deletable marker files or a .git directory, so
    #    removing harness files (or creating .git) cannot switch to a weaker
    #    fallback layout.
    snap = anchor.get("snapshot") or {}
    mode = anchor.get("root_mode")
    if mode not in ("snapshot", "repo"):
        errors.append("ANCHOR_ROOT_MODE_INVALID")
    if not isinstance(snap, dict) or not snap.get("snapshot_digest") \
            or not snap.get("manifest_sha256") or not snap.get("brief_sha256"):
        errors.append("ANCHOR_SNAPSHOT_MISSING")
    elif mode == "snapshot":
        # Immutable snapshot: MANIFEST.json, snapshot-MANIFEST.json and
        # REVIEW-BRIEF.json MUST exist at root with the pinned bytes.  `.git`
        # is ignored (temp-copy test reproduction may synthetic-init git) but
        # it can never weaken this requirement.
        for rel in ("MANIFEST.json", "snapshot-MANIFEST.json"):
            p = rootp / rel
            if not p.is_file():
                errors.append("ANCHOR_SNAPSHOT_HARNESS_MISSING:" + rel)
            elif _sha(p) != snap.get("manifest_sha256"):
                errors.append("ANCHOR_SNAPSHOT_HARNESS_MISMATCH:" + rel)
        brief = rootp / "REVIEW-BRIEF.json"
        if not brief.is_file():
            errors.append("ANCHOR_SNAPSHOT_HARNESS_MISSING:REVIEW-BRIEF.json")
        elif _sha(brief) != snap.get("brief_sha256"):
            errors.append("ANCHOR_SNAPSHOT_HARNESS_MISMATCH:REVIEW-BRIEF.json")
        man = rootp / "MANIFEST.json"
        if man.is_file():
            try:
                md = json.loads(man.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                md = None
            if not isinstance(md, dict) \
                    or md.get("snapshot_digest") != snap.get("snapshot_digest"):
                errors.append("ANCHOR_SNAPSHOT_MISMATCH")
    elif mode == "repo":
        # Source-workspace (repo root) layout used only by finalize / mission
        # E2E after FSAR ACCEPT.  It requires a real .git, forbids root-level
        # snapshot harness files (so the repo cannot impersonate a snapshot),
        # and validates the pinned evidence copy of the frozen manifest.
        if not (rootp / ".git").exists():
            errors.append("ANCHOR_ROOT_MODE_VIOLATION:repo_missing_git")
        for rel in ("MANIFEST.json", "snapshot-MANIFEST.json", "REVIEW-BRIEF.json"):
            if (rootp / rel).exists():
                errors.append("ANCHOR_ROOT_MODE_VIOLATION:repo_has_root_harness:" + rel)
        sm = rootp / "evidence/r14/full-scope/snapshot-MANIFEST.json"
        if not sm.is_file():
            errors.append("ANCHOR_SNAPSHOT_MANIFEST_MISSING")
        else:
            if _sha(sm) != snap.get("manifest_sha256"):
                errors.append("ANCHOR_SNAPSHOT_MANIFEST_MISMATCH")
            try:
                md = json.loads(sm.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                md = None
            if not isinstance(md, dict) \
                    or md.get("snapshot_digest") != snap.get("snapshot_digest"):
                errors.append("ANCHOR_SNAPSHOT_MISMATCH")
    if isinstance(review, dict) and review.get("snapshot_digest") is not None \
            and isinstance(snap, dict) and snap.get("snapshot_digest") is not None \
            and review.get("snapshot_digest") != snap.get("snapshot_digest"):
        errors.append("ANCHOR_SNAPSHOT_MISMATCH")
    # 8) review seal (finalize / verify_accept time)
    rv = anchor.get("review")
    if require_review:
        if not isinstance(rv, dict) or not rv.get("review_digest"):
            errors.append("ANCHOR_REVIEW_PIN_MISSING")
        elif not isinstance(review, dict) or review.get("review_digest") != rv.get("review_digest") \
                or review.get("raw_sha256") != rv.get("raw_sha256") \
                or review.get("reviewer_context_id") != rv.get("reviewer_context_id"):
            errors.append("ANCHOR_REVIEW_MISMATCH")
        elif review.get("review_digest") != canonical_digest(
                {k: v for k, v in review.items() if k != "review_digest"}):
            errors.append("ANCHOR_REVIEW_DIGEST_INVALID")
    return sorted(set(errors))

```

## Current file: AES/evidence/v1/process/scripts/build_anchor_v1.py
```
#!/usr/bin/env python3
"""Build external detached trust anchor for r14 full-scope finalize/E2E."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace").resolve()
AES = WS / "AES"
sys.path.insert(0, str(AES / "src"))

from aes import full_scope, trust_anchors  # noqa: E402
from aes.control_ledger import canonical_digest  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    fs = AES / "evidence/r14/full-scope"
    scope = json.loads((AES / "AMBP/full_scope/scope.json").read_text(encoding="utf-8"))
    oracle = json.loads((AES / "AMBP/full_scope/oracle-lock.json").read_text(encoding="utf-8"))
    ledger = json.loads((fs / "ledger.json").read_text(encoding="utf-8"))
    binding = json.loads((fs / "binding.json").read_text(encoding="utf-8"))
    review = json.loads((fs / "fsar-review.json").read_text(encoding="utf-8"))
    snap = json.loads((fs / "snapshot-MANIFEST.json").read_text(encoding="utf-8"))
    subj, _ = full_scope._subject_from_root(AES)
    zp = trust_anchors.release_zip_path(AES)
    if not zp.is_file():
        raise SystemExit(f"current release ZIP missing: {zp}")
    tcb_files = [f"src/aes/{p.name}" for p in sorted((AES / "src/aes").glob("*.py"))]
    tcb_files += ["scripts/full_scope_gate.py", "scripts/secret_scan.py"]
    # Derive TCB and plugin-dist pins from the shipped release ZIP bytes,
    # never from the author's Windows working tree.
    tcb, tcb_lf = trust_anchors.zip_tcb_pins(zp, tcb_files)
    release_pins = trust_anchors.zip_plugin_dist_pins(zp)
    raw = {p.name: sha(p) for p in sorted((fs / "raw").glob("*.json"))}
    evidence_pins = {}
    for rel in (
        "evidence/r14/full-scope/fsar-review.json",
        "evidence/r14/full-scope/fsar-review-raw.md",
        "evidence/r14/capability-routing-decisions.json",
        "evidence/r14/loop-audit.json",
        "evidence/r12/loop-audit.json",
        "evidence/r12/secret-scan.json",
        "evidence/r12/install-probe.json",
        "evidence/r12/capability-routing-decisions.json",
        "evidence/v1/security/secret-scan.json",
        "evidence/v1/delivery/install-readback.json",
        "evidence/v1/delivery/remote-readback.json",
        "evidence/v1/audits/final-gate.json",
        "evidence/v1/review/review.json",
    ):
        if (AES / rel).is_file():
            evidence_pins[rel] = sha(AES / rel)
    ev_r12_aes = AES / "evidence/r12/pytest-aes.txt"
    if ev_r12_aes.is_file():
        evidence_pins["evidence/r12/pytest-aes.txt"] = {
            "allowed_summaries": [
                "271 passed, 3 skipped", "272 passed, 3 skipped",
                "272 passed, 2 skipped", "274 passed, 3 skipped",
                "275 passed, 2 skipped", "276 passed, 3 skipped",
                "277 passed, 2 skipped",
            ]
        }
    for sub in ("evidence/r14/capabilities", "evidence/r14/dogfood"):
        d = AES / sub
        if d.is_dir():
            for p in sorted(d.rglob("*")):
                if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                    evidence_pins[p.relative_to(AES).as_posix()] = sha(p)
    anchor = {
        "schema_version": 1,
        "kind": "AES_EXTERNAL_TRUST_ANCHOR",
        "root_mode": "repo",
        "revision": "2026.12.23-r14",
        "product_version": "1.0.0",
        "tcb_sha256": tcb,
        "tcb_sha256_lf": tcb_lf,
        "contract": {
            "sources_sha256": scope["source_manifest_sha256"],
            "scope_digest": full_scope.scope_digest(scope),
            "oracle_digest": full_scope.oracle_digest(oracle),
            "cases_sha256": sha(AES / "AMBP/acceptance/cases.tsv"),
            "plan_digest": binding["plan_digest"],
        },
        "candidate": {
            "subject_digest": subj,
            "build_digest": subj,
        },
        "release": {
            "sha256": sha(zp),
            "bytes": zp.stat().st_size,
            "plugin_dist_tree_digest": release_pins["plugin_dist_tree_digest"],
            "plugin_dist_tree_lf_digest": release_pins["plugin_dist_tree_lf_digest"],
        },
        "ledger": {
            "ledger_digest": full_scope.ledger_digest(ledger),
            "binding_digest": binding["binding_digest"],
            "raw": raw,
        },
        "evidence": evidence_pins,
        "snapshot": {
            "snapshot_digest": snap["snapshot_digest"],
            "manifest_sha256": sha(fs / "snapshot-MANIFEST.json"),
            "brief_sha256": sha(fs / "fsar-review-raw.md"),
        },
        "review": {
            "review_digest": review["review_digest"],
            "raw_sha256": review["raw_sha256"],
            "reviewer_context_id": review["reviewer_context_id"],
        },
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    anchor["anchor_digest"] = canonical_digest(anchor)
    out = WS / "trust-store/r14-anchor.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(anchor, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"anchor": str(out), "root_mode": "repo", "tcb_files": len(tcb),
                      "raw_files": len(raw), "evidence_pins": len(evidence_pins)},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

```

## Current file: AES/tests/test_binding_ckrs_archive_pin.py
```
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from aes import binding_v1


def test_ckrs_archive_pin_rejects_tampered_bytes_and_missing_pin(tmp_path):
    archive = tmp_path / "ckrs.zip"
    archive.write_bytes(b"original-archive-bytes")
    lock = {
        "plugin_archive_sha256": binding_v1.sha256_file(archive),
        "plugin_archive_bytes": archive.stat().st_size,
    }
    assert binding_v1._verify_ckrs_archive_lock(lock, archive) == []

    archive.write_bytes(b"tampered-archive-bytes-longer")
    errors = binding_v1._verify_ckrs_archive_lock(lock, archive)
    assert "LOCK_MISMATCH:CKRS_ARCHIVE_SHA256" in errors
    assert "LOCK_MISMATCH:CKRS_ARCHIVE_BYTES" in errors

    assert "LOCK_MISSING:CKRS_ARCHIVE_SHA256" in (
        binding_v1._verify_ckrs_archive_lock({}, archive))
    assert "LOCK_MISSING:CKRS_ARCHIVE_BYTES" in (
        binding_v1._verify_ckrs_archive_lock(
            {"plugin_archive_sha256": binding_v1.sha256_file(archive)}, archive))
    assert "ARCHIVE_MISSING:ckrs" in (
        binding_v1._verify_ckrs_archive_lock(lock, tmp_path / "missing.zip"))


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _ckrs_dist_fixture(tmp_path):
    raw = tmp_path / "ckrs_raw"
    lf = tmp_path / "ckrs_lf"
    files = {
        "plugin.json": b'{\r\n  "name": "ckrs",\r\n  "version": "0.7.0"\r\n}\r\n',
        "README.md": b"# CKRS\r\n\r\nline\r\n",
        "scripts/ckrs_runtime/__init__.py": b"VALUE = 1\r\n",
    }
    for rel, data in files.items():
        _write(raw / rel, data)
        _write(lf / rel, data.replace(b"\r\n", b"\n").replace(b"\r", b"\n"))
    lock = {
        "plugin_manifest_sha256": binding_v1.sha256_file(raw / "plugin.json"),
        "plugin_manifest_lf_sha256": binding_v1.sha256_file(lf / "plugin.json"),
        "plugin_tree_sha256": binding_v1.ckrs_tree_digest(raw),
        "plugin_tree_lf_sha256": binding_v1.ckrs_tree_digest(lf),
    }
    return raw, lf, lock


def test_ckrs_dist_lock_accepts_exact_raw_or_lf_tree_only(tmp_path):
    raw, lf, lock = _ckrs_dist_fixture(tmp_path)
    assert binding_v1._ckrs_dist_lock_errors(raw, lock) == []
    assert binding_v1._ckrs_dist_lock_errors(lf, lock) == []

    # Mixed line endings are neither the pinned raw tree nor the pinned LF tree.
    mixed = tmp_path / "ckrs_mixed"
    for src in raw.rglob("*"):
        if not src.is_file():
            continue
        rel = src.relative_to(raw)
        data = src.read_bytes()
        if rel.as_posix() == "README.md":
            data = data.replace(b"\r\n", b"\n")
        _write(mixed / rel, data)
    assert "LOCK_MISMATCH:CKRS_PLUGIN_TREE" in (
        binding_v1._ckrs_dist_lock_errors(mixed, lock))

    # Missing second-variant pins or missing original pins fail closed.
    no_lf = dict(lock)
    no_lf.pop("plugin_manifest_lf_sha256")
    no_lf.pop("plugin_tree_lf_sha256")
    errors = binding_v1._ckrs_dist_lock_errors(raw, no_lf)
    assert "LOCK_MISSING:CKRS_MANIFEST_LF_SHA256" in errors
    assert "LOCK_MISSING:CKRS_PLUGIN_TREE_LF" in errors
    no_raw = dict(lock)
    no_raw.pop("plugin_manifest_sha256")
    no_raw.pop("plugin_tree_sha256")
    errors = binding_v1._ckrs_dist_lock_errors(lf, no_raw)
    assert "LOCK_MISSING:CKRS_MANIFEST_SHA256" in errors
    assert "LOCK_MISSING:CKRS_PLUGIN_TREE" in errors

    # Unknown extra file and content tamper both fail.
    extra = tmp_path / "ckrs_extra"
    import shutil
    shutil.copytree(raw, extra)
    _write(extra / "unknown.txt", b"unknown\n")
    assert "LOCK_MISMATCH:CKRS_PLUGIN_TREE" in (
        binding_v1._ckrs_dist_lock_errors(extra, lock))
    _write(raw / "README.md", b"# CKRS\r\n\r\ntampered\r\n")
    assert "LOCK_MISMATCH:CKRS_PLUGIN_TREE" in (
        binding_v1._ckrs_dist_lock_errors(raw, lock))
    _write(raw / "plugin.json", b'{"version":"0.7.0"}\r\n')
    errors = binding_v1._ckrs_dist_lock_errors(raw, lock)
    assert "LOCK_MISMATCH:CKRS_MANIFEST_SHA256" in errors
    assert "LOCK_MISMATCH:CKRS_PLUGIN_TREE" in errors

```

## Current file: AES/tests/test_anchor_shipped_bytes_lf.py
```
"""Anchor release pins must come from shipped ZIP bytes and support LF normalization."""
from __future__ import annotations

import copy
import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from aes import trust_anchors
from aes.control_ledger import canonical_digest

TEXT = {".md", ".json", ".py", ".txt", ".tsv", ".yaml", ".yml", ".ps1", ".toml"}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _lf(data: bytes, suffix: str) -> bytes:
    if suffix.lower() in TEXT:
        return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return data


def _fixture(tmp_path: Path, *, lf: bool):
    entries = {
        "aes/README.md": b"# AES\r\n\r\nline\r\n",
        "aes/plugin.json": b'{\r\n  "version": "1.0.0"\r\n}\r\n',
        "aes/runtime/AMBP/acceptance/cases.tsv": b"id\tstatus\r\n1\tok\r\n",
        "aes/runtime/src/aes/tcb.py": b"VALUE = 1\r\n",
    }
    root = tmp_path / "root"
    (root / ".git").mkdir(parents=True)
    zp = root / "release/aes-test.zip"
    zp.parent.mkdir(parents=True)
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in sorted(entries.items()):
            zf.writestr(name, data)
    for name, data in entries.items():
        rel = name[len("aes/"):]
        data = _lf(data, Path(rel).suffix) if lf else data
        _write(root / "plugin-dist/aes" / rel, data)
    tcb_data = entries["aes/runtime/src/aes/tcb.py"]
    _write(root / "src/aes/tcb.py", _lf(tcb_data, ".py") if lf else tcb_data)
    raw_dir = root / "evidence/r14/full-scope/raw"
    _write(raw_dir / "AC-AES-1.json", b"{}\n")
    evidence = b"evidence\r\n"
    _write(root / "evidence/example.txt", evidence)
    snap_bytes = json.dumps({"snapshot_digest": "snap-digest"}).encode() + b"\n"
    snap = root / "evidence/r14/full-scope/snapshot-MANIFEST.json"
    _write(snap, snap_bytes)
    _write(root / "core/release-pin.json",
           json.dumps({"release_zip": "release/aes-test.zip"}).encode())

    tcb, tcb_lf = trust_anchors.zip_tcb_pins(zp, ["src/aes/tcb.py"])
    pins = trust_anchors.zip_plugin_dist_pins(zp)
    assert pins["file_count"] == len(entries)
    anchor = {
        "schema_version": 1,
        "kind": "AES_EXTERNAL_TRUST_ANCHOR",
        "root_mode": "repo",
        "tcb_sha256": tcb,
        "tcb_sha256_lf": tcb_lf,
        "contract": {
            "sources_sha256": "sources",
            "scope_digest": "scope",
            "oracle_digest": "oracle",
            "cases_sha256": "cases",
            "plan_digest": "plan",
        },
        "candidate": {
            "subject_digest": "subject",
            "build_digest": "subject",
        },
        "release": {
            "sha256": _sha(zp.read_bytes()),
            "bytes": zp.stat().st_size,
            "plugin_dist_tree_digest": pins["plugin_dist_tree_digest"],
            "plugin_dist_tree_lf_digest": pins["plugin_dist_tree_lf_digest"],
        },
        "ledger": {
            "ledger_digest": "ledger-digest",
            "binding_digest": "binding-digest",
            "raw": {"AC-AES-1.json": _sha(b"{}\n")},
        },
        "evidence": {"evidence/example.txt": _sha(evidence)},
        "snapshot": {
            "snapshot_digest": "snap-digest",
            "manifest_sha256": _sha(snap_bytes),
            "brief_sha256": "b" * 64,
        },
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    anchor["anchor_digest"] = canonical_digest(anchor)
    return root, zp, anchor, pins


def _verify(anchor, root, tmp_path, monkeypatch):
    ap = tmp_path / "external-anchor.json"
    _write(ap, json.dumps(anchor).encode())
    monkeypatch.setenv("AES_TRUST_ANCHOR", str(ap))
    binding = {
        "plan_digest": "plan",
        "subject_digest": "subject",
        "build_digest": "subject",
        "binding_digest": "binding-digest",
    }
    return trust_anchors.verify(
        anchor, root,
        scope_digest="scope",
        oracle_digest="oracle",
        ledger={},
        ledger_digest_val="ledger-digest",
        binding=binding,
        review=None,
        require_review=False,
        subject_digest="subject",
        cases_sha256="cases",
        sources_sha256="sources",
    )


@pytest.mark.parametrize("variant", ["raw", "lf"])
def test_anchor_verify_accepts_raw_and_lf_tree_from_zip_bytes(
        tmp_path, monkeypatch, variant):
    root, zp, anchor, pins = _fixture(tmp_path, lf=(variant == "lf"))
    if variant == "lf":
        assert trust_anchors._tree_digest(root / "plugin-dist/aes") == \
            pins["plugin_dist_tree_lf_digest"]
        assert trust_anchors._tree_digest(root / "plugin-dist/aes") != \
            pins["plugin_dist_tree_digest"]
    assert _verify(anchor, root, tmp_path, monkeypatch) == []


def test_anchor_verify_rejects_mixed_tampered_and_unknown_trees(
        tmp_path, monkeypatch):
    root, zp, anchor, _pins = _fixture(tmp_path, lf=True)
    assert _verify(anchor, root, tmp_path, monkeypatch) == []

    # Mixed line endings in one file are not an exact raw or LF variant.
    readme = root / "plugin-dist/aes/README.md"
    readme.write_bytes(readme.read_bytes().replace(b"\n", b"\r\n"))
    errors = _verify(anchor, root, tmp_path, monkeypatch)
    assert "ANCHOR_PLUGIN_TREE_MISMATCH" in errors
    assert "ANCHOR_ZIP_TREE_MISMATCH" in errors
    readme.write_bytes(readme.read_bytes().replace(b"\r\n", b"\n"))
    assert _verify(anchor, root, tmp_path, monkeypatch) == []

    # Unknown extra file.
    extra = root / "plugin-dist/aes/extra.txt"
    extra.write_bytes(b"extra\n")
    errors = _verify(anchor, root, tmp_path, monkeypatch)
    assert "ANCHOR_PLUGIN_TREE_MISMATCH" in errors
    assert "ANCHOR_ZIP_TREE_MISMATCH" in errors
    extra.unlink()
    assert _verify(anchor, root, tmp_path, monkeypatch) == []

    # Tampered TCB content fails even when line endings are normalized.
    tcb = root / "src/aes/tcb.py"
    tcb.write_bytes(b"VALUE = 2\n")
    errors = _verify(anchor, root, tmp_path, monkeypatch)
    assert "ANCHOR_TCB_MISMATCH:src/aes/tcb.py" in errors
    tcb.write_bytes(b"VALUE = 1\n")
    assert _verify(anchor, root, tmp_path, monkeypatch) == []

    # LF variant must not pass if the LF pin is absent.
    no_lf = copy.deepcopy(anchor)
    no_lf["release"].pop("plugin_dist_tree_lf_digest")
    errors = _verify(no_lf, root, tmp_path, monkeypatch)
    assert "ANCHOR_PLUGIN_TREE_MISMATCH" in errors
    no_tcb_lf = copy.deepcopy(anchor)
    no_tcb_lf.pop("tcb_sha256_lf")
    errors = _verify(no_tcb_lf, root, tmp_path, monkeypatch)
    assert "ANCHOR_TCB_MISMATCH:src/aes/tcb.py" in errors

    # Tampered release ZIP bytes fail the release pin.
    zp.write_bytes(zp.read_bytes() + b"tamper")
    errors = _verify(anchor, root, tmp_path, monkeypatch)
    assert "ANCHOR_RELEASE_MISMATCH" in errors

    # Any anchor field tamper invalidates its own digest (raw pin tamper is
    # caught even when the LF pin remains valid).
    bad_anchor = copy.deepcopy(anchor)
    bad_anchor["release"]["plugin_dist_tree_digest"] = "0" * 64
    errors = _verify(bad_anchor, root, tmp_path, monkeypatch)
    assert "ANCHOR_DIGEST_MISMATCH" in errors

    # Even with a re-sealed anchor digest, TCB raw/LF pins must equal the
    # shipped ZIP's recomputed pins.
    bad_tcb = copy.deepcopy(anchor)
    bad_tcb["tcb_sha256"]["src/aes/tcb.py"] = "0" * 64
    bad_tcb["anchor_digest"] = canonical_digest(
        {k: v for k, v in bad_tcb.items() if k != "anchor_digest"})
    errors = _verify(bad_tcb, root, tmp_path, monkeypatch)
    assert "ANCHOR_TCB_MISMATCH:src/aes/tcb.py" in errors
    bad_tcb_lf = copy.deepcopy(anchor)
    bad_tcb_lf["tcb_sha256_lf"]["src/aes/tcb.py"] = "0" * 64
    bad_tcb_lf["anchor_digest"] = canonical_digest(
        {k: v for k, v in bad_tcb_lf.items() if k != "anchor_digest"})
    errors = _verify(bad_tcb_lf, root, tmp_path, monkeypatch)
    assert "ANCHOR_TCB_MISMATCH:src/aes/tcb.py" in errors

```

## Pre-review targeted tests output (round 10)
```
........................................................................ [ 94%]
....                                                                     [100%]
76 passed in 24.78s

```

## r10-doctor-raw
```json
{
  "ok": true,
  "ckrs_live_binding": {
    "ok": true,
    "status": "VERIFIED_READBACK",
    "tree_variant": "LF_NORMALIZED_OFFICIAL_ZIP",
    "obs_version": "0.7.0",
    "obs_plugin_tree_sha256": "4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb",
    "expected_version": "0.7.0",
    "expected_plugin_tree_sha256": "266f35a8d579ba48bb667f7e7101d6f627ef1852d0e895259edb031995924f7b",
    "expected_plugin_tree_lf_sha256": "4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb",
    "runtime_dependency_on_pa_ases": false,
    "basis": "CLI_VERSION_AND_TREE_READBACK_NOT_ATTESTATION"
  },
  "v1_live_bindings": {
    "ok": true,
    "status": "PASS",
    "errors": [],
    "matrix_digest": "66818ec6fce93375c6ef764b95c5cc308a1f96e232c69f5986f20f5966391d8e"
  }
}
```

## r10-doctor-lf
```json
{
  "ok": true,
  "ckrs_live_binding": {
    "ok": true,
    "status": "VERIFIED_READBACK",
    "tree_variant": "LF_NORMALIZED_OFFICIAL_ZIP",
    "obs_version": "0.7.0",
    "obs_plugin_tree_sha256": "4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb",
    "expected_version": "0.7.0",
    "expected_plugin_tree_sha256": "266f35a8d579ba48bb667f7e7101d6f627ef1852d0e895259edb031995924f7b",
    "expected_plugin_tree_lf_sha256": "4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb",
    "runtime_dependency_on_pa_ases": false,
    "basis": "CLI_VERSION_AND_TREE_READBACK_NOT_ATTESTATION"
  },
  "v1_live_bindings": {
    "ok": true,
    "status": "PASS",
    "errors": [],
    "matrix_digest": "b830da3758bfd6a9c66143fb9b18fad3874ccb9594db1c7663dfc8738e79c350"
  }
}
```

## Original REVIEW-REQUEST
# Fresh Independent FSAR Review Request (Round 10 — split-workspace LF dual-variant + shipped-bytes anchor)

You are a NEW fresh, independent, read-only FSAR reviewer. You did not author or repair this subject and did not participate in earlier rounds. Do NOT modify anything under the workspace `AES/`, `AES-CKRS/`, or `AES-PA-ASES/` trees, and do not run finalization or write evidence there. Your only writable outputs are `fsar-raw.md` and `reviewer-output.json` in this lane directory.

## Frozen subject identity (verify independently)
- Workspace: `C:\Projects\Agent_Workspace\AES_Workspace`
- Subject: `AES/` working tree (pre-commit), build `loop1-20261224`, revision `2026.12.23-r14`
- Expected `subject_digest`: `ae4665ae6dc6e17ef2d6e47dfd0fffd86bdcb5fd8affb3e5257ae236b9e332fe` (339 files)
- Expected `plan_digest`: `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1`
- Expected `scope_digest`: `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759`
- Expected `oracle_digest`: `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9`
- AES ZIP: `release/aes-1.0.0-loop1-20261224-plugin.zip`, sha256 `3c8f7f033071a0051f7b1e42c47c9276ce82bb3f98cd25d1d73e7ad32af89a92`, 839427 bytes, 151 files
- CKRS GPT Chat ZIP (unchanged): `bad94f3e4a4dabe1a15c8c140c6f8c0a318356b8692fbc7b1b1f0a633ae31062`, 267144 bytes, 58 files, plugin.json at ZIP root
- PA Blueprint Compiler `dbd3ae6d…` (147563 bytes) / FDE Stack `900a0788…` (149091 bytes); child repos clean
- Maker context `main-aes-v1`; plan revision 13

## Defect audited and repaired
Main `1d64a46b` had two remaining LF gaps after the earlier CKRS doctor fix:
1. `binding_v1` still compared only author CRLF pins (`LOCK_MISMATCH:CKRS_MANIFEST_SHA256` / `LOCK_MISMATCH:CKRS_PLUGIN_TREE`) when the official LF CKRS ZIP was extracted into a split workspace.
2. The external trust anchor still used author working-tree TCB/plugin-dist fingerprints, so LF-normalized AES plugin-dist failed loop status (`ANCHOR_PLUGIN_TREE_MISMATCH` / `ANCHOR_ZIP_TREE_MISMATCH`).

Repairs in this subject:
- `core/AES.lock.json`: adds `plugin_manifest_lf_sha256` alongside existing raw/LF tree pins.
- `src/aes/binding_v1.py`: `_ckrs_dist_lock_errors` requires both raw and LF pins and accepts only exact pinned CRLF or exact pinned LF-normalized CKRS manifest/tree. Missing pins, mixed line endings, unknown extra files and tampering fail closed.
- `src/aes/trust_anchors.py`: adds `_entries_digest`, `zip_plugin_dist_pins`, `zip_tcb_pins`, LF normalization for `.md/.json/.py/.txt/.tsv/.yaml/.yml/.ps1/.toml`; `_tree_digest` uses the same exact-path ordering as ZIP pins (fixing a Windows case-insensitive Path sort mismatch); `verify()` now validates `anchor_digest` itself (`ANCHOR_DIGEST_MISMATCH`) and cross-checks every anchor TCB raw/LF pin against pins recomputed from the shipped release ZIP (`ANCHOR_TCB_MISMATCH` on mismatch, even with a re-sealed anchor digest); it accepts TCB raw or exact LF-normalized file, and whole-tree raw or whole-tree LF plugin-dist only when ZIP member bytes match; mixed/unknown/tamper fail closed.
- `evidence/v1/process/scripts/build_anchor_v1.py`: derives TCB raw/LF and plugin-dist raw/LF pins directly from shipped release ZIP bytes, not the author tree.
- Tests: `tests/test_binding_ckrs_archive_pin.py` expanded; new `tests/test_anchor_shipped_bytes_lf.py` covers raw/LF positive, mixed tree, unknown file, TCB/plugin-dist/ZIP tamper, missing LF pins, anchor-field/anchor_digest tamper detection, and re-sealed TCB raw/LF pin mismatch detection against shipped ZIP bytes.
- Docs: `README.md`, `AGENTS.md`, `RELEASE-v1.0.0.md`, `HANDOFF.md`, `CLOSEOUT.md` updated for the fix and additive `v1.0.0-loop1-20261224-r2` release plan (historical loop1 Release/tag bytes remain untouched).

## Pre-finalization ordering (important)
Current full-scope ledger/binding/fsar-review/final-gate/manifest/anchor are STALE because the subject changed; this is expected before Main runs package/finalize after your ACCEPT. Do NOT treat stale artifacts as current and do NOT require `aes loop status` or full-scope acceptance tests to pass before finalization. Verify code/tests/ZIP/doctor and report ordering honestly. Main will rebuild snapshot, ledger, binding, review, final-gate, manifest, acceptance, Mission E2E and anchor after ACCEPT.

## Review scope
1. Independently recompute subject digest/count, plan, scope, oracle; verify zero `__pycache__`/`.pyc` under AES; verify release ZIP sha/bytes/files and SHA256SUMS; verify ZIP member bytes match `plugin-dist/aes` raw and confirm raw/LF anchor pin functions.
2. Inspect `binding_v1._ckrs_dist_lock_errors` and `trust_anchors.verify` for fail-closed exactness: only pinned raw or pinned whole-LF variants accepted; mixed/unknown/tamper/missing pin fails; TCB raw/LF exact; no author-tree fallback. Check `build_anchor_v1.py` really uses ZIP bytes.
3. Run read-only/bytecode-free tests with `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`, `PYTHONPATH=<AES>/src`, `python -B -m pytest -q -p no:cacheprovider --basetemp=<lane>/...`:
   - AES: `tests/test_binding_ckrs_archive_pin.py tests/test_anchor_shipped_bytes_lf.py tests/test_cli_and_isolation.py tests/test_profile_contract.py tests/test_vnext_runtime.py tests/test_dag_scope_audit.py tests/test_security_scan_hardening.py tests/test_bundle_gate_fail_closed.py tests/test_round_guard.py v1/tests/test_inner_chain_runtime_resolution.py v1/tests/test_state_machine_scope_lease_deadlock.py`
   - Doctor read-only on workspace: `python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs`
   - Optional spot-check split workspace doctor built under `<lane>/split-*` from official ZIPs via `research/aes-fullstack-1.0.0-split-lf-loop-2026-12-24/scripts/build_split_workspace.py` (raw and `--lf-normalize-aes-dist`); pre-finalization loop status may remain stale by ordering, but doctor must pass both.
4. Check docs claims do not overclaim finalization/release/attestation; claim ceiling stays TEST_ENV_ONLY and host_authenticity_verified false.

## Required outputs in this lane
1. `fsar-raw.md` — full report with independent commands/results, findings, axes, verdict, claim ceiling.
2. `reviewer-output.json` exact schema:
```json
{
  "schema_version": 1,
  "kind": "AES_V1_REVIEWER_OUTPUT",
  "profile": "FSAR",
  "reviewer_context_id": "fresh-fsar-split-lf-round10-2026-12-24",
  "maker_context_id": "main-aes-v1",
  "verdict": "ACCEPT or REJECT",
  "blocking_findings": [],
  "advisory_findings": [],
  "subject_digest": "ae4665ae6dc6e17ef2d6e47dfd0fffd86bdcb5fd8affb3e5257ae236b9e332fe",
  "plan_digest": "4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1",
  "oracle_digest": "5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9",
  "raw_ref": "evidence/v1/review/fsar-raw.md",
  "raw_sha256": "<sha256 of your final fsar-raw.md>",
  "claim_ceiling": "TEST_ENV_ONLY",
  "host_authenticity_verified": false,
  "axes": [{"axis": "identity_and_digests", "status": "PASS", "note": "..."}]
}
```
`raw_sha256` MUST equal sha256 of the final `fsar-raw.md`. Verdict must be REJECT if any blocking finding remains.

