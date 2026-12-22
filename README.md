# AES — Agentic Engineering Stack（全棧工程閉環 Control Plane）

**AES** 是 **PA-ASES × CKRS** 的薄執行控制面（thin execution control plane）：以 Native Codex 的 Goal／Plan／subagent／worktree／resume 為宿主，把既有的三個外掛（PA-ASES Blueprint Compiler、PA-ASES FDE Stack、AES-CKRS）與單一 `aes-joint` profile family 串成可執行的全棧工程閉環。

> 現行基線：**AES `0.11.0` / AMBP `2026.12.22-r12`**（主用＋可執行施工）｜tag **`v0.11.0`**｜release ZIP `release/aes-0.11.0-plugin.zip`（82 files、383,970 bytes、SHA-256 `543e6c5b87b2ee8da4a1f09c89d272a644dddf4c7bcaed1dc3711a405a80c075`）

## 1. 現行版本總覽

| 項目 | 值 |
|---|---|
| AES 產品版本 | `0.11.0` |
| AMBP revision | `2026.12.22-r12`（`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`） |
| Package release | `MAIN_PRIMARY_RELEASED_V0_11_0`（Owner 判定 `RELEASED_MAIN_PRIMARY_V0_11_0`）；本輪交付 tag `v0.11.0`（遠端狀態以 `evidence/r12/remote-readback.json` 為準） |
| Runtime | `V0110_FSCL_R12_IMPLEMENTED_LOCAL_TESTED`（R2-P8 維持 `IMPLEMENTED_LOCAL_TESTED`） |
| 外掛綁定 | Blueprint Compiler `0.5.0`、FDE Stack `0.4.0`、CKRS `0.7.0`（product pin CKRS `0.6.0`／tree `6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1`；mounted plugin tree `5419ce27e6eb5779fcafdb7d91f585e83d0dc8855af962ffb55fb73e483d7e46`） |
| 工具鏈 | OpenSpec `2.4.1`、mise `2026.12.14`、REA `7.2.0`、zizmor `1.33.1`、Node `24.24.0`、Python `3.11.9`、pytest `9.1.1`、Git `2.53.0` — 8/8 QUALIFIED_ACTIVE_CONSUMED（`core/toolchains/r12-toolchain.json`） |
| 本地證據 scope | `TEST_ENV_ONLY`；`host_authenticity_verified=false` |
| 非阻斷可選（不影響全功能、不提醒） | 作品授權選擇、外部獨立評測、J5／宿主簽章；GitHub ruleset／required check 不變 |
| CEE | 固定 `DESCRIPTIVE_ONLY`；不恢復已撤回的相對優勢 claim |

## 2. 全棧工程閉環如何運作

```text
Owner（單一非工程背景 Owner）
  └─ Native Codex 宿主：Goal / Plan / subagents / worktree / sandbox / auto-review
       └─ AES thin control plane（唯一 mission / activation / grant / lease / effect / acceptance 決策者）
            ├─ DOP：purpose=PERSONAL_PRIVATE_COMMUNITY、nonblocking 三項、owner_decisions 過濾
            ├─ RCC：closure contract + ledger（plan_revision / contract_digest / exact-case / dependency）
            ├─ FSCL：FSOC v2（106 committed outcomes）＋Oracle Lock＋scope preservation＋Mission Gate
            ├─ FSAR：distinct-context 全量獨立審查（immutable snapshot、read-only、無終態權）
            ├─ TRC：工具義務 → 真實命令 qualification → probe / sha256 / 授權 / rollback / consumption 收據
            ├─ JIT：14 能力逐 task 全量考慮（CKRS 6、PA-ASES 7、AES 1；INVOKED/NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY）
            ├─ SBB-LI：單核雙入口 decision + output digest + candidate fit-gap / why-reject
            ├─ EDL：真實 repo 缺陷紅→修補→同 oracle 綠；r12 D5（任意 CR 放行降級）／D6（oracle outcome 對調）以 paired run manifests 驗證 same_oracle
            ├─ PA Blueprint Compiler `0.5.0`：OIRP／AMBP compile／4 PACK／bundle／OpenSpec／acceptance
            ├─ PA FDE Stack `0.4.0`：SBB／Execute／RCA Specialist／Assure／Deliver／strict gate
            └─ AES-CKRS `0.7.0`：research／knowledge-search／technical-investigation／AIKD／strict handoff／tree pin
```

- **無第四 plugin／runtime／scheduler／daemon／第二 canonical writer**；Main 是唯一 canonical writer，子代理只在互斥 write scope 合作。
- **整合閘門**：`python -B -m aes loop audit` 一次驗證 DOP＋RCC＋TRC＋JIT＋EDL＋FSOC 投影，輸出 `AES_LOOP_AUDIT_RECEIPT`（`STRUCTURAL_PASS_ONLY`、`can_accept_mission=false`）；任一缺件／tamper／registry error／版本漂移 → `FAIL_CLOSED` exit 1。
- **Mission 終態**：只有 `orchestrator.verify_accept(MISSION)` 能寫入 Mission ACCEPTED；必須有 `full_scope_evidence` DB 信任註冊（trusted runner sha）與同 digest 的 `acceptance_bindings`；`RoundGuard.finish(ACCEPTED)` 在整合 DB 缺 binding 時回 `ACCEPTANCE_BINDING_REQUIRED`。
- **狀態誠實**：所有本地收據固定 `TEST_ENV_ONLY`、`host_authenticity_verified=false`，不冒充宿主簽章、J5 或 formal qualification。

## 3. r12 完整檢查、審查與缺口修補重點

### 3.1 FSOC v2 全量 committed universe

- `AMBP/full_scope/scope.json`：schema v2、scope_revision 12、**106 committed outcomes = 14 active REQUIRED（`OUT-REQ-AES-093..106`）+ 92 inherited（r10 72 + r11 20）**；`committed_outcome_count=106`。
- active outcome 具 typed 欄位 `task_ids`／`capability_ids`／`priority`／`acceptance_kind`／`oracle_env`／`source_refs`／`cases`；inherited 每項具 `parent_revision`／`parent_bundle_digest`／`parent_evidence_ref`／`preservation_status`。
- `owner_authority_ref`（`AMBP/OWNER-AUTHORIZATION-2026-12-22-r14.md`）與 `source_manifest_ref`（`AMBP/sources.json`）必須 resolve repo 內檔並核 SHA-256；`parent_scope_digest` 必須等於 parent digest 且 revision+1；scope 變更／降級必須有真實 CR／authority 檔與 sha。
- scope digest `aa21bd1a34f1b0bf552da8e66a00d9712cfaf0844b6229a3315aad28dbd5901e`；oracle digest `94f2b7c4a0d6efa14583e37633ca573961bd2f3f88bde38fe8b2bcaa6c1d874c`。

### 3.2 Oracle Lock、trust anchor 與動態 DAG

- Oracle Lock 22 cases `AC-AES-156..177`：每 case `outcome_id` 必須等於 scope 宣告；metric 只驗 threshold schema（op／unit／value），不得用 spec 自證；DESIGN 變更只可由合法 CR sha 放行。
- `full_scope_evidence` SQLite table：`scripts/full_scope_gate.py finalize --state` 註冊可信 bundle digest 與 runner SHA-256；`verify_accept(MISSION)` 未註冊回 `MISSION_SCOPE_UNTRUSTED`，runner sha／scope／oracle／ledger／subject／build／plan／revision 任一不符 fail closed。
- `plan_registry.revise_plan` 同交易撤銷舊 tickets／grants、release 舊 leases、將舊 task_results 標 `REVISION_INVALIDATED`、保留 applied effects、回報 unknown effects。
- SBB decision 必須有 `output_digest`（canonical decision body）與 candidate `name`／`disposition`／`fit_gap`／`why_or_reject`；JIT strict trigger 必須等於 structured features 派生集合與 `trigger_basis`；TRC probe 必須 returncode=0、observed version=pin、executable sha 對齊，consumer receipt 必須 exit=0、command 非空、input digest=probe output sha。

### 3.3 真實缺陷 EDL Tier B（D5／D6）

- **D5**：任意 `authorized_change_ref` 曾可放行 oracle 降級 → 修補為必須真實 authority/CR 檔＋SHA-256；
- **D6**：oracle case-outcome 曾可對調 → 修補為精確映射與 metric schema 分離。
- 證據：`evidence/r12/dogfood/red-r12.json`、`before-manifest.json`、`after-r12.json`、`after-manifest.json`、`edl-r12-report.json`（`status=IMPROVED`、`same_oracle=true`、`same_oracle_basis=before_after_run_manifest_oracle_digest_equal`、`regression_failures=0`；tokens/cost `NOT_MEASURED`）。

### 3.4 AMBP r12 編制與封裝

- sources：**106 REQ／119 DAG／177 AC**；新增 `REQ-AES-093..106`、`T106..T119`、`AC-AES-156..177`；四 Blueprint／OpenSpec／bundle 重建；權威 `OWNER-AUTHORIZATION-2026-12-22-r14.md`／`CR-AES-029`。
- bundle digest `253733bafb966a341cd608d9c9bdc1e0e27bf1597ddaa85dd988217a52857bf3`；content digest `97237d1ccd3df30b7b5f0435231b54ae30f103084723c42cd79516745169fadc`。
- `release/aes-0.11.0-plugin.zip`：82 files、383,970 bytes、SHA-256 `543e6c5b87b2ee8da4a1f09c89d272a644dddf4c7bcaed1dc3711a405a80c075`；內含 runtime、toolchain registry、AMBP sources/acceptance/r12 與 helper scripts。
- `evidence/r12/install-probe.json`：tree match、LKG `release/aes-0.10.0-plugin.zip` present；`DELIVERY-MANIFEST.json` 重建並驗證。
- 歷史 tags／ZIP bytes／evidence 不改寫；`gpt-upgrade-2026-12-21-v090/` 僅為歷史 0.9.0 GPT 平台升級包，不是現行版本；本輪交付發佈物為 `release/aes-0.11.0-plugin.zip`，遠端 tag `v0.11.0`／Release／CI 的 readback 記錄於 `evidence/r12/remote-readback.json`（未寫入前不宣稱遠端已完成）。

## 4. 安裝與升級

### 4.1 Codex 本地外掛

- 以官方 Codex plugin installer 指向 `plugin-dist/aes`（版本 `0.11.0`），或解壓 `release/aes-0.11.0-plugin.zip`（archive root 為 `aes/`）。
- 驗證：
  ```powershell
  python -B .\aes\scripts\aes_cli.py version   # 0.11.0 / 2026.12.22-r12
  python -B .\aes\scripts\aes_cli.py doctor --root .\aes\runtime
  ```

### 4.2 平台外掛

- 現行四外掛綁定：AES `0.11.0`（`release/aes-0.11.0-plugin.zip`）、CKRS `0.7.0`、Blueprint Compiler `0.5.0`、FDE Stack `0.4.0`。
- `gpt-upgrade-2026-12-21-v090/` 為 0.9.0 時代歷史套件，不含 0.11.0 封裝；不得當作現行安裝來源。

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

### 驗收結果（TEST_ENV_ONLY；證據在 `evidence/r12/`）

| 項目 | 結果 | 證據 |
|---|---|---|
| AES full pytest | **全量綠（0 failed）** | `evidence/r12/pytest-aes.txt` |
| PA full pytest | **750 passed, 1 skipped** | `evidence/r12/pytest-pa.txt` |
| CKRS plugin-dist tests | **45 passed** | `evidence/r12/pytest-ckrs.txt` |
| Loop audit | **STRUCTURAL_PASS_ONLY**（dop/rcc/trc/jit/edl/fsoc 全 ok；can_accept_mission=false） | `evidence/r12/loop-audit.json` |
| Toolchain | **8/8 QUALIFIED_ACTIVE_CONSUMED**（probe＋consumer receipts） | `core/toolchains/r12-toolchain.json`、`evidence/r12/toolchain/` |
| EDL Tier B | **IMPROVED**（D5/D6，same_oracle=true，regression_failures=0） | `evidence/r12/dogfood/edl-r12-report.json` |
| Secret scan | **0 findings** | `evidence/r12/secret-scan.json` |
| Install probe | **PASS_TREE_MATCH_LKG_PRESENT** | `evidence/r12/install-probe.json` |

本表為 FSAR 前可重複驗證的本地結果。FSAR 獨立全量審查與 Full-Scope Mission Gate 的證據位於 `evidence/r12/full-scope/`（`fsar-review.json`、`ledger.json`、`binding.json`、`raw/`）；FSAR ACCEPT 後由 Main finalize 寫入 `evidence/r12/full-scope/acceptance-result.json`、`evidence/r12/full-scope/mission-acceptance-e2e.json` 與 `AMBP/r12/FULL-SCOPE-ACCEPTANCE.json`。遠端交付（GitHub Actions validate／tag／Release）以 `evidence/r12/remote-readback.json` 與 `evidence/r12/RELEASE-RECEIPT.json` 為準（交付後寫入）。

## 6. Repo 結構

```text
AES/
├─ README.md / AGENTS.md                 # 本首頁與工程 Agent 入口
├─ RELEASE-v0.11.0.md / CLOSEOUT.md / HANDOFF.md
├─ src/aes/                              # AES control plane（orchestration/orchestrator/plan_registry/round_guard/closure/full_scope/tool_realization/capability_routing/purpose/loop_audit/cli）
├─ core/                                 # aes-joint profile、contracts、policies、AES.lock.json、toolchains/r12-toolchain.json
├─ scripts/                              # qualify_toolchain_r12.py、edl_r12_runner.py、full_scope_gate.py、e2e_mission_acceptance_r12.py、closure_preflight.py、secret_scan.py 等
├─ AMBP/                                 # sources.json、GOAL、MASTER-BLUEPRINT、blueprint/01..04、bundle/、openspec/、acceptance/cases.tsv、r10/、r11/、r12/、full_scope/、governance/CR-REGISTER.md
├─ evidence/r12/                         # toolchain probes、capability routing receipts、EDL red/after/manifests、loop audit、fsar full-scope、pytest raw、secret scan、install probe、release receipt、self-check
├─ evidence/r10/、evidence/r11/ 等       # 歷史證據保留不改寫
├─ release/                              # aes-0.5.0…aes-0.11.0-plugin.zip（歷史 bytes 保留）
├─ gpt-upgrade-2026-12-21-v090/          # 歷史 0.9.0 GPT 平台套件（唯讀，非現行）
├─ plugin-dist/aes/                      # Codex plugin package（runtime 與 repo 同步）
├─ tests/                                # contract／runtime 測試；r12 新測試在 tests/test_ambp_r12_upgrade.py
└─ DELIVERY-MANIFEST.json                # 全 repo delivery manifest
```

## 7. 邊界與非阻斷

- 本地證據一律 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；FSAR 獨立性為 `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`。
- 外部獨立評測、J5／宿主簽章、作品授權為非阻斷可選；不改 GitHub ruleset／required checks。
- 歷史 tags（v0.5.0–v0.10.0）、ZIP bytes、evidence 不改寫；原始上游 workspace 唯讀。
- 單一 Owner／Main；無第四 runtime／scheduler／daemon；CEE 固定 `DESCRIPTIVE_ONLY`。
