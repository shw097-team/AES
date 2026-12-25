# AES AMBP r16 — Full-Stack Intent-Fidelity Construction Baseline

**Revision:** `2026.12.24-r16-fullstack-intent-fidelity-construction`  
**Status:** `CONSTRUCTION_BASELINE_READY`（非 runtime 已升格；現行 installed runtime 仍 r14）  
**Totals:** **156 REQ / 235 DAG / 306 AC**（r14 130/208/228 + r15 remediation 16/17/48 + r16 RCA 10/10/30）  
**Claim ceiling:** `TEST_ENV_ONLY`；`host_authenticity_verified=false`

## 邊界

- 本目錄是 additive construction baseline；`AMBP/r14/**` immutable；`AMBP/r15` frozen research candidate 不改。
- 新 78 AC（AC-AES-229..306）全部 `PLANNED_FOR_CONSTRUCTION`，不是已實作 PASS；r14 228 條既有測試狀態保留。
- 26 條 additive REQ（REQ-AES-131..156）全 active、不得切成 MVP／sample／事後 optional；分階段只是施工順序。
- 版本／SemVer／版本列車未由 Owner 固定；AI 提案只能 PROPOSED，見 `governance/R16-DECISION-RECORDS.json`。
- 單一 Owner、Main 唯一 canonical writer；三既有 plugins；PA OIRP 唯一 intent ledger owner；不新增第四 runtime。

## 關鍵入口

- `sources.json`：完整 156 REQ/235 DAG/306 AC、41 turns、intent ledger contract、lineage。
- `dag.tsv` / `acceptance/cases.tsv` / `TRACEABILITY.tsv` / `WORKSTREAMS.tsv`。
- `bundle/`：PA Blueprint Compiler 產出的六 payload bundle。
- `blueprint/01..04` / `openspec/`：PACK 與可讀規格。
- `governance/R16-CHANGE-REQUESTS.tsv`、`R16-DECISION-RECORDS.json`、`OWNERSHIP-ENFORCEMENT.json`。
- `full_scope_spec.json` / `full_scope/scope.json` / `full_scope/oracle-lock.json`。
- `evidence/OWNER-INTENT-ANCHORS.json`、`R14-BASELINE-MANIFEST.json`、`R16-SOURCE-MANIFEST.json`、`R16-SELF-CHECK.json`、`R16-NEGATIVE-TESTS.json`。
- `validation/validate_r16.py`：自檢與 12 類 negative mutants。

## 驗證

```powershell
python -B AMBP/r16/validation/validate_r16.py --root . --out AMBP/r16/evidence/R16-SELF-CHECK.json
python -B AMBP/r16/validation/validate_r16.py --root . --negative-tests --out AMBP/r16/evidence/R16-NEGATIVE-TESTS.json
```

完整施工前必須 fresh independent review ACCEPT 0 blocking；任何 blocking 只能修正 r16／重新驗證，不得改 Oracle 或把 planned 假冒 PASS。
