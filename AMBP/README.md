# AES AMBP — Agent-Ready Master Blueprint Package (2026.12.20-r3 / v0.3.0)

此目錄是 AES（Agentic Engineering Stack）**v0.3.0** 的 AMBP 現行版本。Owner 2026-12-20 決策：**CKRS v0.5.0 是唯一整合基線，v0.6.1／v0.6.2 只作失敗反例**；v0.1.0／`2026.12.19-r1` 與 v0.2.0／`2026.12.19-r2` 內容保留於 git 歷史與標示歷史的段落。若歷史段落衝突，以 `OWNER-AUTHORIZATION-2026-12-20-v03.md`、`sources.json`（r3）、OpenSpec `REQ-AES-017..024` 與 `MASTER-BLUEPRINT.md` §11 為準。

## 內容

1. **意圖與目標**：[`GOAL.md`](GOAL.md)（§11 為 v0.3.0；§9–§10 為 v0.2.0 歷史）、Owner 授權 [`OWNER-AUTHORIZATION-2026-12-20-v03.md`](OWNER-AUTHORIZATION-2026-12-20-v03.md)（現行）、[`OWNER-AUTHORIZATION-2026-12-19-r2.md`](OWNER-AUTHORIZATION-2026-12-19-r2.md)（歷史）與 [`OWNER-AUTHORIZATION-2026-12-19.md`](OWNER-AUTHORIZATION-2026-12-19.md)（v0.1.0 歷史）、總藍圖 [`MASTER-BLUEPRINT.md`](MASTER-BLUEPRINT.md)（§11 為 r3 變更）
2. **四份 Blueprint（可讀版；文末均有 v0.3.0 增量）**：
   - `blueprint/01-intent-outcomes.md` — 原意、設計原意、痛點、G0/G1/G2、反證/限制
   - `blueprint/02-domain-requirements.md` — 詞彙表、REQ-AES-001..012（v0.1.0）＋ REQ-AES-013..016（v0.2.0）＋ REQ-AES-017..024（v0.3.0）
   - `blueprint/03-architecture-contracts.md` — 架構、契約、proof/identity/round/lane/CEE/CKRS binding＋v0.2.0 契約增量
   - `blueprint/04-implementation-verification.md` — 階段、AC 對照、LOOP、rollback、限制＋v0.2.0 實作/驗證
3. **PA-ASES Blueprint Compiler 可驗證 bundle**：`bundle/bundle.json`（revision `2026.12.20-r3`、`bundle_digest` 以目前 `bundle.json` 與交付 manifest 為準）、`bundle/packs/*`、`bundle/dag.tsv`、`bundle/discovery.json`
   - 來源：[`sources.json`](sources.json)（mission_id `AES`、revision `2026.12.20-r3`、turns U01–U10 + R01–R03 + C01、REQ-AES-001..024、T01–T26 DAG、AC-AES-01..35）
   - 由 PA-ASES Blueprint Compiler runtime 以唯讀方式編譯（`PA-ASES_PRIVATE\src` 的 `python -B -m pa_ases compile`）；重建指令見 [`../scripts/build_ambp.sh`](../scripts/build_ambp.sh)
4. **OpenSpec 單一 active change**：`openspec/changes/build-aes/`（proposal / design / tasks / specs/aes/spec.md；v0.2.0 REQ-013..016、v0.3.0 REQ-017..024）
5. **驗收**：[`acceptance/cases.tsv`](acceptance/cases.tsv)（AC-AES-01..35；不是 PA-ASES 291/226 分母，也不取代它們）
6. **治理**：[`governance/CR-REGISTER.md`](governance/CR-REGISTER.md)（CR-AES-001..017；012–017 v0.3.0 disposition）

## 驗證方式

```powershell
$env:PYTHONPATH = "$PWD\src"
python -m aes doctor                               # profile 0.3.0 + AMBP bundle r3
python -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs  # 加 live CKRS 0.5.0/tree readback
python -m aes version                              # 0.3.0 / 2026.12.20-r3 / aes-joint
python -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

或直接呼叫 `aes.paases_bridge.verify_bundle(AMBP/bundle)`。

## 不要誤讀

- 此 AMBP 是 v0.3.0／AMBP `2026.12.20-r3`；v0.2.0 為主用歷史版本；v0.3.0 仍屬 `TEST_ENV_ONLY` 候選交付，不是正式 OSS release／formal qualification／J5；`1+1>2` 等主張仍依證據邊界。
- `bundle.json` 的 `scope_state=OPEN` 只表示來源無 `missing` 阻斷項；不表示所有主張已 `VERIFIED`。
- 任何 `1+1>2`、品質/成本勝過原生、native Plan E2E 的主張，在對應證據（真 CEE/真 host attestation）前均為 `NOT_PROVEN` / `LIMITED`。
- PA-ASES `PRODUCT_HOLD`/J5 pending、CKRS v0.5.0 primary 與 license `PENDING`、AES LICENSE 待 Owner 決定，均不因本升級改變；v0.6.1／v0.6.2 只作失敗反例。
