# Evidence Ledger — AES-CKRS R0

> 所有本地收據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；外部 `SEARCH_SURFACED + ATTACHMENT_CITED`，非 DIRECT_U1。

| ID | 主張 | 證據／定位 | 類型 | 狀態／上限 |
|---|---|---|---|---|
| E01 | 主計畫為候選 plan.1、FAIL-CLOSED、施工未授權 | `AES-CKRS_微重構升級_研究計劃.md:3-5,543-691,1653` | SOURCE + PARSED JSON | `construction_authorized=false` |
| E02 | AES-CKRS repo 現行 primary 0.6.0、tree 6ec12…、tag v0.6.0 | `AES-CKRS/VERSION.json:400-420`；`plugin-dist/ckrs/scripts/ckrs.py version` receipt | LOCAL_COMMAND | exact local；TEST_ENV_ONLY |
| E03 | 0.6.0 ZIP 實檔 255,955 bytes/56 files/SHA 47cdbbcc | `ckrs-0.6.0-artifact-check.json`；`Get-FileHash` | LOCAL_COMMAND | exact local；與頂部文件一致 |
| E04 | RELEASE-STATUS:25-26 stale 224,596/52/97cd/1ba016 | `AES-CKRS/RELEASE-STATUS.md:25-26` vs 實檔 | SOURCE+LOCAL | P0 文件漂移 OPEN |
| E05 | mounted CKRS 0.7.0 tree 5419…、18 capabilities、PARTIAL_BLOCKED | `ckrs-version.json`；`ckrs-capabilities.json:6,35` | LOCAL_COMMAND | capabilities 結構 receipt；無同 tree 回歸 |
| E06 | QMD 2.9.0 probe ok，3 models missing，ready=false | `ckrs-qmd-doctor.json:5-6` | LOCAL_COMMAND | 真 hybrid 未成立 |
| E07 | AES doctor 對 mounted 0.7 回 BINDING_MISMATCH | `aes-doctor-ckrs-0.7.0.json` | LOCAL_COMMAND | expected 0.6.0/6ec12 vs observed 0.7.0/5419 |
| E08 | AES adapter 硬釘 0.6.0/tree 6ec12 | `AES/src/aes/research_adapter.py:19-21` | SOURCE | P0 CR |
| E09 | AES main 基線 0.11.0/r12、277 passed/2 skipped、903 manifest | `aes-version.json`、`aes-loop-status.json`、`aes-manifest-verify.json`、prior pytest | LOCAL_COMMAND | 歷史 subject；不證明 CKRS v1 |
| E10 | v0.5 COST_FAIL wall 1.7285×、主 tokens 3.0561×、總 3.1428×、偏好 4:4 | `AES-CKRS/STATUS.md:36-46` | SOURCE_QUOTE | 歷史反證；保留 |
| E11 | 0.6.1/.2 deprecated counterexample | `AES-CKRS/VERSION.json` current_release/evid history；`DEPRECATIONS.md` | SOURCE | 不得用為主基線 |
| E12 | AIKD runtime 為 bounded structural、預設 PARTIAL_PREVIEW、NRTV/consent 需外部 | `AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/aikd.py:1-13` | SOURCE_QUOTE | 不升 replacement |
| E13 | 10 卷教程 4,683,839 bytes/137,106 行/242 SRC rows 僅機械盤點 | `source-inventory.json`；前回合 `tutorial-volume-inventory.json` | LOCAL_INVENTORY | 242 條逐項語義 OPEN |
| E14 | 本輪 report strict audit 通過 | `report-audit-draft.json`（11 dims、11/11 source、無 errors） | LOCAL_COMMAND | deterministic heuristic，非語義真 |
| E15 | 本輪 evidence-verify 2 material claims、7 records → 1 origin、2 INSUFFICIENT | `evidence/evidence-result.json` | LOCAL_COMMAND | research_status LIMITED |
| E16 | O6 challenge 對 authorization 查 3 candidates、0 反例、RESISTED | `challenges/o6/challenge-result.json` | LOCAL_COMMAND | 本地掃描，非全網 |
| E17 | external 2026-11-01 後 SkillRSI、LLM Wiki vs Raw、claim verification 等 | `external-research.md`；`source-manifest.json` E01+ | WEB_SEARCH_SURFACED | 非原站 raw、非 AES 實測 |
| E18 | K01–K12 依賴/成果/狀態與 18 候選 gates 全 NOT_RUN | `k-plan-dag.json`；`AES-CKRS_微重構升級_研究計劃.md:143-299,374-393,543-691` | SOURCE+LOCAL | 本輪只補 PARTIAL/LOCAL；LIMITED |
