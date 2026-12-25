# AES — Agentic Engineering Stack（v1.0.0 / AMBP r14 / loop1）

**目前主用版本**：AES `1.0.0`｜AMBP `2026.12.23-r14`｜build `loop1-20261224`｜profile `aes-joint`  
**內鏈套件**：CKRS `0.7.0`（build `loop1-20261224`，tree `266f35a8…`，GPT Chat skills ZIP `bad94f3e…`）｜PA-ASES Blueprint Compiler `0.5.0`（loop1 build）｜PA-ASES FDE Stack `0.4.0`（loop1 build）  
**執行主體**：AES 是唯一 Native Codex 引擎下的 thin control plane；CKRS 與 PA-ASES 是 canonical child owners。  
**證據邊界**：所有本地證據為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、FSAR `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`、CEE `DESCRIPTIVE_ONLY`。外部獨立評測／J5／宿主簽章／作品授權是非阻斷可選。

> 版本／摘要的最終有效值一律以 current subject 對應的 `core/AES.lock.json`、`core/release-pin.json`、`DELIVERY-MANIFEST.json`、`evidence/v1/audits/final-gate.json`、`evidence/v1/review/review.json`、`evidence/r14/full-scope/fsar-review.json` 與 `evidence/v1/delivery/remote-readback.json` 為準。歷史 tags、已發布 ZIP bytes、`release/aes-1.0.0-plugin.zip` 與 r12 以前 evidence 保留唯讀。
> Split-workspace LF 修補規劃以 additive tag `v1.0.0-loop1-20261224-r2` 另建 Release；最終發布／readback 狀態以 `evidence/v1/delivery/remote-readback.json` 收據為準，歷史 `v1.0.0-loop1-20261224` Release bytes 保留不覆寫。

## 1. 快速使用

### 1.1 CKRS GPT Chat 版升級 ZIP

- 檔名：`ckrs-0.7.0-loop1-20261224-skills-plugin.zip`
- 路徑：`AES-CKRS/releases/ckrs-0.7.0-loop1-20261224-skills-plugin.zip`（並同步於 `AES/gpt-upgrade-2026-12-24-v100-loop1/` 與 GitHub loop1 Release asset）
- SHA-256：`bad94f3e4a4dabe1a15c8c140c6f8c0a318356b8692fbc7b1b1f0a633ae31062`（267,144 bytes／58 files）
- 格式：ZIP root 直接含 `plugin.json`、`dependencies.json`、`README.md`、`scripts/ckrs_runtime/`、`skills/`、`config/`；`plugin.json` 的 `version=0.7.0`、`buildRevision=loop1-20261224`；tests 不打包進 GPT Chat ZIP。

```powershell
Get-FileHash AES-CKRS\releases\ckrs-0.7.0-loop1-20261224-skills-plugin.zip -Algorithm SHA256
```

### 1.2 AES 全棧四套件

| 套件 | loop1 檔案（`AES/gpt-upgrade-2026-12-24-v100-loop1/`） | 用途 |
|---|---|---|
| AES 控制面 | `aes-1.0.0-loop1-20261224-plugin.zip` | thin control plane、gates、audit、evidence、governance |
| CKRS | `ckrs-0.7.0-loop1-20261224-skills-plugin.zip` | GPT Chat skills plugin（knowledge-v1 CLI + AIKD/research/JIT） |
| Blueprint Compiler | `pa-ases-blueprint-compiler-0.5.0-loop1-20261224.zip` | OIRP／compiler CLI 與 canonical PA runtime |
| FDE Stack | `pa-ases-fde-stack-0.4.0-loop1-20261224.zip` | FDE／assure／delivery／SBB canonical runtime |

- AES ZIP 的 SHA-256／bytes／file count 不寫死在本文件（README 本身會隨封裝改變），一律讀 `core/release-pin.json` 與 `gpt-upgrade-2026-12-24-v100-loop1/SHA256SUMS.txt`。
- 本地主用展開目錄：`codex-local-plugins/current-v100-20261224/` 與 `codex-local-plugins/fullstack-v100/`；`aes-0.11.0/`、`ckrs-0.6.0/`、`pa-ases-0.4.0-0.2.0/` 只保留作歷史 LKG。
- 安裝後可用 `AES/evidence/r14/full-scope/acceptance-result.json`、`evidence/v1/delivery/install-readback.json`、`evidence/v1/security/secret-scan.json` 與 GitHub loop1 Release / remote-readback 收據核對。

## 2. 架構與 ownership

| Owner | Canonical 實作 | AES 邊界 |
|---|---|---|
| AES | `src/aes/orchestrator.py`、`plan_registry.py`、`round_guard.py`、`binding_v1.py`、`stages_v1.py`、`host_v1.py`、`security_v1.py`、`evidence_v1.py`、`scope_v1.py`、`tools_v1.py`、`governance_v1.py`、`full_scope.py`、`v1_audit.py`、`jit_v1.py`、`prefab_v1.py`、`cee_v1.py` | 唯一 Mission state writer、grant/lease/effect/terminal、scope/evidence/audit、shared JIT/prefab harness |
| AES-CKRS | `plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py`、`knowledge_cli.py`、`builtin.py` | `src/aes/knowledge_v1.py` 只做 thin adapter；`child_runtime.py` 驗 tree/runtime 後委派 |
| PA-ASES Blueprint Compiler | `src/pa_ases/oirp_v1.py`、`compiler_v1.py`、`cli.py` | `src/aes/oirp_v1.py`、`compiler_v1.py` 只做 adapter；product CLI `oirp-v1`／`compiler-v1` |
| PA-ASES FDE Stack | `src/pa_ases/fde_v1.py`、`assure_v1.py`、`delivery_v1.py`、`sbb_v1.py`、`rca.py`、`cli.py` | `src/aes/fde_v1.py`、`delivery_v1.py`、`trust_anchors.py` 委派；product CLI `fde-v1`／`assure-v1`／`delivery-v1`／`sbb-v1` |

- 不新增第四 runtime／plugin／scheduler／daemon／第二 planner／第二 Goal-Plan ledger。
- `child_runtime.py` 只接受 lock pin 的 child root（或 installed cache）；拒絕無效 env root、ambient site-packages 與舊版降級，缺失即 fail-closed。
- `trust_anchors.py` 的 A1/A2 summary parser 委派 PA `assure_v1.py`；AES 不回流 child 領域實作。

## 3. loop1 的實質升級（非版本號變更）

1. **狀態機與死鎖修補**
   - PA `execution.py::read_dag` 做拓撲排序、dependency trim，拒 cycle／unknown dependency。
   - `orchestrator.py` 的 expiry reaper 同時清理到期 ticket／grant／lease，並關閉「grant 先到期而 ticket 尚未到期」的中間死鎖；`RESULT_RECORDED` 到期前完成仍可 merge；MISSION `verify_accept` 原子撤銷 active grants／leases／tickets。
   - `plan_registry.py` 的 scope list 以正規化集合比較，避免大小寫／順序／重複造成假 invalidated；plan revision 會把在途 ticket/grant 轉 `REISSUE_REQUIRED` 並 release lease。
   - `effects_v2.py` 對 scope／target casefold、grant scope 覆蓋、attempt／round 綁定與 UNKNOWN fail-closed。
2. **Fail-closed gate 與安全**
   - `v1_audit.final_gate` 無條件驗證 sealed FSAR review receipt、profile、subject/plan/oracle 綁定。
   - `paases_bridge.verify_bundle` 要求精確六 payload、`scope_state=OPEN`、content digest 與 discovery。
   - `round_guard.py` 拒絕 legacy standalone `ACCEPTED`；只有 `orchestrator.verify_accept(MISSION)` 是 terminal writer。
   - `security_v1.py`／`scripts/secret_scan.py` 掃描 bearer／JWT／generic-password（只豁免 credential value 開頭帶 fixture 標記者）與 ZIP members，保留 skipped inventory。
3. **內鏈實質消費**
   - PA plugin ZIP 內含 canonical `src/pa_ases` runtime 與 `runtime.json`，v1 product CLI 已 wired；CKRS ZIP 內含 `knowledge_cli.py` 與 `knowledge-v1` CLI。
   - 安裝快取解析只選 pinned version／tree，舊 `0.6.0` cache 不會被當 runtime。
4. **AMBP r14 治理收斂**
   - `AMBP/sources.json` 的 v1 acceptance verification 全數改為可執行 exact test nodes；root／`AMBP/r14`／bundle mirror 一致。
   - `AMBP/WORKSTREAMS-EVIDENCE.tsv` 89 rows 逐 row 綁 owner／implementation／test node／evidence。
   - `AMBP/governance/OWNERSHIP-ENFORCEMENT.json` 定義 Owner→Main→child canonical/adapters；`audit_single_owner` 驗證 mandatory schema、child canonical paths、adapter forbidden tokens、CR child closure、strict DAG write scope（canonical path、無 placeholder/alias、duplicate/malformed row 拒收、DAG views 一致）。
   - `AMBP/governance/CR-REGISTER.tsv` 20/20 `CLOSED_V1_LOCAL_TESTED`，child-domain CR 指向 child canonical 檔與 tests；r12 CR-AES lineage 保留於 MD register。
5. **Split-workspace LF 雙變體與出貨 bytes anchor 修補**
   - `binding_v1._ckrs_dist_lock_errors` 同時鎖定 CKRS 原始 CRLF checkout manifest/tree 與官方 LF ZIP manifest/tree 的 exact pins；只接受兩種 pinned 變體，混合行尾、非排除範圍內的額外檔案、缺 pin 或內容竄改均 fail-closed。
   - `trust_anchors` 的 TCB 與 `plugin-dist` metadata tree pins 改由出貨 AES ZIP bytes 直接重算（raw 與 LF-normalized 雙 digest）；`verify()` 驗證 `anchor_digest`、TCB raw/LF pins 與 `plugin-dist` raw/LF pins 皆和出貨 ZIP 重算值一致，對 TCB 接受 raw 或 LF-normalized exact 檔，對 `plugin-dist` 僅接受 whole-tree raw 或 whole-tree LF exact 樹與 ZIP bytes 一致，混合／未知樹與 anchor 欄位竄改仍 FAIL_CLOSED。
   - 修補驗收條件為官方 CKRS/AES ZIP 解壓到非作者 split workspace 後，raw 與 LF-normalized AES dist 的 `aes doctor` 及 `aes loop status` 均 `ok=true`；對 CKRS dist／tree、AES plugin-dist、TCB、anchor pins 的竄改負例仍 FAIL_CLOSED。最終 current split/loop 收據由當輪 final evidence 與 current subject 的 loop/anchor 收據提供；回歸測試見 `tests/test_binding_ckrs_archive_pin.py`、`tests/test_anchor_shipped_bytes_lf.py`。

## 4. 快速驗證

```powershell
$ws='C:\Projects\Agent_Workspace\AES_Workspace'
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH="$ws\AES\src"
Set-Location "$ws\AES"
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m aes loop status
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
python -B -m pytest -q -p no:cacheprovider --basetemp="$ws\tmp\pt_check" v1/tests tests
```

- 通過標準：`aes loop status` = `ok=true`、`STRUCTURAL_PASS_ONLY`；`verify-manifest` = 全檔 verified；13/13 audits PASS；51/51 sealed full-scope ledger PASS；FSAR review ACCEPT 0 blocking；Mission E2E ACCEPTED + idempotent reuse；secret scan 0 findings。
- 已知環境限制：Windows sandbox 的 `CodexSandboxUsers` ACL principal 會令 PA strict-gate 的 `icacls` trust check 回 `AES_VERIFY_GRANT_UNTRUSTED`（即使沙箱外重跑仍見同一主體）。AES 的 2 個 `test_vnext_pa_integration` 與 PA full ACL 測試因此受限；未修改 PA trust policy 繞過，已誠實記錄於 evidence。

## 5. 證據地圖

- `core/AES.lock.json`、`core/profiles/aes-joint.json`、`core/release-pin.json`、`core/ledger-pin.json`
- `AMBP/`（canonical r14）、`AMBP/r14/`（mirror）、`AMBP/full_scope/`（scope／oracle lock）
- `evidence/v1/`：audits（13 類＋summary）、review、security、knowledge、tools、sbb、governance、jit、prefab、cee、delivery、cr-closure
- `evidence/r14/full-scope/`：ledger、binding、FSAR review、snapshot、acceptance-result、mission-acceptance-e2e
- `evidence/loop1-2026-12-24/process/`：本輪 GOAL／PLAN／TASKS／DAG、lane 報告、四輪 FSAR 歷史、重建腳本與 raw 證據
- `evidence/loop1-lf-fix-2026-12-24/process/`：split-workspace LF 雙變體／出貨 bytes anchor 修補之 GOAL、PLAN、TASKS、reviewer lane、split 正反實測與最終收據
- workspace `research/aes-fullstack-1.0.0-operational-loop-2026-12-24/`：完整過程副本；`research/aes-v1.0.0-release-2026-12-24/` 為前輪 ownership RCA 歷史
- workspace `research/aes-fullstack-1.0.0-split-lf-loop-2026-12-24/`：本次 split-workspace LF／anchor 修補完整過程副本

## 6. 歷史與非阻斷邊界

- 歷史 `v1.0.0` release commit／tag／ZIP bytes 與 r12 evidence 保留不覆寫；loop1 升級以 additive build revision、代碼、tests、治理文件與新 evidence 落地。
- 本地所有證據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`、`CEE DESCRIPTIVE_ONLY`；不宣稱 J5、宿主簽章、外部評測或授權已通過。
- 作品授權、外部獨立評測、J5／宿主簽章是 Owner 明示的非阻斷可選項目。
