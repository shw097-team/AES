# AES 全棧／全內鏈完整可執行修復方案

**交付定位：** 本文件與 `handoff/` 是可直接交給新 SESSION 施工的完整方案；AMBP r15 產物是 **`FROZEN_CANDIDATE_FOR_HANDOFF`** 候選（見 `../CANDIDATE-FREEZE.md`），不是 canonical product AMBP，未套用任何產品 repo。它把前兩輪 RCA 的全部剩餘問題轉成 additive AMBP r15 規格、可編譯 bundle、file-level change units、exact-set Oracle、可重跑 harness、安裝/cache/remote/rollback 步驟與新 SESSION runbook。

> **注意：** 本輪是研究／規格／驗證方案交付，不是把產品標成已修好。真正的施工、fresh review、release 與 remote publication 仍由新 SESSION 依 runbook 執行；需 Owner 簽署 r15 授權（及另行 release grant 才能推送 child remote）。

---

## 1. 方案完整性摘要

| 項目 | 結果 |
|---|---|
| Consolidated gaps | **18**（P0=10、P1=7、P2=1） |
| Additive AMBP REQ | **16**（`REQ-AES-131`..`REQ-AES-146`） |
| Additive tasks | **17**（`T209`..`T225`） |
| Additive acceptance cases | **48**（每 REQ positive／negative／audit 各 1） |
| AMBP total | **146 REQ／225 DAG／276 AC**（r14 130/208/228 完整保留） |
| Candidate bundle | 6-member valid bundle；compile exit 0、bundle-info exit 0、validate PASS |
| bundle digest | `fac3badc26d912d6540c8b7bfd6351cddda8c28e9f359001628bae5c77bfdf43` |
| content digest | `36566c2042dce0c0ab983dff66f4d36e20aea70e5e6b1143a76edbe2d7aa832a` |
| Implementation change units | **16**（CU-01..16；含檔案、依賴、負測、rollback） |
| Exact-set Oracle | **25 required cases**（`R-01`..`R-25`）；15 個 negative mutants + explicit no-grant HOLD positive |
| Harness baseline | **RED**：25 total / 2 pass（R-18,R-20）/ 23 fail；live preflight **STOP**（active dirty WIP／HEAD drift） |
| Harness synthetic self-test | **GREEN**：positive 25/25 PASS；explicit no-grant HOLD 25/25 PASS；15 個 mutants 全部 FAIL |
| Target release train（建議） | AES `1.1.0`／CKRS `0.8.0`／Compiler `0.6.0`／FDE `0.5.0` |
| LKG rollback baseline | AES `1.0.0` `6d38d96`；CKRS `0.7.0` `7104d26`；Compiler `0.5.0`/FDE `0.4.0` `6333584` |
| Claim ceiling | `TEST_ENV_ONLY`；`host_authenticity_verified=false` |

---

## 2. 基線與 concurrent drift

### 2.1 研究 pinned construction baseline

- AES `6d38d9628b62ee467151f026543fb2bc81f6372f`（main；tag `v1.0.0` → `a02ddca`）
- AES-CKRS `7104d26814309ac4635366db44775df5d9710447`（tag `v0.7.0`）
- AES-PA-ASES `633358414f4d98318646799dda250a323e9d4008`（Compiler `0.5.0`／FDE `0.4.0`）
- AMBP r14 bundle `3bfb9bf05124b225904afa37799c16b7329733fbdec2563c053c5d0099d4dde4`

### 2.2 任務期間 live observation（不作完成信用）

其他 active session 在本輪期間：
- 將 CKRS 推進到 `426ca61`（tag `v0.7.0-loop1-20261224`）：新增 knowledge CLI、buildRevision，但 runtime `__version__` 仍 `0.6.0`，證實仍需本方案 R-06/R-07 驗收。
- 將 PA 推進到 `e8c2fa3`（tags Compiler `0.5.0-loop1-20261224`、FDE `0.4.0-loop1-20261224`）：把 runtime 塞進兩個 plugin packages，CLI 僅部分轉接 v1；仍需 R-01..R-10/R-16 全量驗證。
- AES workspace 有大量 dirty/untracked WIP（AMBP scope/ownership enforcement、child_runtime、binding、release 等）正在進行。

**規則：** 這些 WIP／loop1 commits 只能作 potential overlap；不得當 accepted baseline 或完成收據。`REQ-AES-146`、`T209`、preflight 與 harness baseline 均強制 clean pinned baseline。新 SESSION 可選擇 task-start baseline 或 Owner 批准的更新 clean baseline，但必須以 `refresh_baseline_lock.py` 明确重新鎖定並重跑 preflight/baseline/post，不可默默沿用舊 pin。

---

## 3. 18 個 Gap 與 additive REQ 對照

| Gap | 優先 | 問題 | REQ |
|---|---|---|---|
| G-01 | P0 | PA Compiler/FDE plugin 不含 Python runtime，installed-only 無法載入 | REQ-AES-131 |
| G-02 | P0 | child_runtime cache reverse-lexicographic 選到 stale CKRS 0.6；PA 無 cache fallback；歧義不 fail-closed | REQ-AES-132 |
| G-03 | P0 | CKRS knowledge_v1 無 production consumer；`__version__` 仍 0.6.0 | REQ-AES-133 |
| G-04 | P0 | PA CLI/chain 仍用舊 oirp/compiler/sbb/rca/gate/deliver/assure 影子模型 | REQ-AES-134 |
| G-05 | P0 | AMBP r14 wide write_scope；CORE 只給 AES；v1/tests 無 scope | REQ-AES-135 |
| G-06 | P1 | CR-V1 closure 仍指向 `src/aes/*_v1.py` facade | REQ-AES-136 |
| G-07 | P1 | root 與 AMBP/r14 mirror 狀態／README／CR 矛盾 | REQ-AES-137 |
| G-08 | P0 | binding_v1 硬編 legacy cache、空 HOME 仍 PASS、未驗 v1 runtime/receipt | REQ-AES-138 |
| G-09 | P0 | 缺 clean-HOME/non-workspace installed-only E2E | REQ-AES-139 |
| G-10 | P0 | ZIP extract tree 與 source tree 不同、install probe 用 repo dist、PA builder/收據 EOL 等 | REQ-AES-140 |
| G-11 | P0 | child git remote/tag readback 未證 | REQ-AES-141 |
| G-12 | P1 | 現行 docs/RELEASE/CLOSEOUT/HANDOFF 仍 S0 wording | REQ-AES-142 |
| G-13 | P0 | 缺 stale cache/metadata-only/scope/mirror/tamper/skip 等 required 負測 | REQ-AES-143 |
| G-14 | P1 | CEE/JIT/prefab shared-owner 未 formalize | REQ-AES-144 |
| G-15 | P0 | release gate 無四元件 substance proof；AES-only 綠燈可繞過 | REQ-AES-145 |
| G-16 | P0 | dirty/untracked WIP 與 concurrent HEAD drift；無 clean baseline credit | REQ-AES-146 |
| G-17 | P1 | legacy isolation test 禁止 child import，與 thin delegation 衝突 | REQ-AES-143 |
| G-18 | P2 | PA receipt raw hash 用 CRLF 工作檔；committed LF blob hash 不同 | REQ-AES-140 |

完整 machine-readable register：`handoff/baseline/gap-register.json`；總表：`handoff/remediation-plan.json`。

---

## 4. Additive AMBP r15 規格與已編譯 bundle

### 4.1 編譯實證

- `sources.json` 建立在 committed r14（`AES@6d38d96:AMBP/sources.json`）的完整 130 REQ／208 DAG／228 AC 上，additive 追加 16／17／48。
- compiler 實跑使用 committed PA `6333584` 抽取的 `src/pa_ases`，不依賴 dirty WIP。
- `python -B -m pa_ases compile` exit `0`；`bundle-info` exit `0`；`validate_bundle`、`compiler_v1.validate_bundle_v1(require_exact_six=true, require_open=true)` 均 PASS。
- `scope_state=OPEN`；6 members：`packs/01-intent-outcomes.md`、`packs/02-domain-requirements.md`、`packs/03-architecture-contracts.md`、`packs/04-implementation-verification.md`、`dag.tsv`、`discovery.json`。
- Traceability：16/16 REQ 有 tasks/AC；17/17 tasks 被 REQ 引用；48/48 AC 被引用；orphan=0；DAG 無 cycle、無未知依賴。

### 4.2 新 REQ

- **REQ-AES-131** PA runtime 可安裝化：兩個 PA plugin packages 內含 canonical `src/pa_ases`／runtime payload、runtime.json digest、entrypoint；clean temp HOME、非 workspace cwd 可載入；deterministic LF ZIP。
- **REQ-AES-132** deterministic child_runtime：依 `AES.lock` version/commit/tree/runtime_digest；禁止 reverse-lexicographic stale cache；顯式 env 錯版 fail-closed；歧義／缺模組／ambient site-packages 拒。
- **REQ-AES-133** CKRS production CLI consumption：knowledge_v1 實際被 register/command 消費；plugin/version/manifest/ZIP/`__version__` 一致；舊 duplicate 只能 deprecated 或委派。
- **REQ-AES-134** PA CLI/chain production 消費 `compiler_v1/oirp_v1/sbb_v1/fde_v1/assure_v1/delivery_v1`；舊 wrappers 只委派或 deprecated；import graph/receipt 可證。
- **REQ-AES-135** AMBP r15 exclusive write scopes：T209–T225 owner repo 各寫自己、無 broad/overlap/owner-mix；v1/tests 明確 scope；active root T138–T149 可收斂為 closure-only；r14 immutable snapshot 不改。
- **REQ-AES-136** CR amendment `CR-CLOSURE-AMENDMENT-R15.tsv` 指向實際存在的 child canonical modules、tests、receipts；不以 AES facade 結案；不改 r14 CR rows，也不重寫 active root 歷史 CR bytes。
- **REQ-AES-137** AMBP active root/r15 byte parity + r14 immutable snapshot：MIRROR-SYNC 記錄 baseline commit 下 AMBP/r14 全檔 hash（不是固定 17 檔）與 active root/r15 hash pairs/`r15_only`；所有 r15 檔案必須宣告；root 歷史 CR register 只可 append，r14 bytes 不改。
- **REQ-AES-138** binding/doctor 實查 installed cache/marketplace、pinned commit/tree/runtime hashes、package manifest/release receipt/archive sha；missing/stale/tamper/ambiguous fail-closed。
- **REQ-AES-139** installed-only non-workspace E2E：temp HOME、無 sibling、無 PYTHONPATH，四個 artifact 安裝後執行 AES facade/CKRS CLI/PA compile/validate/delivery/assure。
- **REQ-AES-140** child-owned reproducible packaging/archive identity：deterministic LF ZIP、manifest/report、extracted tree == source policy、install from archive、舊 ZIP 不覆寫、EOL 政策明示。
- **REQ-AES-141** child remote publication/readback：Owner release grant 後 push refs/immutable tags/assets，實際 git ls-remote + actual Release asset bytes 驗 hash；無 grant → sealed `HOLD_NO_RELEASE`（claimed_published=false、assets=[]）條件式 PASS，不得宣稱 published。
- **REQ-AES-142** docs/status sync：AES/AMBP active/r15/CKRS/PA README/AGENTS/RELEASE/CLOSEOUT/HANDOFF/QUALIFICATION/VERSION.json；r14 snapshot 不改，child docs 由 T212/T214、AES docs 由 T224。
- **REQ-AES-143** anti-regression suite：stale 0.6 cache、metadata-only、missing PA runtime、workspace fallback、tamper、ambiguous trees、invalid env、legacy CLI shadow、version-only、wide/overlap scope、active/r14 mirror drift、docs drift、self-reported/resealed receipt、tampered remote asset、skip；baseline RED → synthetic GREEN + HOLD GREEN。
- **REQ-AES-144** CEE/JIT/prefab shared-owner formalization：預設 AES control-plane shared owner；CEE 固定 DESCRIPTIVE_ONLY；child 不 replicate；若 Owner 另裁 CEE 移 Compiler，同次完成 single owner/consumer/tests，不留雙 ownership。
- **REQ-AES-145** release gate：四元件 substance（clean commit/tree、immutable tag、runtime diff、child consumer、full tests/receipt、package manifest、installed E2E、remote readback 若 grant）；任何 version-only/AES-only/metadata-only/dirty 均 BLOCK。
- **REQ-AES-146** WIP 零信用：pinned baseline＋dirty preflight FAIL；WIP 只 map 成 patch 候選，clean branch 重套、測試、commit 後才計。

### 4.3 17 個 additive tasks

- T209 baseline/WIP preflight → T210–T214 child runtime/CLI/packaging → T215 remote publication（grant 後）→ T216–T220 AES resolver/binding/AMBP scope/CR/mirror/shared-owner → T221 release substance gate → T222 installed-only E2E → T223 anti-regression / RED→GREEN → T224 docs sync → T225 final acceptance/fresh review/release receipt。
- 全部 tasks 有 depends_on、write_scope、expected、owner、acceptance、rollback；完整表見 `handoff/ambp-r15/dag-additive.tsv` 與 `remediation-plan.json`。

---

## 5. 16 個 Implementation Change Units（檔級施工）

| CU | Repo | 核心改動 | 主要版本／目的 |
|---|---|---|---|
| CU-01 | PA | 兩個 plugin 各自封裝完整 runtime（Recommended: `runtime/pa_ases/**`）、runtime.json、新 0.6.0/0.5.0、deterministic LF ZIP | 解除 installed-only P0 |
| CU-02 | PA | package manifest/release receipt/source commit/tree/module hashes/pytest raw hash/LKG | child-owned release evidence |
| CU-03 | AES | 新 `gpt-upgrade-2026-12-24-v110/`、AES 1.1.0 ZIP、SHA256SUMS、release-pin；child bytes 直接複製不重封 | 避免 AES 重封 child ZIP |
| CU-04 | AES | fail-closed `child_runtime`：env → exact cache pin → opt-in workspace；禁 lexicographic、歧義、stale import；`runtime-bindings.json` | 修 G-02 |
| CU-05 | CKRS | `knowledge` production CLI（query/inspect/validate-ledger/validate-aikd）、capability、`__version__=0.8.0` 一致 | 修 G-03；loop1 已起頭但須全驗收 |
| CU-06 | CKRS | 0.8.0 封裝、manifest/report/receipt/pytest receipt、LKG 0.7.0 | child-owned deterministic package |
| CU-07 | PA | CLI/chain/tasks 真正消費 v1 modules、compiler_v1 six-payload validation | 修 G-04 |
| CU-08 | PA | 舊 compiler/oirp/sbb/rca/gate/deliver/assure deprecated facade/re-export、AST/import-graph gate | 移第二套 production 真相 |
| CU-09 | AES | binding_v1 installed cache/marketplace、module hashes、child receipts、runtime distribution；移 legacy hardcode | 修 G-08 |
| CU-10 | AES | doctor/runtime-status fail-closed；workspace-only 只 diagnostic | 修 G-08/G-09 |
| CU-11 | AES AMBP | T209–T225 exclusive per-repo scope（無 broad/overlap/owner-mix；v1/tests 明列；active T138–T149 closure-only；r14 snapshot 不改） | 修 G-05 |
| CU-12 | AES AMBP | CR amendment、active root/r15 parity + r14 full snapshot manifest、single-owner audit/placement | 修 G-06/G-07/G-15 |
| CU-13 | AES+children | docs/status sync、legacy isolation test 修正、installed-only E2E | 修 G-12/G-17 |
| CU-14 | AES | CEE/JIT/prefab boundary 正式化（AES shared harness，child domain 不複製） | 修 G-14 |
| CU-15 | AES+children | namespaced remote refs push/readback：`aes-series/aes-ckrs/main`、`aes-series/aes-pa-ases/main` 及新 tags | 修 G-11；須 release grant |
| CU-16 | AES | install→readback→rollback→LKG→reinstall drill 與 receipt | 證整條 release train 可回復 |

推薦 release train：**AES 1.1.0 / CKRS 0.8.0 / Compiler 0.6.0 / FDE 0.5.0**；LKG 回到 AES 1.0.0 / CKRS 0.7.0 / Compiler 0.5.0 / FDE 0.4.0。新 ZIP 用新版本/ build revision 限定檔名，不改寫歷史。

完整檔級藍圖：`handoff/implementation/implementation-blueprint.md`、`change-units.json`、`patch-outline.diff`、`rollback-plan.md`。

---

## 6. Exact-set Oracle 與可重複驗證 Harness

### 6.1 Oracle

- 25 required cases `R-01..R-25`，全部 required=true，無 optional/skip；R-14/R-15 支援實際 remote 與 sealed `HOLD_NO_RELEASE` 二分支（HOLD 仍 required PASS，0 skip）。
- 覆蓋：PA runtime packaging、ZIP runtime bytes、staged installed cache（clean temp HOME/非 workspace/無 PYTHONPATH）AES/child execution、resolver 舊 cache fail-closed、CKRS/PA version & CLI consumer、AMBP exclusive/overlap scopes（T209–T225）、CR amendment 實際 child paths、active root/r15 parity + r14 baseline immutability、四組 docs/VERSION、有 grant actual git ls-remote+asset 或無 grant sealed HOLD、PA consume 25-case actual receipt、independent subject digest + raw seals、installed-only pytest junit、bundle contract、exact-set consistency。
- oracle hash / exact set hash 鎖在 `baseline-lock.json`；不得改 oracle 或 skip 來變綠。

### 6.1.1 PA native assurance receipt producer（本機不需修改 PA `run_exact_set`）

- T225 在 `AES/evidence/remediation/subject/subject.json` 放獨立可重算 manifest（lock/profile、product tree digests、child HEAD/tree、oracle/exact hash、claim boundary）。
- 使用**未修改**的 `pa_ases.assure.run_exact_set(subject_dir=AES/evidence/remediation/subject, out_dir=AES/evidence/remediation, raw_dir=AES/evidence/remediation/raw, scope="remediation-post", subject_label="aes-r15-remediation")`；receipt 的 `subject_tree_digest` 是 PA 自己的 `tree_digest(subject_dir)`，raw_ref 相對 `out_dir` 為 `raw/<run_id>/<case>.json`。
- R-19 以實際 25-case receipt 呼叫 PA `consume(..., raw_root=AES/evidence/remediation, expected_subject_digest=pa_tree_digest(subject_dir))`；R-21 獨立重算 manifest 與 PA subject digest、逐 raw/case 綁定、remote readback seal；receipt 不需也不應填 PA 不生成的 oracle/claim 欄位（這些由 subject manifest/remote readback 承載）。

### 6.2 Harness 實測結果（已在本機執行）

- **Baseline（pinned committed trees）**：exit 1，25 total／2 passed（R-18,R-20）／23 failed。baseline 以 git archive 抽取 pinned commits，不把 dirty WIP 當 satisfaction。
- **Live preflight（目前 workspace）**：exit 1，`STOP`；原因是 AES dirty worktree 與 CKRS/PA HEAD 已漂移到 loop1 commits。此為正確 fail-closed。
- **Synthetic positive fixture**：exit 0，25/25 PASS；preflight READY。
- **15 negative mutants 全部 FAIL**：stale_cache、missing_pa_runtime、metadata_only_plugin_zip、wrong_version、broad_write_scope、overlap_r15_scope、cr_closure_aes、mirror_mismatch、tampered_remote_asset、forged_subject_resealed、tampered_receipt、skipped_exact_case（後者 exit 2 `EXACT_SET_MISMATCH`）。
- **Explicit no-grant HOLD positive**：移除 grant、改為 sealed HOLD_NO_RELEASE readback 後仍 25/25 PASS，R-14/R-15 observed conditional_status=HOLD_NO_RELEASE，證明 no-grant path 非死路。
- Synthetic fixture 只證明 harness 判別力，不代表產品已修好；真實 post 仍要 clean workspace＋installed cache＋真正 remote readback。

### 6.3 Harness 入口

- `handoff/validation/scripts/preflight.py`：clean worktree、base commit/tag、toolchain、Oracle hash、Owner auth、oracle/exact registry 一致性；STOP 即不得施工。
- `verify_remediation.py`：`--mode baseline`（pinned red）／`--mode post`（直接驗 clean working tree＋installed cache＋receipts＋AMBP＋bundle／Oracle）。
- `run_selftest.py`：synthetic positive 25/25 + explicit no-grant HOLD 25/25 + 15 mutants FAIL。
- `refresh_baseline_lock.py`：新 SESSION 選定新的 clean baseline 後重新產生 active lock（仍保留 oracle hash）。
- `RUNNING-HARNESS.md`：exit code、失敗處理與 PA `assure-run/consume` 綁定。

---

## 7. 新 SESSION 執行順序（一頁）

1. **Owner auth**：Owner 把 `OWNER-AUTHORIZATION-DRAFT.md` 簽成 `AMBP_AUTHORIZED_FOR_CONSTRUCTION`、刪除所有 `DRAFT_PENDING_OWNER_SIGNATURE` 字樣，存於三個 repo 之外的 `<control-dir>/OWNER-AUTHORIZATION-2026-12-24-r15-inner-chain-closure.md`；另若要 child remote release，完成 acceptance 後另簽 release grant。
2. **Clean baseline**：在三個 repo 建 clean worktree；活躍 WIP/loop1 變更另存分支，不清除、不計分。先以 `refresh_baseline_lock.py --authorization-rel <control-rel>/...` 生成 active lock；**此步必須在 copy r15 candidate/改 repo 之前**，否則會 DIRTY_WORKTREE。
3. **Preflight**：`preflight.py --workspace <clean> --lock <active> --profile full` 必須 READY；raw 放 clean worktree 外。
4. **Baseline RED + self-test**：保存 baseline raw；`run_selftest.py` 必須 positive 25/25 + HOLD 25/25 + 15 mutants fail。
5. **Compile r15**：READY 後才 copy candidate/signed auth 到 clean branch；更新 `sources.json` authorization_ref/target_ref；PA `compile` 重編 bundle 並 validate；記錄新 digest。
6. **依 T209–T225 施工**：每 task 以 owner repo 為 write_scope；正負 audit tests；commit 後重跑 case；不得把 dirty WIP 當完成。
7. **Post acceptance**：`verify_remediation.py --mode post --install-root <cache>` 在 clean final commit 必須 25/25 PASS、0 skipped；有 grant 驗 actual remote refs/assets，無 grant 必為 sealed HOLD_NO_RELEASE；跑 PA exact-set assurance 綁定與 fresh reviewer。
8. **Delivery / rollback**：新 release train 安裝→readback→rollback→LKG→reinstall；secret scan 0、manifest verify、remote readback（若 grant/或明示 HOLD）。
9. **若任何未達**：不做 release；保留 HOLD、raw、rollback，不以文件或 partial 冒充完成。

完整命令與範例：`handoff/RUNBOOK.md`；複製用 prompt：`handoff/NEW-SESSION-PROMPT.md`。

## 8. 方案自我驗證與限制

- Candidate AMBP：compile/validate/bundle-info 全 PASS；6 members/digests 一致；traceability 無 orphan。
- Harness：baseline RED（2 passed/23 failed）／self-test GREEN（positive 25/25 + HOLD 25/25 + 15 mutants FAIL）；preflight 正確擋下 active dirty WIP。
- 全部本地 claim：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。
- 限制：
  - 本方案未實際修改產品或用戶 repo；所有施工待新 SESSION。
  - 研究期間有並行 active session 改動 child（loop1 commits）與 AES WIP；本方案以此為 live drift，不將它們計入已完成，且要求新 SESSION 先鎖定 clean baseline。
  - `OWNER-AUTHORIZATION-DRAFT.md` 只有 draft 效力；未簽署前不得開工。
  - 真 remote publication/Release 需另行 release grant；沒有 grant 時只保留本地 staging/receipt。
  - 真實產品 post harness 尚未跑（現況 baseline RED 正確）；不要把 synthetic 25/25 當產品 PASS。

**最終一句話：** 這是一份**資產齊全、規格已編譯、驗收已構建、負測已證明、可直接交給新 SESSION 執行**的完整方案；目前唯一未完成的是需要 Owner 授權與實際施工——不是再做研究或再補藍圖。
