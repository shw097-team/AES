# AES — Agentic Engineering Stack（v1.0.0 / AMBP r14）

**版本**：AES `1.0.0`｜AMBP `2026.12.23-r14`｜profile `aes-joint`  
**Build**：`loop1-20261224`（歷史 `v1.0.0` 發布 bytes 保留不動）  
**內鏈版本**：CKRS `0.7.0`（build `loop1-20261224`，tree `266f35a8…`）｜PA-ASES Blueprint Compiler `0.5.0`｜PA-ASES FDE Stack `0.4.0`  
**Toolchain**：8/8 `QUALIFIED_ACTIVE_CONSUMED`（`core/toolchains/r14-toolchain.json`）  
**證據邊界**：本地全部 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、FSAR `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`、CEE `DESCRIPTIVE_ONLY`；外部評測／J5／宿主簽章／作品授權為非阻斷可選。

## 1. 架構與 ownership

AES 是唯一 Native Codex 引擎下的 **thin control plane**，只擁有 mission／activation／grant／lease／effect／terminal、版本綁定、scope、review/evidence、governance、host matrix、security、CEE 與稽核。內鏈 capability 由各自 owner plugin/runtime 實作，AES 以薄 adapter 委派，不另存實作副本。

| Owner | 版本 | Canonical v1 能力 |
|---|---|---|
| AES 控制面 | 1.0.0 | orchestrator/plan_registry/round_guard、binding、stages、host、security、evidence、scope、tools、governance、jit/prefab harness、cee、v1_audit |
| AES-CKRS | 0.7.0 | `ckrs_runtime/knowledge_v1.py`：RAW/STRUCTURE/SEMANTICS/JIT、ACL/EvidenceSpan、invalidation、RRR/AIKD validators；既有的 AIKD/evidence/research/JIT/handoff |
| PA-ASES Blueprint Compiler | 0.5.0 | `pa_ases.oirp_v1`、`compiler_v1`：OIRP、增量/編譯路徑、六 payload bundle、legacy migration |
| PA-ASES FDE Stack | 0.4.0 | `pa_ases.fde_v1`、`assure_v1`、`delivery_v1`、`sbb_v1`：bounded RCA/九閘、A1/A2 summary parser、SHA256SUMS/ZIP install/LKG、共享 SBB |

AES 的 `src/aes/{knowledge_v1,oirp_v1,compiler_v1,sbb_v1,fde_v1,delivery_v1}.py` 已改為不含實作的 adapter，透過 `child_runtime.py` 解析已安裝或 workspace sibling 的 owner runtime；缺失即 fail-closed。`trust_anchors.py` 的 A1/A2 parser 亦委派 PA-ASES `assure_v1.py`。共享 JIT harness／prefab lifecycle 留在 AES，並明確不冒充 child 執行證據。

## 2. 本輪 RCA 與修正

Owner 指出的 ownership 問題已用 AES-CKRS 正式 RCA：4 個唯讀 lane（AMBP 規格、AES 實作落點、child 能力、git 歷史）、`engineering-research`、3 個 `rca-investigate` 差分實驗、`rca-verify-fix` 與 `research` JIT run。證據在 workspace：

- `research/aes-v1.0.0-release-2026-12-24/evidence/ownership-rca/`
- `research/aes-v1.0.0-release-2026-12-24/RCA-OWNERSHIP.md`

結論：AMBP 有宣告式內鏈 ownership，但原施工把 18 個 v1 模組放在 AES，child 只是版本字串與細小 diff。修正已把 6 個 HIGH-confidence capability 移入 child runtime，新增 delegate 邊界測試，並修正 child plugin ZIP／receipt／版本治理。

`loop1-20261224` 進一步把規格層缺口收斂：`AMBP/sources.json` 的 v1 acceptance verification 改為可執行 exact test nodes、`AMBP/r14/` mirror 與 root 狀態同步、CR closure 指向 child canonical 檔與 child tests、`dag.tsv` 的 v1 write scope 收窄，並新增 `AMBP/WORKSTREAMS-EVIDENCE.tsv`（89 rows：owner／implementation／test node／evidence）與 `AMBP/governance/OWNERSHIP-ENFORCEMENT.json`。同一輪亦修補狀態機問題：PA `execution.py` DAG 拓撲排序、到期 grant/lease/ticket 清理、MISSION ACCEPTED 原子 release、effect scope／attempt 綁定、plan scope 集合正規化與 revise 撤銷行為。fresh independent review 與 full-scope acceptance 一律以 current digest 的 `evidence/v1/review/`、`evidence/r14/full-scope/` 收據為準。

## 3. 快速驗證

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"; $env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "C:\Projects\Agent_Workspace\AES_Workspace\AES\src"
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -o addopts='' -q -p no:cacheprovider
```

AMBP r14 仍為 130 REQ／208 DAG／228 AC／78 named workstreams＋11 gates／229 tools／30 ADR／20 CR；bundle `4e0ae29859211e2defa45867e18bfd9ad203f78dac995849845e756d6dfbac9b`。loop1 封裝為 `release/aes-1.0.0-loop1-20261224-plugin.zip`（`core/release-pin.json`）與 `gpt-upgrade-2026-12-24-v100-loop1/`；歷史 `release/aes-1.0.0-plugin.zip` 保留為唯讀歷史 bytes。`DELIVERY-MANIFEST.json`、`evidence/v1/delivery/install-readback.json`、`evidence/v1/security/secret-scan.json`、`evidence/r14/full-scope/` 與 detached trust anchor 由 release／evidence 流程重建並綁定。

## 4. 證據入口

- `AMBP/`（canonical r14）與歷史 `AMBP/r12/`。
- `evidence/v1/`：knowledge/tools/sbb/governance/jit/prefab/cee/delivery/audits/review。
- `evidence/r14/full-scope/`：FSOC/Oracle/ledger/FSAR/acceptance/E2E。
- workspace `research/aes-fullstack-1.0.0-operational-loop-2026-12-24/`：本次 loop 的 GOAL/PLAN/TASKS/DAG、lane 報告、重建腳本與 execution evidence；`research/aes-v1.0.0-release-2026-12-24/` 保留前輪 RCA。
- 邊界維持：`TEST_ENV_ONLY`、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`、CEE `DESCRIPTIVE_ONLY`。外部獨立評測／J5／作品授權不列阻斷。
