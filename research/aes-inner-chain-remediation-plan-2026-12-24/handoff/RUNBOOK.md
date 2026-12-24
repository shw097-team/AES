# RUNBOOK — 新 SESSION 完整執行手冊

## 0. 身分、邊界與停止條件

- Main 是唯一 canonical writer；每個 task 只在 DAG 指定的 owner repo + write_scope 施工；子代理只讀或於互斥 scope 工作。
- 施工前必要條件：
  1. Owner 已簽署 r15 授權並存於三個 repo 之外的 `<clean-root>/control/OWNER-AUTHORIZATION-2026-12-24-r15-inner-chain-closure.md`；文件狀態必須是 `AMBP_AUTHORIZED_FOR_CONSTRUCTION`，且不得殘留 `DRAFT_PENDING_OWNER_SIGNATURE`。
  2. 三個 repo 都是 clean，且 HEAD/commit/tag 已寫入新的 active baseline lock；不得使用 dirty WIP 當完成。
  3. Oracle `oracle-remediation.json` 與 `exact-set.txt` hash 未變，且 preflight exit 0。
  4. QA 的 full profile 工具鏈（python/git/pytest/node/openspec/mise/rea/zizmor）可用；real remote post 另需網路與 `GITHUB_TOKEN`/`GH_TOKEN`（僅記憶體）。
- 任一 preflight `STOP`、任一 required Oracle fail/skip、UNKNOWN effect、同根因超過 2 策略、3 輪未收斂 → 停止新效果，保留 raw/checkpoint。
- 實際 release（child remote/tag/Release、AES tag/push）另需 Owner release grant（`AES/evidence/r15/release-grant.json`）；無 grant 只可到本地 receipt + sealed `HOLD_NO_RELEASE` remote readback，狀態欄 `conditional_status=HOLD_NO_RELEASE` 仍可構成 25/25 required PASS，但不得宣稱 published。

## 1. 選定 clean baseline（不要清掉其他 session WIP）

1. 先確認沒有其他 active writer；如現有 WIP 有價值，保留在其他分支/patch，不得直接覆寫或 stash 丟棄。
2. 由乾淨 commit/tag 建立三 repo clean worktree，例如 `<clean-root>/AES`、`<clean-root>/AES-CKRS`、`<clean-root>/AES-PA-ASES`。`<control-dir>` 放在 repo 之外放已簽授權與 active lock，絕不把授權放進尚未 commit 的 repo tree。
3. 可選 baseline：
   - 研究 pinned baseline：AES `6d38d96`（tag v1.0.0）、CKRS `7104d26`（v0.7.0）、PA `6333584`（Compiler 0.5.0/FDE 0.4.0）。
   - 或 Owner 明文接受的最新 clean baseline（例如 loop1 child commits `426ca61`/`e8c2fa3` 與 tags）。不能只憑 commit message 接受；仍要跑 baseline/post harness 並把殘留缺口交由本 plan 修補。
4. 確認 worktree clean：
```powershell
foreach($r in 'AES','AES-CKRS','AES-PA-ASES'){
  git -C "<clean-root>\$r" status --porcelain=v1 --untracked-files=all
}
```

## 2. 先產生 active lock 與 READY（必須在 copy candidate 之前）

> 次序很重要：`refresh_baseline_lock.py` 見任何 dirty/untracked 即 abort。因此先鎖定乾淨 baseline，preflight READY 後才施工；施工完成後 final clean commit 才是 post 驗收對象，絕不在 copy candidate 之後立刻重跑 refresh。

```powershell
$V = "<workspace>\research\aes-inner-chain-remediation-plan-2026-12-24\handoff\validation"
python -B "$V\scripts\refresh_baseline_lock.py" `
  --workspace "<clean-root>" `
  --authorization-rel "<control-rel>\OWNER-AUTHORIZATION-2026-12-24-r15-inner-chain-closure.md" `
  --out "<control-dir>\baseline-lock.active.json" `
  --aes-tag "v1.0.0" --ckrs-tag "v0.7.0" `
  --pa-compiler-tag "pa-ases-blueprint-compiler-v0.5.0" `
  --pa-fde-tag "pa-ases-fde-stack-v0.4.0"
```
- 若選 Owner 批准的 loop1/其他 clean baseline，改用該 baseline 的實際 tags，且 commit/tag 必須存在；不可用目標 release 版本 tag 冒充 baseline tag。
- `refresh_baseline_lock.py` 會拒絕 draft/缺 token 的授權，並把實際 oracle/exact hash 寫入 active lock；不得手改 lock 讓 preflight 過。

```powershell
python -B "$V\scripts\preflight.py" --workspace "<clean-root>" `
  --lock "<control-dir>\baseline-lock.active.json" --profile full `
  --json-out "<outside-repo>\raw\preflight.json"
```
- 必須 exit `0`、`status=READY`。任何 `DIRTY_WORKTREE`、`HEAD_NOT_BASE_COMMIT`、`OWNER_AUTH_*`、`ORACLE_*`、工具缺失 → STOP。
- `--json-out` 與後續 raw 目錄放在 clean worktree 之外，避免自己製造 dirty tree；Windows 請用短路徑（例如 `<drive>:\aesr15\raw`）避免 260-char 長路徑導致 scratch probe 失敗。

## 3. Baseline RED 與 synthetic self-test（施工前基線）

```powershell
python -B "$V\scripts\verify_remediation.py" --workspace "<clean-root>" --mode baseline --report "<outside-repo>\raw\baseline-report.json"
python -B "$V\scripts\run_selftest.py" --lane-dir "$V"
```
- baseline：pinned original committed baseline 應維持 RED，保存每案 raw；不得拿 dirty WIP 當 satisfaction。
- self-test：positive fixture 25/25 PASS、explicit no-grant HOLD fixture 25/25 PASS、15 個 negative mutants 全 FAIL（exit 0 只在全部符合時）。

## 4. 放入 r15 candidate、簽署授權、重編與施工

1. preflight READY 後，在 AES clean branch 建 `AMBP/r15/`，複製（commit 前 dirty 可接受，因已過 baseline preflight）：
   - `handoff/ambp-r15/sources.json` → `AES/AMBP/r15/sources.json`
   - `handoff/ambp-r15/bundle/*` → `AES/AMBP/r15/bundle/`
   - additive tables、openspec、remediation CR、mirror manifest → 對應 root/r15 路徑（只在 T218/T219 scope 內）
   - 把已簽授權複製到 `AES/AMBP/OWNER-AUTHORIZATION-2026-12-24-r15-inner-chain-closure.md`（T218 scope）。
2. 更新 `sources.json` 的 `authorization_ref` 為上述 r15 授權檔相對路徑，`target_ref` 設為 Owner-approved branch；保留全部 r14 與 r15 additive 項。不要改歷史 r14 bundle。
3. 用 child canonical compiler 重編（PYTHONDONTWRITEBYTECODE=1、PYTHONUTF8=1）：
```powershell
$env:PYTHONPATH = "<clean-root>\AES-PA-ASES\src"
python -B -m pa_ases compile --sources "<clean-root>\AES\AMBP\r15\sources.json" --out "<clean-root>\AES\AMBP\r15\bundle"
python -B -m pa_ases bundle-info --bundle "<clean-root>\AES\AMBP\r15\bundle"
python -B "<V>\..\..\lanes\ambp-spec\scripts\validate_bundle.py" "<clean-root>\AES\AMBP\r15\bundle"
```
- 確認 6 members、digest 與 source 一致；T225 寫 `DELIVERY-MANIFEST.json`、release zip、receipts 與 reference anchors。
4. 依 DAG 施工 T209–T225（權威：`handoff/remediation-plan.json` → `ambp-r15/dag-additive.tsv` → `change-units.json`）：
   - Phase 0 T209 freeze baseline/WIP absorption。
   - Phase 1 T210–T214 PA runtime/CLI、CKRS CLI/version/release。
   - Phase 2 T216–T220 resolver/binding、AMBP exclusive scopes、CR amendment、active root/r15 mirror + immutable r14 manifest、shared-owner ADR/JSON。
   - Phase 3 T215/T221–T224 release grant-gated publication、substance gate、installed-only E2E、anti-regression、docs sync。
   - Phase 4 T225 fresh independent review、full exact-set receipts、rollback drill、final acceptance。
5. 每個 task：positive + negative + audit tests；`verify_remediation.py --case <ID> ...`；commit 在 owner repo；保存 stdout/stderr/exit、input/output digest、rollback；不得改歷史 tag/ZIP/receipt/r14。

## 5. Post acceptance（全部 required，不得 skip）

```powershell
python -B "$V\scripts\verify_remediation.py" --workspace "<clean-root>" `
  --mode post --install-root "$env:USERPROFILE\.codex\plugins\cache" `
  --report "<outside-repo>\raw\post-report.json"
```
- 必須在 clean committed worktree 上跑；exit 0、25/25 required PASS、0 skipped、0 failed。
- R-03 會把 installed cache 複製到 clean temp HOME，於非 workspace cwd 且無 PYTHONPATH/無 sibling 載入 AES/child modules；R-17 亦只用 staged installed cache PYTHONPATH。
- R-14/R-15 分支：
  - 有 grant：child origin 必須 approved GitHub URL（無 token），實際 `git ls-remote` 觀測 child namespaced refs、實際 AES remote branch/tag 與 Release asset bytes（real mode GitHub API）；任何 JSON-only claim 必 FAIL。
  - 無 grant：必須有 sealed `remote-readback.json` `status=HOLD_NO_RELEASE`、`claimed_published=false`、`assets=[]`、無 remote sha，且 `evidence/r15/remote/publication.json` 不得殘留 PUBLISHED/claimed_published=true；R-14/R-15 回 `conditional_status=HOLD_NO_RELEASE` 並計 required PASS，但不得宣稱已發布。
- R-19 以 actual workspace 25-case PA-native receipt（未修改 `pa_ases.assure.run_exact_set` 產生，`subject_dir=AES/evidence/remediation/subject`）餵 `pa_ases.assure.consume(..., raw_root=AES/evidence/remediation)`，tamper copy 必 `RECEIPT_TAMPER`；R-21 獨立重算 `subject/subject.json` 與 PA `tree_digest(subject_dir)`、lock/profile/product/child/oracle/exact 綁定與 raw/case seal，不接受手寫 JSON PASS。
- PA assure binding 細節見 `validation/RUNNING-HARNESS.md`。

## 6. Install / cache / remote / rollback

- 安裝：只用 child-owned builder 輸出的新版本 ZIP（AES 1.1.0、CKRS 0.8.0、Compiler 0.6.0、FDE 0.5.0）與 SHA256SUMS；LKG 為 1.0.0/0.7.0/0.5.0/0.4.0；舊 ZIP/tag 不動。
- Cache：測試用 temporary `CODEX_HOME`/clean HOME；正式刷新只透過官方 `codex plugin` CLI；cache root 不可 hardcode，不選舊 `ckrs-local 0.6.0`；installed 包需含 lock/profile（或可解析的 core pin）與 runtime。`R-03/R-17` 會拒絕 workspace path。
- Remote（grant 後）：child repo `origin` 必須是 approved `https://github.com/shw097-team/AES.git`（不得含 token；fixture 自測才允許 local bare）；再 push namespaced refs 至 `shw097-team/AES`：`refs/heads/aes-series/aes-ckrs/main`、`refs/tags/aes-ckrs/v0.8.0`、`refs/heads/aes-series/aes-pa-ases/main`、`refs/tags/aes-pa-ases/blueprint-compiler-v0.6.0`、`refs/tags/aes-pa-ases/fde-stack-v0.5.0`；以 `git ls-remote` + 下載 Release asset 實算 sha256/bytes 與 local/package manifest 比對。無 grant → `HOLD_NO_RELEASE`。
- Rollback：依 `implementation/rollback-plan.md`；整條 release train 回 LKG、不 force-push、不移動歷史 tags、不重封舊 ZIP；保留 `ROLLED_BACK_TO_LKG` receipt。

## 7. 最終交付閘門

- preflight READY（clean baseline） + selftest GREEN（25/25 positive + 25/25 HOLD + 15 mutants FAIL） + baseline RED raw + post 25/25 PASS；
- fresh adversarial review ACCEPT（0 blocking）；每個 blocker 已有對應 code/test/raw；
- asset SHA256SUMS、install→readback→rollback→LKG→reinstall raw；
- JSON/secret scan/clean worktree/remote readback（or explicit HOLD）/manifest；
- 全部 claim 為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；external J5/license optional nonblocking。
