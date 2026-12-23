# AES — Agentic Engineering Stack（v1.0.0 全棧完整正式版）

**版本**：AES `1.0.0`｜AMBP `2026.12.23-r14`｜profile `aes-joint`  
**狀態**：`V100_FULLSTACK_R14_IMPLEMENTED_LOCAL_TESTED` / `PACKAGED_AND_INSTALL_VERIFIED_LOCAL_NOT_TAGGED`（本地完整施工與測試；`TEST_ENV_ONLY`、`host_authenticity_verified=false`）

## 1. 現行交付
- AMBP r14 canonical：**130 REQ／208 DAG／228 AC／89 workstream rows（78 具名工作包 + 11 gates）／229 canonical tools／30 ADR／20 CR**。
- Bundle：`3bfb9bf05124b225904afa37799c16b7329733fbdec2563c053c5d0099d4dde4`；content `911fe03d0b23c23d9cd2c82988c2a55271b7d5ebfa61f7045c88b5c665407b39`；六 payload 完整。
- 版本綁定：AES `1.0.0`、CKRS `0.7.0`、Blueprint Compiler `0.5.0`、FDE Stack `0.4.0`；local plugin-dist／archive bytes／live tree 對齊。
- 工具鏈：OpenSpec `2.4.1`、mise `2026.12.14`、REA `7.2.0`、zizmor `1.33.1`、Node `24.24.0`、Python `3.11.9`、pytest `9.1.1`、Git `2.53.0`，8/8 `QUALIFIED_ACTIVE_CONSUMED`（`core/toolchains/r14-toolchain.json`、`evidence/v1/tools/qualified-toolchain-consumption.json`）。
- 封裝：`release/aes-1.0.0-plugin.zip`；GPT 升級包 `gpt-upgrade-2026-12-23-v100/`（含 AES、CKRS、Compiler、FDE 四插件 ZIP 與 SHA256SUMS）。

## 2. v1 runtime 能力（對應 REQ-AES-107..130）
| 能力 | 模組 |
|---|---|
| 版本矩陣／live binding／metadata cache 非 runtime | `binding_v1.py` |
| OIRP v1（role/supersedes/sha、三增量路徑、五編譯路徑） | `oirp_v1.py` |
| RRR／ABAR／FSAR 分層 review、stale 持久失效、Thin Commander | `stages_v1.py` |
| AMBP 2.0 六 payload、legacy reader、Delta 影響 | `compiler_v1.py` |
| 唯一 Mission terminal／RoundGuard 非第二終態／plan stale 擴散 | `orchestrator.py`、`round_guard.py`、`plan_registry.py` |
| Grant/Lease/Effect、UNKNOWN reconcile、一次重試、caller 不自授權 | `effects_v2.py`、`orchestrator.py` |
| A1 尾隨非摘要拒收／A2 decorated summary 接受 | `trust_anchors.py` |
| JIT 七能力 exact-set、Skill 漸進揭露、bounded Evolution | `jit_v1.py` |
| Prefab lifecycle（version/expiry/正反 replay/consumer/rollback） | `prefab_v1.py` |
| Knowledge RAW→STRUCTURE→SEMANTICS→JIT、ACL、242 語義帳、AIKD raw ledger | `knowledge_v1.py` |
| CEE 三收斂契約、缺值 null、DESCRIPTIVE_ONLY | `cee_v1.py` |
| 單一 tool registry、229 tools、防降級 | `tools_v1.py` |
| 單一 SBB decision 雙消費（Compiler PACK03/04 + FDE TRC） | `sbb_v1.py` |
| CR crosswalk、治理重量、nonblocking optional | `governance_v1.py` |
| RCA R0–R3、九硬閘、host matrix、security、evidence、scope no-shrink | `fde_v1.py`、`host_v1.py`、`security_v1.py`、`evidence_v1.py`、`scope_v1.py` |
| 真 install/readback/rollback/LKG、SHA256SUMS | `delivery_v1.py` |
| 13 類審查、checker negative、final gate | `v1_audit.py` |

## 3. 快速驗證
```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"; $env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "C:\Projects\Agent_Workspace\AES_Workspace\AES\src"
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
python -B -m aes version
python -B -m aes doctor --ckrs-root C:\Projects\Agent_Workspace\AES_Workspace\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

## 4. 證據與交付入口
- r14 AMBP：`AMBP/`（canonical 副本 `AMBP/r14/`）；歷史 `AMBP/r12/` 保留。
- v1 runtime/audit 證據：`evidence/v1/`（`audits/`、`knowledge/`、`tools/`、`sbb/`、`governance/`、`jit/`、`prefab/`、`cee/`、`delivery/`）。
- r14 full-scope：`AMBP/full_scope/`、`evidence/r14/full-scope/`。
- 過程與施工腳本：workspace `research/aes-v1.0.0-fullstack-construction-2026-12-23/`。
- 邊界：本地證據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`；外部獨立評測／J5 簽章／作品授權為非阻斷可選，不影響全功能使用。
