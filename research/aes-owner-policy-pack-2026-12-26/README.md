# AES Owner 政策包研究與升級規劃（2026-12-26 SESSION）

**Goal**：`G-AES-OWNER-POLICY-PACK-20261226`｜**Plan**：`P-AES-PP-20261226-R1`｜**狀態**：`RESEARCH_AND_PLANNING_ONLY`（JIT × HARNESS × LOOP × dynamic DAG）

## 這是什麼

以《AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26》為主視角，對 AES 1.1.2 / AMBP r20 / CKRS 0.9.0 全棧與「AES 工程收斂 RCA 研究」SESSION 做研究、整合、升級規劃的完整 run 目錄。

- 主報告（canonical）：`research-report.md`（＝ `deliverables/aes-owner-policy-pack-2026-12-26/research-report.md`）
- 白話入口：`deliverables/.../OWNER_SUMMARY.md`
- 政策包草案：`deliverables/.../policy_pack.v0.2.draft.json`（`AI_ADOPTED_DEFAULT_DRAFT_NOT_ADMITTED`）＋ `POLICY_PACK_DRAFT.md` ＋ `policy_pack.schema.json`
- 參考 PDP 原型：`deliverables/.../prototype/pdp_reference.py`（`RESEARCH_PROTOTYPE_NOT_RUNTIME`；38 tests OK）
- 整合藍圖：`deliverables/.../INTEGRATION_MAP.md`、`UPGRADE_BACKLOG.json`
- 四條唯讀子代理 lanes：`lanes/L1-codebase`、`L2-convergence`、`L3-external`、`L4-owner-policy`；獨立審查：`lanes/REVIEWER`
- 工具鏈收據：`evidence/toolchain/`；快照：`evidence/snapshot/`；JIT：`jit-state.json`、`report-audit.json`；DAG：`control/dag.json`、`evidence/jit-orchestration-state.json`

## 如何重跑（唯讀）

```powershell
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\deliverables\aes-owner-policy-pack-2026-12-26\prototype
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
python -B -m unittest discover -s tests -t . -v
python -B run_prototype.py   # 會重寫 ../evidence/prototype-receipt*.json（可重算）
```

## 邊界

`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`production_release=false`；不改 AES/CKRS/PA tracked bytes；不編制/准入 r21；不裁決 D2–D6；政策包/原型皆未生效未准入。

## 遠端

非 force 推送研究分支 `research/aes-owner-policy-pack-20261226` 到 `shw097-team/AES`（不併 main）；readback 收據在 `deliverables/.../REMOTE-READBACK.json`。
