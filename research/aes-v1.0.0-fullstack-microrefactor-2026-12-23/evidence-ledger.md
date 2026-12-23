# Evidence Ledger

| ID | 主張 | 證據（可查定位） | 類型 | 狀態／上限 |
|---|---|---|---|---|
| EV-01 | 現行 AES main 為 6a11fa9 / v0.11.0 / r12 | git rev-parse；aes-version.json；pytest-aes-baseline.txt | LOCAL_COMMAND | exact verified（local） |
| EV-02 | 全量 pytest 277 passed, 2 skipped | pytest-aes-baseline.txt | LOCAL_COMMAND | exact verified（local TEST_ENV_ONLY） |
| EV-03 | manifest 903 files verified | aes verify-manifest 實跑 | LOCAL_COMMAND | exact verified |
| EV-04 | loop status STRUCTURAL_PASS_ONLY 且不能接受 Mission | aes loop status；src/aes/loop_audit.py:283-296 | LOCAL_COMMAND+SOURCE | 結構性；非語義／非 host |
| EV-05 | r12 FSAR ACCEPT、0 blocking、7 advisory、covered_outcomes=14 active | AES/evidence/r12/full-scope/fsar-review.json:6-10,20-46,54-96 | LOCAL_RECEIPT | TEST_ENV_ONLY；106=14+92 lineage |
| EV-06 | CKRS mounted 0.7.0 tree 5419…；AES expected 0.6.0 tree 6ec… → BINDING_MISMATCH | aes-doctor-ckrs-0.7.0.json；ckrs-version.json | LOCAL_COMMAND | **P0 OPEN** |
| EV-07 | v1 候選藍圖不是已驗收 AMBP、release_authorized=false | 研究計劃:3,478；總藍圖:25 | SOURCE_QUOTE | 候選文件；需 Owner CR |
| EV-08 | 18 R0 包、48 子義務、五波依賴 | 研究計劃:94-204 | SOURCE_QUOTE | 已整合為 research-dag.json |
| EV-09 | R0-16 無四專項子義務 ID | 研究計劃:142-198 逐項檢查 | SOURCE_INSPECTION | OPEN CR；缺口 |
| EV-10 | v1 code/contracts/roles 無 RRR/ABAR/Prefab/Commander | lane3 repo scan；src/aes、core/contracts、.codex；test_core_lane_admission.py 不存在 | LOCAL_SCAN | absent in current tree |
| EV-11 | 九道 Assure 閘門與 Deliver D0–D6 | FDE 藍圖:345-403 | SOURCE_QUOTE | 候選設計 |
| EV-12 | ABAR 12 軸與候選 admission receipt | Compiler 藍圖:673-747 | SOURCE_QUOTE | PROPOSED_NOT_CURRENT_API |
| EV-13 | CKRS 六能力/AIKD/四軸證據/RRR 十軸 | CKRS 藍圖:225-300,411-500 | SOURCE_QUOTE | 候選設計；本地 CLI 0.7 實際可跑 |
| EV-14 | 242 教程來源機械列舉完成（4.68MB/137,106 行/242 SRC rows） | tutorial-volume-inventory.json | LOCAL_INVENTORY | 機械覆蓋；不是語義 PASS |
| EV-15 | 2026-11-01 後外部資料方向（Harness 成本、流程遵守、spec benchmark） | external-research.md；source-manifest E01-E22 | WEB_SEARCH_SURFACED | 非 DIRECT_U1、非 AES 實測 |
| EV-16 | evidence-verify 2 material claims 均因同源而 INSUFFICIENT | evidence/evidence-result.json | LOCAL_COMMAND | 1 independent origin; LIMITED |
| EV-17 | release 授權 challenge 查無反例（3 candidates）→ RESISTED | challenges/o6/challenge-result.json | LOCAL_COMMAND | 本地來源掃描，不是全網證明 |
| EV-18 | 四個 R0 證據缺口（host telemetry、AIKD raw/NRTV、242 semantic、CEE held-out） | gap-closure.md | LOCAL_SYNTHESIS | UNRESOLVED_GAP / OPEN CR |
