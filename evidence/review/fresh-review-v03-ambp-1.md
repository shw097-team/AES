# Fresh Review — AMBP / Assurance（AES v0.3.0）

- **審查快照**：2026-12-20 02:03:29 +08:00；fresh context、唯讀；除本報告外未修改任何檔案。
- **判定**：**HOLD — 不可 acceptance**。P0 × 1、P1 × 4、P2 × 3。

## P0（阻擋驗收）

### P0-1　最終驗收／交付被標成 PASS_TESTED，但證據仍是 v0.2，且當前 manifest 驗證失敗

- `AES/AMBP/acceptance/cases.tsv:35-36`：`AC-AES-34`、`AC-AES-35` 均為 `PASS_TESTED`，但 `AC-AES-34` 指定的 `AES/evidence/tests/pytest-v03.txt` **不存在**；`AC-AES-35` 所列的 `AES/evidence/review/`、`security/`、`delivery/` 只有 v0.2 旧件（`evidence/review/fresh-review-4.md:1` 明載 v0.2.0；`evidence/tests/pytest-receipt.json` 為 107 tests、2026-12-19T10:46:31Z；`evidence/security/secret-scan.json` 同時間、只掃 125 files；`evidence/delivery/README-v02.md`）。
- `AES/DELIVERY-MANIFEST.json:4-6` 仍是 `created_at=2026-12-19T10:46:32Z`、`file_count=125`。實跑 `python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .`：**exit 1、ok=false、files_verified=74/125、unlisted=31、hash_mismatch=51、bytes_mismatch=41**。
- 最新 pytest raw 是 workspace 層 `upgrade-2026.12.20-v03/evidence/pytest-l3-iter2-a.txt`（118 passed, 1 skipped），不在 `AES/evidence/tests/`、沒有 exit receipt，且 skip 未在 raw 具名；不符 `cases.tsv:15` AC-AES-14「任何 skip 具名」與 fde-assure 對 skip 的拒絕規則。
- 自身流程紀錄也未達 final：`AES/evidence/loop/LOOP-LOG-v0.3.0.md:11` 明載 fresh review 前無 Final acceptance；`upgrade-2026.12.20-v03/LOOP-LOG.md:5-9` 仍是 `IN_PROGRESS`／`pending`；`upgrade-2026.12.20-v03/TASKS.md:16-20` 的 fresh review、E2E、delivery、push/readback 全是 `TODO`。

## P1（高嚴重度，須修正後重審）

### P1-1　CKRS 0.6.1／v0.2.0 仍以現行規範或操作指令出現

- `AES/AMBP/openspec/changes/build-aes/specs/aes/spec.md:3,9,13,45-53,100`：頂部仍宣告本規格定義現行 `v0.2.0 MAIN_PRIMARY`、`ckrs 0.6.1`、`VERSION/AMBP_REVISION=0.2.0/r2`，並以 `bind-ckrs` 為規範流程；與同檔 `:201-228` 的 v0.3 delta「只接受 ckrs@0.5.0」直接衝突。
- `AES/core/policies/authority.md:5,7` 仍寫「CKRS 0.6.1 的知識研究與 gate」與「AES v0.1.0 是 first usable candidate」；`AES/core/policies/qualification.md:5,8,10,12,14` 仍以 AMBP r2、CKRS 0.6.1 gate／release 為現況，無 v0.3 分級。
- `AES/README.md:13,45,60,75` 仍把 `ckrs_bridge`（CKRS 0.6.1 binding）列為模組、把 `bind-ckrs` 與「CKRS 0.6.1 研究」列為步驟 7，並連到 v0.2 LOOP 證據；與 `README.md:3,5,88,90` 的 v0.5-only 相反。
- 註：`GOAL.md` §1–§10、`MASTER-BLUEPRINT.md` §1–§10 等已明標歷史的 0.6.1 段落不列為此 finding；問題是上列未標歷史、仍具規範／操作效力的文字。

### P1-2　AMBP v0.3 traceability 未閉合，且 bundle 內仍編入 v0.2 驗收期望

- `AES/AMBP/openspec/changes/build-aes/specs/aes/spec.md:201-228`：v0.3 delta 只有一行 requirement ID 清單與 6 個 scenario，沒有 `### Requirement: REQ-AES-017..024` 的規範本文；REQ-AES-018、REQ-AES-023、REQ-AES-024 沒有對應 scenario／可驗收條件（僅 203-204 行列名）。
- `AES/AMBP/openspec/changes/build-aes/tasks.md:117-124`：T19–T26 全部仍是 `[ ]`，與「已完成可驗收」狀態矛盾。
- `AES/AMBP/sources.json:587,639,643,647,683,687` 及編譯產物 `AES/AMBP/bundle/packs/04-implementation-verification.md:36,49,50,51,60,61` 仍是 0.2.0/r2、8 個測試模組、v0.2 E2E、`N<=3`、v0.2 final delivery；`AES/AMBP/blueprint/02-domain-requirements.md:215` 把 REQ-AES-023/024 合併成單條。
- bundle 的 digest 雖可由 `python -B -m aes doctor` 驗為 `27c84dfe…`／6 成員，但這是「忠實編譯了未同步的 sources」，不證明 v0.3 traceability 完整。

### P1-3　多筆舊 acceptance case 的 expected／evidence 已與 v0.3 現況不符，卻仍一律 PASS_TESTED

- `AES/AMBP/acceptance/cases.tsv:2`（AC-AES-01）expected 仍是 `version 0.2.0/2026.12.19-r2`，但現行 `AES/src/aes/__init__.py:3-4`、`AES/tests/test_cli_and_isolation.py:23` 與實跑 `python -B -m aes version` 均為 `0.3.0/2026.12.20-r3`。
- `AES/AMBP/acceptance/cases.tsv:15-17,26-27`（AC-AES-14/15/16/25/26）仍以 v0.2 pytest receipt、v0.2 E2E、`N<=3`、v0.2 fresh review 與 r2 delivery 作 PASS 依據；`cases.tsv:11`（AC-AES-10）仍是 legacy 0.6.1 binding 案例，未區分為歷史／隔離證據。
- 因此「35/35 PASS_TESTED」不是當前 v0.3 的單一 exact-set 結果；`AC-AES-33`（`:34`）宣稱「四 PACK 與 acceptance 同步」亦與上述矛盾不符。

### P1-4　LOOP ≤5 的契約、舊 acceptance 與 LOOP log／raw 不一致

- 權威上限為 5：`AES/AMBP/OWNER-AUTHORIZATION-2026-12-20-v03.md:13`、`AES/AMBP/GOAL.md:94`、`AES/core/AES.lock.json:46`、`upgrade-2026.12.20-v03/PLAN.md:12`。
- 但 `AES/AMBP/GOAL.md:3` 仍寫「現行 v0.2.0…≤3 iterations 全棧 LOOP」；`cases.tsv:17,27`、`sources.json:647,687`、`bundle/packs/04-implementation-verification.md:51,61` 仍以 N≤3 為當前驗收條件並標 PASS_TESTED。
- `AES/evidence/loop/LOOP-LOG-v0.3.0.md:6,10` 宣稱引用 `pytest-l1d-v0.3.txt` 的 full pytest exit 0，但該檔只有兩行進度、無 summary／exit；v0.3 只有 Iteration 1，且 `upgrade-2026.12.20-v03/LOOP-LOG.md:5-9` 仍 pending。

## P2（文件／可追溯性衛生）

1. **現行文件 front-matter 未升版**：`AES/AMBP/blueprint/01-intent-outcomes.md:1-11`、`02-domain-requirements.md:1-11`、`03-architecture-contracts.md:1-12`、`04-implementation-verification.md:1-11` 仍自稱 v0.2.0 MAIN_PRIMARY／revision r2／77 tests；`AES/AMBP/governance/CR-REGISTER.md:5-7` 頂部仍只有 r1/r2；`README.md:74-75`、`docs/EVIDENCE-MAP.md:11-44`、`docs/LOOP-REPORT.md:8-35`、`CLOSEOUT.md:1-41`、`HANDOFF.md:23-66` 仍指向 v0.2／0.6.1。雖有 v0.3 尾部增量或覆寫註記，仍造成來源混淆。
2. **Traceability 測試只驗字串存在，不驗語意或證據**：`AES/tests/test_manifest_bundle.py:203-237` 只檢查 ID 陣列、bundle 內任務字串、AC 數與 status 白名單；因此 `sources` 的舊預期、OpenSpec 無 requirement 本體、以及不存在的證據路徑仍可全綠。`AES/tests/test_evidence_acceptance.py:34-40` 也僅檢查 LOOP 迭代數 1..5 與關鍵字，不驗各階段證據或實際上限。
3. **Locator／raw 可解析性**：`cases.tsv:28` AC-AES-27 引用 `AES/evidence/p1-freeze-copy-receipt.json` 與 `AES_Workspace/freeze-manifests/...`，由 AES repo 內不可解析（實際收據在 `upgrade-2026.12.20-v03/evidence/p1-freeze-copy-receipt.json`，清單在 `AES_Workspace/freeze-manifests/`）；`cases.tsv:35` 的 pytest raw 路徑不存在。另 `sources.json:695`（AC-28）的「0.6.1/0.6.2 或混合 artifact 拒」在 `cases.tsv:29` 被縮寫成「tamper/legacy artifact 拒」，資訊有漏。

## 已核對且一致的部分（非 finding）

- **v0.5 runtime baseline／0.6 反例隔離**：`AES/core/profiles/aes-joint.json:11-16` 釘 `ckrs=0.5.0` 與 tree；`AES/core/AES.lock.json:6,30-40` 明列 0.6.1/0.6.2 僅反例；`AES/src/aes/cli.py:217,224` 將 `bind-ckrs` 標 LEGACY 並新增 `bind-ckrs-v050`；`AES/src/aes/orchestration.py:544-548` 拒 legacy binding；`AES/src/aes/ckrs_v050_bridge.py:140-144` 拒 0.6.x artifacts。
- **P-1 freeze**：實查 `AES-PA-ASES` HEAD `8a9493e…`、tree `54b886d…`；`AES-CKRS` HEAD `2ec7090…`、tree `b48c570…`；兩者 `git status --porcelain` 空、無 remote；`AES-CKRS/plugin-dist/ckrs/plugin.json` 為 `ckrs@0.5.0`。`AES_Workspace/freeze-manifests/AES-PA-ASES.files.sha256`（383 筆）與 `AES-CKRS.files.sha256`（1722 筆）全量重算 0 missing/0 mismatch。
- **單一 Owner／不重作原生**：`AES/AMBP/GOAL.md:35-40`、`AES/core/AES.lock.json:43-44`、`upgrade-2026.12.20-v03/PLAN.md:17-18` 均為單一 Owner＋Main 唯一 canonical writer；`AES/AMBP/GOAL.md:28-33`、`AES/core/profiles/aes-joint.json:25-27`、`AES/AGENTS.md:14-15` 一致禁止第四 plugin／scheduler／第二 writer，並明定 Python threads 不計 lanes。runtime 無 pa_ases/ckrs import 的隔離測試存在。
- **結構 receipt 的證據級別**：`AES/evidence/e2e/ckrs-v050-binding-receipt.json` 固定 `host_authenticity_verified=false`、`acceptance_scope=LOCAL_TEST_ENV_ONLY_STRUCTURAL`，並註明 `NOT_RUN_ATTESTATION`／不證明研究品質；`AES/evidence/e2e/e2e-summary.json` limitations 正確保留 `NOT_PROVEN`。此部分無過度宣稱；過度宣稱主要在 acceptance 的 `PASS_TESTED`。

## Acceptance 判斷

**不可 acceptance（HOLD）。** 先修正 P0 的最終 manifest／v0.3 evidence／acceptance 狀態，再清理 P1 的 0.6.1 現行規範、補齊 v0.3 OpenSpec requirements/tasks 與 loop≤5 一致性，最後以新 raw、exit code、digest 與 fresh review 重驗。
