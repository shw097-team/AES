# HANDOFF — AMBP r16 → 全新 SESSION 接續施工

## 1. 一眼看懂的現況

- **狀態:** COMPLETE／`CONSTRUCTION_BASELINE_READY`；fresh independent review r2 **ACCEPT 0 blocking**（1 non-blocking doc-only N2）。
- **Reviewed core commit:** `4ddb4dd04b4e2b8c852d791ea9f3072bff4b0789`（branch `ambp-r16-20261224`）。T09 evidence follow-up commit 只加 `AMBP/r16/evidence/research-run/` 快照，不改 core；最終 branch head 以 `delivery/remote-readback.json` 與 root `FINAL-REMOTE-READBACK-2026-12-24-r16.json` 為準。
- **本地 canonical deliverable（不是候選／可棄層）:** `research/aes-ambp-r16-upgrade-2026-12-24/deliverable/AMBP/r16/`；support：`deliverable/support/src/aes/full_scope.py`、`deliverable/support/v1/tests/test_ambp_r16_upgrade.py`。
- **Repo:** `https://github.com/shw097-team/AES.git`；branch `ambp-r16-20261224`；AES `main` 維持 `e1b0f5642c3e38be654b698c833f970c558f44f8`（未併 main，見第 5 節）。
- **Claim ceiling:** `TEST_ENV_ONLY`；`host_authenticity_verified=false`。

## 2. 先讀（順序）

1. 本檔 → `CLOSEOUT.md` → `SESSION-STATUS.json`
2. `deliverable/AMBP/r16/README.md` → `IMPLEMENTATION-ENTRY.md` → `MASTER-BLUEPRINT.md`
3. `deliverable/AMBP/r16/dag.tsv`（235 rows）、`acceptance/cases.tsv`（306 AC；AC-AES-229..306 全 `PLANNED_FOR_CONSTRUCTION`）、`TRACEABILITY.tsv`
4. `deliverable/AMBP/r16/full_scope/scope.json`、`full_scope/oracle-lock.json`（26 new + 130 inherited outcomes；78 oracle cases）
5. `deliverable/AMBP/r16/governance/R16-CHANGE-REQUESTS.tsv`（26 CR 全 `OPEN_FOR_CONSTRUCTION`）、`OWNERSHIP-ENFORCEMENT.json`、`R16-DECISION-RECORDS.json`（DR-R16-004 SemVer 列車仍 `PROPOSED`，未經 Owner 不得自行固定）
6. `deliverable/AMBP/r16/evidence/OWNER-INTENT-ANCHORS.json`、`R16-ADDITIVE-DESIGN.json`、`R16-SOURCE-MANIFEST.json`
7. `lanes/reviewer/review.json`（r1 REJECT）→ `lanes/reviewer-r2/review.json`（r2 ACCEPT）

## 3. 下一 SESSION 真正要做的事（未完成）

本 SESSION 只交付**可施工的 AMBP r16 定案**，尚未實作 78 個新 AC。下一 SESSION 依 `dag.tsv` 全量施工，不可只取 MVP／sample／P0-only／optionalize：

- **先做 r15 overlay tasks T209–T225：** child runtime/packaging/consumer/E2E，依 dag 順序；scope 均在 owner_repo 的 `repo::path`。
- **再做 r16 RCA tasks T226–T235：** PA intent ledger（T226–T228）→ AES binding/gates（T229,T231）→ CKRS evidence boundary（T230,T234）→ regression/E2E/fixtures（T232,T233）→ governance/final audit（T235）。
- **狀態規則:** 78 新 AC 現為 `PLANNED_FOR_CONSTRUCTION`；必須真正寫出程式與 `planned:` 指定的 test 節點（53 個不同 paths，已 exactly-one task owner），取得 raw receipts 後才可按治理流程改狀態。禁止先改狀態、禁止改 oracle 讓 validator 變綠。
- **不可違反:** r14 130/208/228、r12 lineage、歷史 tags/ZIP bytes 不改；不新增第四 runtime/plugin/scheduler/daemon/planner 或第二 intent ledger；PA OIRP/Compiler 為唯一 intent ledger owner，AES 只綁 receipt/gate，CKRS 只消費 JSON 契約；單一 Owner／Main 是唯一 canonical writer。
- **N2 residual:** 描述文字仍寫「12 negative mutants」（實際 21）；下次 rebuild 改為 21，不影響 gates。

## 4. 如何驗證／恢復施工環境

Session 的三個 worktrees 已保留且 clean（皆為 pinned，可重現）：
- `workstreams\r16ws\AES`：branch `ambp-r16-20261224`（branch head；core commit `4ddb4dd` + evidence follow-up）
- `workstreams\r16ws\AES-CKRS`：detached `426ca61ab1258d45b0c65bbc0167d47887e9972b`
- `workstreams\r16ws\AES-PA-ASES`：detached `da459e56521005cfeb932fa2b881402e6799a4a2`

**注意：** 兩個 child snapshot worktrees 是 r16 validator 的 sibling-scope fixture（`aes.v1_audit.validate_v1_write_scopes` 會相對於 repo parent 找 `AES-CKRS` / `AES-PA-ASES`）；本次 T09 曾移除，validator 立即回報 161 個 `OWNERSHIP_WRITE_SCOPE_PATH_MISSING`，所以已原位還原並保留，不可誤刪。若未來 worktree 遺失，重建方式：
```powershell
$ws='C:\Projects\Agent_Workspace\AES_Workspace'
git -C "$ws\AES" worktree add "$ws\workstreams\r16ws\AES" ambp-r16-20261224
git -C "$ws\AES-CKRS" worktree add --detach "$ws\workstreams\r16ws\AES-CKRS" 426ca61ab1258d45b0c65bbc0167d47887e9972b
git -C "$ws\AES-PA-ASES" worktree add --detach "$ws\workstreams\r16ws\AES-PA-ASES" da459e56521005cfeb932fa2b881402e6799a4a2
Set-Location "$ws\workstreams\r16ws\AES"
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH="$PWD\src"
python -B AMBP/r16/validation/validate_r16.py --root .
python -B AMBP/r16/validation/validate_r16.py --root . --negative-tests
python -B -m pytest -q -p no:cacheprovider v1/tests/test_ambp_r16_upgrade.py
```

期望：self-check PASS 0 errors；negative 21/21 rejected；pytest 3 passed。只想唯讀查看可直接讀 `research\aes-ambp-r16-upgrade-2026-12-24\deliverable\AMBP\r16\`。若重新 push，憑證只可記憶體／子程序 env，不進 argv/log/artifact；不得 force push、覆寫歷史 tags/ZIP 或改 ruleset。

## 5. 邊界：為什麼未併入 main／未改主 DELIVERY-MANIFEST

- r16 Owner 授權（`OWNER-AUTHORIZATION-2026-12-24-r16.md`）只授權 additive AMBP r16 construction baseline 升級與工作產物 push/readback；明確不代表 runtime 升格、release 發布或版本列車核准。
- AES main `e1b0f56` 是 v1.0.0 loop1 r2 release，已有 sealed subject digest、DELIVERY-MANIFEST（1962 files）、final gate/anchor/release evidence；直接把 r16 併 main 會改主 manifest/subject/sealed evidence，需另行 Owner 授權並重跑 finalize/release 管線。因此本次依授權只推到專用 branch、更新本地 canonical deliverable；**main 與其 DELIVERY-MANIFEST 未改，這是刻意邊界不是漏升格**。
- 若未來 Owner 授權把 r16 併 main：在合併後工作樹重生 `AMBP/r16/evidence/R14-BASELINE-MANIFEST.json`（remote main 已改 `AMBP/r14/FULL-SCOPE-ACCEPTANCE.json`）、`R16-SOURCE-MANIFEST.json` 與 receipts，重跑 validator；再依 loop1 管線重生主 manifest/final gate/anchor 並做 fresh review/readback。

## 6. 證據與位置索引

- Research run 根：`research\aes-ambp-r16-upgrade-2026-12-24\`（`GOAL.md`、`PLAN.md`、`TASKS.md`、`DAG.tsv`、`CLOSEOUT.md`、`SESSION-STATUS.json`、`delivery-manifest.json`）
- Reviewed core 證據：`deliverable\AMBP\r16\evidence\R16-SELF-CHECK.json`、`R16-NEGATIVE-TESTS.json`、`R16-PA-COMPILE-RECEIPT.json`、`R16-PA-BUNDLE-VALIDATION.json`、`R16-FULL-SCOPE-BUILD.json`、`R16-SOURCE-MANIFEST.json`、`R14-BASELINE-MANIFEST.json`
- 審查：`lanes\reviewer\`（r1）、`lanes\reviewer-r2\`（r2 ACCEPT）
- Push/readback：`lanes\push\`、`delivery\remote-readback.json`、root `FINAL-REMOTE-READBACK-2026-12-24-r16.json`
- Audit/hygiene：root `PROMOTION-AUDIT-2026-12-24-r16.json`、`CLEANUP-MANIFEST-2026-12-24-r16.json`；前一個 session 文件保存於 `archive\session-closeout-2026-12-24-loop1-r2\`
- Canonical deliverable：`deliverable\AMBP\r16\` + `deliverable\support\`；交付 manifest/SHA/scan/readback：`delivery\`

## 7. 禁止事項 / 常見陷阱

- 不要把本交付說成 runtime 已實作、release 已發布或 `host_authenticity_verified=true`。
- 不要把 `PLANNED_FOR_CONSTRUCTION` 的 78 AC 當 PASS；不要改 oracle／validator 降 gate；不要重用未修正的舊 r1 狀態。
- 不要把 `deliverable\AMBP\r16\` 複製品當可改來源；要改 core 必須在 branch worktree 改、重建 bundle/receipts 並重新 fresh review。
- 不要刪 archive 內舊 session 文件、歷史 review、push receipts、Owner anchors 或 r14 bytes。
