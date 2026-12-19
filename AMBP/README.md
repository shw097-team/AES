# AES AMBP — Agent-Ready Master Blueprint Package (2026.12.19-r1)

此目錄是 AES（Agentic Engineering Stack）首版的 **AMBP**：外部 AI 與工程團隊可直接讀取、驗證、重建與續作的完整套件。它同時包含：

1. **意圖與目標**：[`GOAL.md`](GOAL.md)、Owner 授權 [`OWNER-AUTHORIZATION-2026-12-19.md`](OWNER-AUTHORIZATION-2026-12-19.md)、總藍圖 [`MASTER-BLUEPRINT.md`](MASTER-BLUEPRINT.md)
2. **四份 Blueprint（可讀版）**：
   - `blueprint/01-intent-outcomes.md` — 原意、設計原意、痛點、G0/G1/G2、反證/限制
   - `blueprint/02-domain-requirements.md` — 詞彙表、REQ-AES-001..012（MUST/SHOULD + 驗收提示）
   - `blueprint/03-architecture-contracts.md` — 架構、契約、proof/identity/round/lane/CEE/CKRS binding
   - `blueprint/04-implementation-verification.md` — 階段 P0–P6、AC-AES 對照、LOOP、rollback、限制
3. **PA-ASES Blueprint Compiler 可驗證 bundle**：[`bundle/bundle.json`](bundle/bundle.json)（`bundle_digest`、`content_digest`、`files[]`）、`bundle/packs/*`、`bundle/dag.tsv`、`bundle/discovery.json`
   - 來源：[`sources.json`](sources.json)（mission_id `AES`、revision `2026.12.19-r1`、9 turns、REQ-AES-001..012、hosts、T01–T12 DAG、AC-AES-01..18）
   - 由 PA-ASES `blueprint-compile`（`python -m pa_ases compile`，只讀外部工具鏈）產生；重建指令見 [`../scripts/build_ambp.sh`](../scripts/build_ambp.sh)
4. **OpenSpec 單一 active change**：`openspec/changes/build-aes/`（proposal / design / tasks / specs/aes/spec.md）
5. **驗收**：[`acceptance/cases.tsv`](acceptance/cases.tsv)（AC-AES-01..18；不是 PA-ASES 291/226 分母，也不取代它們）
6. **治理**：[`governance/CR-REGISTER.md`](governance/CR-REGISTER.md)（CR-AES-001..005，AES scope 與外部唯讀邊界）

## 驗證方式

```powershell
$env:PYTHONPATH = "$PWD\..\src"
python -m aes doctor                               # profile + AMBP bundle digest/成員
python -m aes verify-manifest --manifest ..\DELIVERY-MANIFEST.json --run-dir ..
```

或直接呼叫 `aes.paases_bridge.verify_bundle(AMBP/bundle)`；或使用外部 PA-ASES：
`python -m pa_ases bundle-info <AMBP/bundle>`（需 PA-ASES 環境）。

## 不要誤讀

- 此 AMBP 是 **first usable candidate**，不是正式 release/qualification/J5。
- `bundle.json` 的 `scope_state=OPEN` 只表示來源無 `missing` 阻斷項；不表示所有主張已 `VERIFIED`。
- 任何 `1+1>2`、品質/成本勝過原生、native Plan E2E 的主張，在對應證據（CEE 實跑/真 host attestation）前均為 `NOT_PROVEN` / `LIMITED`。
