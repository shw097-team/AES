# CLOSEOUT — AES 全棧 v0.11.0 / AMBP 2026.12.22-r12（結案）

| 組件 | 版本 | AMBP | 判定 |
|---|---|---|---|
| AES | **0.11.0** | `2026.12.22-r12` | 主用＋可執行施工；發布 tag `v0.11.0` |
| AES-PA-ASES | Blueprint Compiler `0.5.0`／FDE Stack `0.4.0` | 不變 | 沿用（plugin bindings） |
| AES-CKRS | `0.7.0`（product pin `0.6.0`，tree `6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1`） | 不變 | 沿用（plugin bindings） |

> 本文件記錄 r12 版本里程碑。**驗收、finalize、Mission E2E、CI 與遠端 readback 的最終狀態，一律以 `evidence/r12/`（`full-scope/`、`RELEASE-RECEIPT.json`、`remote-readback.json`）的實際收據為準**；每次 in-subject 變更後皆須重跑 oracle → snapshot → fresh FSAR → finalize → E2E，不預先宣稱未寫入的結果。

## 1. 本輪（r12）完成

- **四路獨立反查**（唯讀子代理）：blueprint conformance、runtime fail-open audit、source reverse、packaging drift；RCA 分類為 P0／P1／P2 並對應 `AMBP/r12/DESTRUCTIVE-GAP-TESTS.json`。
- **FSOC v2 全量 committed universe**：106 outcomes（14 active `REQ-AES-093..106` + 92 inherited r10/r11）；typed fields、authority/source sha、parent digest、lineage `verified_same_outcome`。
- **Oracle Lock／scope preservation**：22 exact cases、case-outcome 精確映射、metric schema 分離、CR/authority 真檔 sha、parent digest 與 revision+1。
- **Mission trust anchor**：`full_scope_evidence` DB table；`full_scope_gate finalize --state` 註冊 bundle 與 runner SHA-256；`verify_accept(MISSION)` 未註冊回 `MISSION_SCOPE_UNTRUSTED`；`RoundGuard.finish(ACCEPTED)` 在整合 DB 需同 digest `acceptance_bindings`。
- **動態 DAG**：`plan_registry.revise_plan` 同交易撤銷 stale tickets/grants、release leases、invalidate task_results、保留 applied effects、回報 unknown effects。
- **SBB-LI／JIT／TRC**：SBB decision `output_digest`＋candidate fit-gap/why-reject；JIT strict derived `trigger_basis`＋raw/consumption receipt digest；TRC probe returncode/version/executable sha＋consumer exit/command/input_digest；`loop_audit` 對 registry `errors` fail-closed。
- **EDL Tier B（D5／D6）**：`scripts/edl_r12_runner.py` 產生 before/after run manifests；`same_oracle` 由 manifest oracle digest 相等計算；`regression_failures` 動態計算；tokens/cost `NOT_MEASURED`。
- **AMBP r12**：106 REQ／119 DAG／177 AC；`REQ-AES-093..106`、`T106..T119`、`AC-AES-156..177`；四 Blueprint、OpenSpec、bundle 重建。
- **FSAR 全量審查與 trust hardening（含 R12-43/50/51）**：外部 detached trust anchor（`root_mode=snapshot|repo`、完整 TCB pins、contract/candidate/release/ledger/raw/evidence/snapshot pins、finalize review seal）；snapshot harness 不得由可刪除 marker／`.git` 降級；`validate_snapshot_manifest` 驗 rows／duplicates／coverage／digest／symlink／pycache；`loop_audit` 重算 subject tree；strict pytest summary pin（任何 failed/error summary 皆拒，含「先 allowed passing line 後 failed-first summary」與重複 summary 偽造）；fresh independent FSAR 審查（收據寫入 `evidence/r12/full-scope/`）。
- **文件／版本漂移修補（首頁重構）**：README／AGENTS 依 0.11.0／r12 完整重構（外部 anchor 模型、root_mode、完整 TCB、CI 無 anchor skip 設計、in-subject 變更必須重驗 FSAR 的流程、GPT 升級包與本地 Codex 外掛 staged 路徑）；CLOSEOUT／HANDOFF／RELEASE notes／CR-REGISTER 同步；歷史 0.9.0 GPT 套件標示為歷史。
- **封裝與升級包**：`release/aes-0.11.0-plugin.zip`（83 files、392,118 bytes、SHA-256 `abf8318a1c7c5e1aac5017834f83d22b78d2ae82b86abbdacc3af292edd856ee`）；GPT 升級包 `gpt-upgrade-2026-12-22-v0110/`（AES ZIP＋README＋SHA256SUMS＋整包 archive）；本地 Codex 外掛 staged `codex-local-plugins/aes-0.11.0`；lock/profile/plugin-dist 同步；`DELIVERY-MANIFEST.json` 重建驗證；secret scan、loop audit、install probe 收據在 `evidence/r12/`。

## 2. 驗收收據（TEST_ENV_ONLY；以檔案為準）

- AES full pytest：`evidence/r12/pytest-aes.txt`（pre-FSAR 與 post-finalize 數字依 `AMBP/r12/FULL-SCOPE-ACCEPTANCE.json` 狀態而異；`failures=0` 為必要條件）
- PA full pytest：`evidence/r12/pytest-pa.txt`；CKRS plugin-dist tests：`evidence/r12/pytest-ckrs.txt`
- Loop audit：`evidence/r12/loop-audit.json`（`STRUCTURAL_PASS_ONLY`、`can_accept_mission=false`）
- Toolchain：`core/toolchains/r12-toolchain.json`（8/8 `QUALIFIED_ACTIVE_CONSUMED`）；EDL：`evidence/r12/dogfood/edl-r12-report.json`
- FSAR／Full-scope／Mission E2E：`evidence/r12/full-scope/fsar-review.json`、`fsar-review-raw.md`、`acceptance-result.json`、`mission-acceptance-e2e.json`、`AMBP/r12/FULL-SCOPE-ACCEPTANCE.json`、`evidence/r12/state.db`
- Secret scan：`evidence/r12/secret-scan.json`、`secret-scan-post.json`；Install probe：`evidence/r12/install-probe.json`；Manifest：`DELIVERY-MANIFEST.json`
- 遠端交付：`evidence/r12/RELEASE-RECEIPT.json`、`evidence/r12/remote-readback.json`、`research/aes-fullstack-r12-2026-12-22/delivery-evidence/remote-readback.json`

## 3. 遠端交付（Owner 核准；使用本機憑證）
- Repo：`https://github.com/shw097-team/AES`；`main` 已推送；annotated tag `v0.11.0`；GitHub Release `v0.11.0`（assets：plugin ZIP、DELIVERY-MANIFEST、RELEASE notes、SHA256SUMS）。
- GitHub Actions `AES candidate validation` 與 remote readback：以 `delivery-evidence/remote-readback.json` 與 repo `evidence/r12/remote-readback.json` 記錄之 conclusion／tag commit 為準。
- 本地指定資料夾：`codex-local-plugins/aes-0.11.0`（extracted plugin＋marketplace）；GPT 平台升級 ZIP：`gpt-upgrade-2026-12-22-v0110/aes-0.11.0-plugin.zip`（repo 與 workspace 各一份）。

## 4. 邊界
- `TEST_ENV_ONLY`、`host_authenticity_verified=false`、FSAR `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`、CEE `DESCRIPTIVE_ONLY`。
- 外部 anchor 位於同使用者可寫 workspace 的程式性隔離，非 host-level attestation。
- 外部評測／J5／作品授權非阻斷可選；ruleset 不改；歷史 tags／ZIP bytes／evidence 不改寫；無第四 runtime／scheduler。
