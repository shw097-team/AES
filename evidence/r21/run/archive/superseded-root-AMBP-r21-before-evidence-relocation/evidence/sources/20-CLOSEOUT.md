# CLOSEOUT｜AES 工程收斂與鏈路優化研究 + JIT 三要素增補

**Goal**：`G-AES-CONVERGENCE-LINK-OPT-20261226`  
**Plan**：`P-AES-CL-20261226-R1`  
**狀態**：`RESEARCH_DELIVERED_AND_REVIEWED`；**研究交付後即停，不自動展開施工。**  
**Claim ceiling**：`RESEARCH_AND_PLANNING_ONLY` / `TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`。

## 完成內容

- 主報告：`research-report.md`（Root Cause / Evidence / Recommendation / Limitations / Owner Decisions）。
- RCA：`deliverables/RCA_MATRIX.json`（12 issues、11 root causes、12 errata）、`deliverables/RCA.md`。
- 三方交叉：`deliverables/TRIANGULATION.md`、`deliverables/SOURCES.json`、`deliverables/JIT_SOURCES.json`。
- 升級規劃：`deliverables/UPGRADE_BACKLOG.json`（**29 WPs**，全部 `PROPOSED_NOT_IMPLEMENTED`）、`deliverables/ARCHITECTURE_CONTRACT.md`、`deliverables/ROADMAP.md`、`deliverables/EXECUTION_DAG.json`、`deliverables/OWNER_DECISIONS.md`（**17/17 owner-gated WPs** 映射 D1–D6）。
- JIT 三要素增補：`deliverables/JIT_CONVERGENCE_ADDENDUM.md`；`WP-JH-01`（G0/G2/G4）、`WP-JF-01`（G0/G1/G2/G4）、`WP-JS-01`（G0/G2/G3/G4）；共 78 筆 per-lane 窗口內來源（2026-11-01～12-26）。
- 原外部研究：33 筆 2026-12-01～12-26 來源（L4）；原報告 2016–2021/11-18 錨點缺口由 L4 補齊。
- 本地 lanes：L1 session 實況、L2 源碼鏈路、L3 紅隊反查、L4 外部、J1 Dynamic Harness、J2 Runtime Feedback、J3 Stopping Rules、J4 本地 gap_map。
- 可執行 HARNESS 原型：`scripts/convergence_harness.py` + `scripts/test_convergence_harness.py`，**17 tests PASS**（`evidence/harness/receipt.json`）。

## 驗證結果

| 檢查 | 結果 | 收據 |
|---|---|---|
| AES/CKRS/PA toolchain | AES version/doctor ok（CKRS live binding VERIFIED_READBACK）；loop audit STRUCTURAL_PASS_ONLY/can_accept_mission=false | `evidence/toolchain/toolchain-and-snapshot.json`, `evidence/toolchain/loop-audit.json` |
| CKRS strict report audit | `ok=true`、missing_dimensions=[]、locator_count=47（distinct=25）、source_coverage=0.8958、errors/warnings=[] | `report-audit.json` |
| 自檢 | 42 個 JSON/required 檢查、secret findings=0；JSON parse OK；WP DAG acyclic；critical path 全為實際 edges；sequence 拓撲合法；JIT G mapping 合法；owner WPs 全映射 | `evidence/verification/self-check.json` |
| Harness | 17 tests、exit 0、OK；LIGHT 仍含 fresh FSAR；raw cache key + 完整 closure digests；semantic 僅非權威 | `evidence/harness/{receipt.json,unittest.log}` |
| 第一輪 fresh review | REJECT（4 blocking：WP-00C 歷史邊界、LIGHT/FSAR、cache key closure、DAG 一致性） | `evidence/review/reviewer-verdict.json` |
| 第二輪 fresh review | 4 個 blocking 全 RESOLVED；JIT 三要素/G0–G4/Owner mapping 通過；唯一 BLK2-01（self-check stale）修正後 **ACCEPT 0 blocking** | `evidence/review/second-reviewer-verdict.json` |

## 關鍵裁決

1. 方向正確、原則不砍；先補 enforcement（CI 300/557 漏跑、release gate 不直接驗 r20 full-scope、negative validator 覆寫）與 convergence baseline，再做 shadow affected-only/cache。
2. `validate_r20_negative` 修正必須是**新 additive wrapper**，不能改 `AMBP/r20/**`；`LIGHT` 仍須 fresh FSAR；cache key 綁 raw+oracle/test/assertion/fixture/helper/context closure。
3. JIT 三要素：Dynamic Harness 是模型外可執行 PEP；Runtime Feedback 是 deterministic receipt-first 短閉環；Stopping Rules 是成功/停機雙軌，budget/no-progress/family/UNKNOWN 永不寫成 ACCEPTED。
4. 三 WPs 只作 G0–G4 增補規劃，不新增 runtime/scheduler/daemon/registry；研究交付後即停。
5. 不照原案：active writer 時不搬 root、不對 tracked ZIP/history 去重、不在無 A/B 下砍 router。

## 殘餘邊界

- 未修改 AES/AES-CKRS/AES-PA-ASES 任何檔；所有 WPs `PROPOSED_NOT_IMPLEMENTED`。
- 未重跑 full-scope 87 case；r20 數字是封存收據重讀；本地 harness 17 tests 只是研究原型。
- JIT 外部來源多為 arXiv 預印本/廠商工程；效果量不外推 AES。
- 所有 manifest 與遠端 readback 以 `deliverables/MANIFEST.json` 與 `deliverables/REMOTE_READBACK.json` 為準。

## 停損與續作

- 到本研究交付即停止；後續 D1–D6 的 Owner grant 屬新任務。
- 未來任何施工先套用 G0 gate，不改變本研究 sealed bytes；歷史 r14–r20 永遠只讀。

