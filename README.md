# AES — Agentic Engineering Stack（全棧工程閉環 Control Plane）

**AES** 是 **PA-ASES × CKRS** 的薄執行控制面（thin execution control plane）：以 Native Codex 的 Goal／Plan／subagent／worktree／resume 為宿主，把既有的三個外掛（PA-ASES Blueprint Compiler、PA-ASES FDE Stack、AES-CKRS）與單一 `aes-joint` profile family 串成可執行的全棧工程閉環。

> **現行版本基線**：**AES `0.11.0` / AMBP `2026.12.22-r12`**
> tag **`v0.11.0`**｜GitHub Release `v0.11.0`｜GitHub Actions `AES candidate validation`
> release ZIP `release/aes-0.11.0-plugin.zip`：**83 files、392,118 bytes、SHA-256 `abf8318a1c7c5e1aac5017834f83d22b78d2ae82b86abbdacc3af292edd856ee`**
> 本文件描述版本與操作方式；驗收、finalize、Mission E2E、remote readback 與 CI 狀態一律以 repo `evidence/r12/` 的實際收據為準（不在此重複宣稱未寫入的結果）。

## 1. 現行版本總覽

| 項目 | 值 |
|---|---|
| AES 產品版本 | `0.11.0` |
| AMBP revision | `2026.12.22-r12`（`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`；106 REQ／119 DAG／177 AC；106 committed outcomes = 14 active REQUIRED + 92 inherited） |
| 發布狀態 | `MAIN_PRIMARY_RELEASED_V0_11_0`（lock／profile／package） |
| Full-scope 驗收 | 以 `AMBP/r12/FULL-SCOPE-ACCEPTANCE.json`、`evidence/r12/full-scope/acceptance-result.json`、`fsar-review.json` 與 `state.db` 的實際收據為準（每次 fresh FSAR 後由 Main finalize 寫入） |
| Mission Gate E2E | 以 `evidence/r12/full-scope/mission-acceptance-e2e.json` 的實際收據為準（22 required cases） |
| 遠端交付 | `https://github.com/shw097-team/AES` 的 `main`、annotated tag `v0.11.0`、GitHub Release（4 assets）；狀態以 `research/aes-fullstack-r12-2026-12-22/delivery-evidence/remote-readback.json` 與 repo `evidence/r12/remote-readback.json` 的實測 readback 為準 |
| Runtime | `V0110_FSCL_R12_IMPLEMENTED_LOCAL_TESTED`（R2-P8 維持 `IMPLEMENTED_LOCAL_TESTED`） |
| 外掛綁定 | Blueprint Compiler `0.5.0`、FDE Stack `0.4.0`、CKRS `0.7.0`（product pin CKRS `0.6.0`／tree `6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1`；mounted plugin tree `5419ce27e6eb5779fcafdb7d91f585e83d0dc8855af962ffb55fb73e483d7e46`） |
| 工具鏈 | OpenSpec `2.4.1`、mise `2026.12.14`、REA `7.2.0`、zizmor `1.33.1`、Node `24.24.0`、Python `3.11.9`、pytest `9.1.1`、Git `2.53.0` — 8/8 QUALIFIED_ACTIVE_CONSUMED（`core/toolchains/r12-toolchain.json`） |
| 本地證據 scope | `TEST_ENV_ONLY`；`host_authenticity_verified=false`；FSAR 獨立性 `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE 固定 `DESCRIPTIVE_ONLY` |
| 非阻斷可選（不影響全功能、不提醒） | 作品授權選擇（`PENDING_ALL_RIGHTS_RESERVED` 為非阻斷可選）、外部獨立評測、J5／宿主簽章；GitHub ruleset／required checks 不變 |

## 2. 全棧工程閉環如何運作

```text
Owner（單一非工程背景 Owner）
  └─ Native Codex 宿主：Goal / Plan / subagents / worktree / sandbox / auto-review / resume
       └─ AES thin control plane（唯一 mission / activation / grant / lease / effect / acceptance 決策者）
            ├─ DOP：purpose=PERSONAL_PRIVATE_COMMUNITY、nonblocking 三項、owner_decisions 過濾
            ├─ RCC：closure contract + ledger（plan_revision / contract_digest / exact-case / dependency）
            ├─ FSCL：FSOC v2（106 committed outcomes）＋Oracle Lock＋scope preservation＋Mission Gate
            ├─ FSAR：fresh-context 全量獨立審查（immutable snapshot、read-only、無終態權）
            ├─ 外部 detached trust anchor：root_mode=snapshot|repo、完整 TCB pins、release/ledger/raw/evidence/snapshot pins
            ├─ TRC：工具義務 → 真實命令 qualification → probe / sha256 / 授權 / rollback / consumption 收據
            ├─ JIT：14 能力逐 task 全量考慮（INVOKED / NOT_TRIGGERED / BLOCKED / SKIPPED_BY_POLICY）
            ├─ SBB-LI：單核雙入口 decision + output digest + candidate fit-gap / why-reject
            ├─ EDL：真實 repo 缺陷紅→修補→同 oracle 綠（r12 D5/D6）
            ├─ PA Blueprint Compiler `0.5.0`：OIRP／AMBP compile／4 PACK／bundle／OpenSpec／acceptance
            ├─ PA FDE Stack `0.4.0`：SBB／Execute／RCA Specialist／Assure／Deliver／strict gate
            └─ AES-CKRS `0.7.0`：research／knowledge-search／technical-investigation／AIKD／strict handoff／tree pin
```

- **無第四 plugin／runtime／scheduler／daemon／第二 canonical writer**；Main 是唯一 canonical writer，子代理只在互斥 write scope 合作。
- **整合閘門**：`python -B -m aes loop audit` 一次驗證 DOP＋RCC＋TRC＋JIT＋EDL＋FSOC（含 anchor 與 snapshot 契約），輸出 `AES_LOOP_AUDIT_RECEIPT`（`STRUCTURAL_PASS_ONLY`、`can_accept_mission=false`）；任一缺件／tamper／registry error／版本漂移 → `FAIL_CLOSED` exit 1。
- **Mission 終態**：只有 `orchestrator.verify_accept(MISSION)` 能寫入 Mission ACCEPTED；必須有 `full_scope_evidence` DB 信任註冊（trusted runner sha）與同 digest 的 `acceptance_bindings`；`RoundGuard.finish(ACCEPTED)` 在整合 DB 缺 binding 時回 `ACCEPTANCE_BINDING_REQUIRED`。
- **可追溯的防重封**：FSAR 候選 snapshot 以外部 detached anchor 釘住 TCB code hashes（全部 `src/aes/*.py` + verifier／E2E／scan scripts）、contract pins、candidate subject/build digest、release ZIP／plugin-dist tree、ledger／binding／raw exact set、evidence pins、snapshot MANIFEST／REVIEW-BRIEF bytes；finalize 時另加 review seal。repo 根目錄 `main` 與 snapshot 使用不同 `root_mode`，layout 永不由可刪除 marker 推斷。

## 3. r12 完整檢查、審查與缺口修補重點

### 3.1 FSOC v2 全量 committed universe
- `AMBP/full_scope/scope.json`：schema v2、scope_revision 12、**106 committed outcomes = 14 active REQUIRED（`OUT-REQ-AES-093..106`）+ 92 inherited（r10 72 + r11 20）**。
- active outcome 具 typed 欄位 `task_ids`／`capability_ids`／`priority`／`acceptance_kind`／`oracle_env`／`source_refs`／`cases`；inherited 每項具 `parent_revision`／`parent_bundle_digest`／`parent_evidence_ref`／`preservation_status`。
- `owner_authority_ref`（`AMBP/OWNER-AUTHORIZATION-2026-12-22-r14.md`）與 `source_manifest_ref`（`AMBP/sources.json`）必須 resolve repo 內檔並核 SHA-256；scope 變更／降級必須有真實 CR／authority 檔與 sha。
- scope digest `317968a9b75464b8b00bacb78306ed8616e56c6d64ad5e511de6eecc435b60bf`；oracle digest `a594d19381d4744ea5b38b4427a75c8d15784b24a941876e76508212e019d0e3`。

### 3.2 Oracle Lock、trust anchor 與動態 DAG
- Oracle Lock 22 cases `AC-AES-156..177`：每 case `outcome_id` 必須等於 scope 宣告；metric 只驗 threshold schema（op／unit／value），不得用 spec 自證；DESIGN 變更只可由合法 CR sha 放行。
- `full_scope_evidence` SQLite table：`scripts/full_scope_gate.py finalize --state` 註冊可信 bundle digest 與 runner SHA-256；`verify_accept(MISSION)` 未註冊回 `MISSION_SCOPE_UNTRUSTED`。
- `plan_registry.revise_plan` 同交易撤銷舊 tickets／grants、release 舊 leases、將舊 task_results 標 `REVISION_INVALIDATED`、保留 applied effects、回報 unknown effects。
- SBB decision 必須有 `output_digest` 與 candidate `name`／`disposition`／`fit_gap`／`why_or_reject`；JIT strict trigger 必須等於 structured features 派生集合與 `trigger_basis`；TRC probe 必須 returncode=0、observed version=pin、executable sha 對齊，consumer receipt 必須 exit=0、command 非空、input digest=probe output sha。

### 3.3 真實缺陷 EDL Tier B（D5／D6）
- **D5**：任意 `authorized_change_ref` 曾可放行 oracle 降級 → 修補為必須真實 authority/CR 檔＋SHA-256。
- **D6**：oracle case-outcome 曾可對調 → 修補為精確映射與 metric schema 分離。
- 證據：`evidence/r12/dogfood/red-r12.json`、`before-manifest.json`、`after-r12.json`、`after-manifest.json`、`edl-r12-report.json`（`status=IMPROVED`、`same_oracle=true`、`same_oracle_basis=before_after_run_manifest_oracle_digest_equal`、`regression_failures=0`；tokens/cost `NOT_MEASURED`）。

### 3.4 FSAR-R12-43／50／51 與 r12 trust hardening
- **FSAR-R12-43 根因**：舊 `full_scope` 只驗候選 root 內自洽；release ZIP、manifest、ledger／binding、raw stdout、pytest-aes、secret-scan 可同步重封。
- **對策**：外部 detached trust anchor＋完整 TCB pins＋受保護 evidence pins；`trust_anchors.py` explicit `root_mode`（`snapshot`／`repo`），不再由可刪除 marker 或 `.git` 推斷 layout；`full_scope.validate_snapshot_manifest` 驗 rows／bytes／sha／duplicates／exact coverage／digest 自洽／symlink／`__pycache__`；`loop_audit` 重算 candidate subject/build 並比對 binding；strict pytest summary pin；review seal 重算驗證。
- **FSAR 收據**：每次候選皆由 fresh 獨立 context 全量唯讀審查；結果與 digest 寫入 `evidence/r12/full-scope/fsar-review.json`、`fsar-review-raw.md`；acceptance 寫入 `evidence/r12/full-scope/acceptance-result.json`、`AMBP/r12/FULL-SCOPE-ACCEPTANCE.json`；Mission E2E 寫入 `evidence/r12/full-scope/mission-acceptance-e2e.json`。本文件不預先宣稱審查結果；以實際收據為準。

### 3.5 AMBP r12 編制與封裝
- sources：**106 REQ／119 DAG／177 AC**；新增 `REQ-AES-093..106`、`T106..T119`、`AC-AES-156..177`；四 Blueprint／OpenSpec／bundle 重建；權威 `OWNER-AUTHORIZATION-2026-12-22-r14.md`／`CR-AES-029`。
- bundle digest `532f425b870fd474fb3af29e3d22c66d1c5b4f029209f5f7bd2b59555366dc9c`；content digest `91ad99e4996aaa9e155807946c1030ebf719879b276cd9ef16f712a9f560541f`。
- `release/aes-0.11.0-plugin.zip`：83 files、392,118 bytes、SHA-256 `abf8318a1c7c5e1aac5017834f83d22b78d2ae82b86abbdacc3af292edd856ee`；內含 runtime、toolchain registry、AMBP sources／acceptance／r12 與 helper scripts。
- 歷史 tags／ZIP bytes／evidence 不改寫；`gpt-upgrade-2026-12-21-v090/` 僅為歷史 0.9.0 GPT 平台升級包。

## 4. 安裝與升級

### 4.1 GPT 平台外掛（上傳 ZIP）
- 現行 GPT 升級包：`gpt-upgrade-2026-12-22-v0110/aes-0.11.0-plugin.zip`（與 `release/aes-0.11.0-plugin.zip` 位元組相同；archive root 為 `aes/`）；`README.md`、`SHA256SUMS.txt` 同資料夾。
- 上傳至 GPT 私人外掛的建立／更新入口 → 外掛名稱 `aes`、版本 `0.11.0`、skill `aes-workflow`；若平台保留舊版，先停用／移除舊外掛；不要手改宿主 plugin cache。

### 4.2 Codex 本地外掛
- 以官方 Codex plugin installer 指向 `plugin-dist/aes`（版本 `0.11.0`），或解壓 `release/aes-0.11.0-plugin.zip`（archive root 為 `aes/`）。
- 本地已備妥 staged 外掛：`C:\Projects\Agent_Workspace\AES_Workspace\codex-local-plugins\aes-0.11.0`（`aes/` + `.agents/plugins/marketplace.json`，display name `AES Local (0.11.0)`）。
- 驗證：
  ```powershell
  python -B .\aes\scripts\aes_cli.py version   # 0.11.0 / 2026.12.22-r12
  python -B .\aes\scripts\aes_cli.py doctor --root .\aes\runtime
  ```

### 4.3 平台外掛綁定
- 現行四外掛綁定：AES `0.11.0`、CKRS `0.7.0`、Blueprint Compiler `0.5.0`、FDE Stack `0.4.0`。本輪僅 AES 交付新 ZIP；其餘三者沿用既有版本／位元組（來源為各自的既有 release／cache）。

## 5. 快速驗證

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "$PWD\src"

python -B -m aes version
python -B -m aes loop audit --out evidence\r12\loop-audit.json
python -B -m aes loop status
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B scripts\secret_scan.py --out evidence\r12\secret-scan.json
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

> 注意：`trust_anchors` 的外部 detached anchor 位於 workspace `trust-store\r12-anchor.json`（非 repo 內）。在沒有 anchor 的環境（例如 GitHub Actions 乾淨 clone），需要 anchor 的整合測試會 **skip**，屬於預期的環境相容設計；完整 local acceptance 驗證請在具備 trust-store 的 AES workspace 執行。

### 驗收結果（TEST_ENV_ONLY；證據在 `evidence/r12/`）

| 項目 | 結果 | 證據 |
|---|---|---|
| AES full pytest | 以執行結果為準（需在 repo 根目錄、具 anchor 的環境執行；CI 無 anchor 時 anchor-dependent 測試 skip） | `evidence/r12/pytest-aes.txt` |
| PA full pytest | **750 passed, 1 skipped** | `evidence/r12/pytest-pa.txt` |
| CKRS plugin-dist tests | **45 passed** | `evidence/r12/pytest-ckrs.txt` |
| Loop audit | **STRUCTURAL_PASS_ONLY**（dop／rcc／trc／jit／edl／fsoc 全 ok；`can_accept_mission=false`） | `evidence/r12/loop-audit.json` |
| Toolchain | **8/8 QUALIFIED_ACTIVE_CONSUMED** | `core/toolchains/r12-toolchain.json`、`evidence/r12/toolchain/` |
| EDL Tier B | **IMPROVED**（D5/D6，`same_oracle=true`，`regression_failures=0`） | `evidence/r12/dogfood/edl-r12-report.json` |
| FSAR | 以 fresh-context 審查收據為準 | `evidence/r12/full-scope/fsar-review.json`、`fsar-review-raw.md` |
| Full-scope Mission Gate | 以 finalize 寫入的收據為準 | `AMBP/r12/FULL-SCOPE-ACCEPTANCE.json`、`evidence/r12/full-scope/acceptance-result.json` |
| Mission E2E | 以 E2E 收據為準 | `evidence/r12/full-scope/mission-acceptance-e2e.json` |
| Secret scan | 以 `evidence/r12/secret-scan.json`、`secret-scan-post.json` 為準 | `evidence/r12/secret-scan.json`、`secret-scan-post.json` |
| Install probe | 以 `evidence/r12/install-probe.json` 為準 | `evidence/r12/install-probe.json` |
| Delivery manifest | 以 `python -B -m aes verify-manifest ...` 的輸出為準 | `DELIVERY-MANIFEST.json` |
| GitHub Actions | 以 remote readback 記錄的 Actions conclusion 為準 | `evidence/r12/remote-readback.json`、`research/.../delivery-evidence/remote-readback.json` |

## 6. Repo 結構

```text
AES/
├─ README.md / AGENTS.md                 # 本首頁與工程 Agent 入口
├─ RELEASE-v0.11.0.md / CLOSEOUT.md / HANDOFF.md
├─ src/aes/                              # AES control plane（orchestration/orchestrator/plan_registry/round_guard/closure/full_scope/trust_anchors/tool_realization/capability_routing/purpose/loop_audit/cli 等）
├─ core/                                 # aes-joint profile、contracts、policies、AES.lock.json、toolchains/r12-toolchain.json
├─ scripts/                              # full_scope_gate.py、e2e_mission_acceptance_r12.py、qualify_toolchain_r12.py、edl_r12_runner.py、secret_scan.py 等
├─ AMBP/                                 # sources.json、GOAL、MASTER-BLUEPRINT、blueprint/01..04、bundle/、openspec/、acceptance/cases.tsv、r10/、r11/、r12/、full_scope/、governance/CR-REGISTER.md
├─ evidence/r12/                         # toolchain probes、capability routing receipts、EDL、loop audit、full-scope（FSAR/acceptance/E2E）、pytest raw、secret scan、install probe、release receipt、self-check、state.db
├─ evidence/r10/、evidence/r11/ 等       # 歷史證據保留不改寫
├─ release/                              # aes-0.5.0…aes-0.11.0-plugin.zip（歷史 bytes 保留）
├─ gpt-upgrade-2026-12-21-v090/          # 歷史 0.9.0 GPT 平台套件（唯讀，非現行）
├─ gpt-upgrade-2026-12-22-v0110/         # 現行 GPT 平台升級包（AES 0.11.0 ZIP＋README＋SHA256SUMS）
├─ plugin-dist/aes/                      # Codex plugin package（runtime 與 repo 同步）
├─ tests/                                # contract／runtime 測試；r12 新測試在 tests/test_ambp_r12_upgrade.py
└─ DELIVERY-MANIFEST.json                # 全 repo delivery manifest
```

## 7. 邊界與非阻斷
- 本地證據一律 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；FSAR 獨立性為 `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；外部 anchor 位於同使用者可寫的 workspace trust-store，屬程式性隔離而非 host-level attestation。
- 外部獨立評測、J5／宿主簽章、作品授權為非阻斷可選；不改 GitHub ruleset／required checks。
- 歷史 tags（v0.5.0–v0.10.0）、ZIP bytes、evidence 不改寫；原始上游 workspace 唯讀。
- 單一 Owner／Main；無第四 runtime／scheduler／daemon；CEE 固定 `DESCRIPTIVE_ONLY`。
