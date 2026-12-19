# AES AMBP — Agent-Ready Master Blueprint Package (2026.12.19-r2 / v0.2.0 主用版本 MAIN_PRIMARY)

此目錄是 AES（Agentic Engineering Stack）v0.2.0 主用版本（MAIN_PRIMARY；Owner 2026-12-19 由候選升格並併入 main）的 **AMBP** 現行版本。v0.1.0 / `2026.12.19-r1` 的原始內容保留在 git 歷史與各檔標示為「歷史」的段落；若歷史段落與本 r2 契約衝突，以 `OWNER-AUTHORIZATION-2026-12-19-r2.md`、`sources.json`（r2）、OpenSpec `REQ-AES-013..016` 與 `MASTER-BLUEPRINT.md` §9 為準。

## 內容

1. **意圖與目標**：[`GOAL.md`](GOAL.md)（§9 為 v0.2.0 addendum；§1–§8 為 v0.1.0 歷史）、Owner 授權 [`OWNER-AUTHORIZATION-2026-12-19-r2.md`](OWNER-AUTHORIZATION-2026-12-19-r2.md)（現行）與 [`OWNER-AUTHORIZATION-2026-12-19.md`](OWNER-AUTHORIZATION-2026-12-19.md)（v0.1.0 歷史）、總藍圖 [`MASTER-BLUEPRINT.md`](MASTER-BLUEPRINT.md)（§9 為 r2 變更）
2. **四份 Blueprint（可讀版；文末均有 v0.2.0 升級補充）**：
   - `blueprint/01-intent-outcomes.md` — 原意、設計原意、痛點、G0/G1/G2、反證/限制
   - `blueprint/02-domain-requirements.md` — 詞彙表、REQ-AES-001..012（v0.1.0）＋ REQ-AES-013..016（v0.2.0）
   - `blueprint/03-architecture-contracts.md` — 架構、契約、proof/identity/round/lane/CEE/CKRS binding＋v0.2.0 契約增量
   - `blueprint/04-implementation-verification.md` — 階段、AC 對照、LOOP、rollback、限制＋v0.2.0 實作/驗證
3. **PA-ASES Blueprint Compiler 可驗證 bundle**：`bundle/bundle.json`（revision `2026.12.19-r2`、`bundle_digest` `839ddd3b667cc833c3e2765680d35beb7728b2b6a6c06a8745ee28cba8ec5a91`）、`bundle/packs/*`、`bundle/dag.tsv`、`bundle/discovery.json`
   - 來源：[`sources.json`](sources.json)（mission_id `AES`、revision `2026.12.19-r2`、turns U01–U07 + R01–R03、REQ-AES-001..016、宿主 T01–T18 DAG、AC-AES-01..26）
   - 由 PA-ASES Blueprint Compiler runtime 以唯讀方式編譯（`PA-ASES_PRIVATE\src` 的 `python -B -m pa_ases compile`）；重建指令見 [`../scripts/build_ambp.sh`](../scripts/build_ambp.sh)
4. **OpenSpec 單一 active change**：`openspec/changes/build-aes/`（proposal / design / tasks / specs/aes/spec.md；v0.2.0 附加 REQ-AES-013..016）
5. **驗收**：[`acceptance/cases.tsv`](acceptance/cases.tsv)（AC-AES-01..26；不是 PA-ASES 291/226 分母，也不取代它們）
6. **治理**：[`governance/CR-REGISTER.md`](governance/CR-REGISTER.md)（CR-AES-001..011；006–010 v0.2.0 disposition、011 主用升格見文末）

## 驗證方式

```powershell
$env:PYTHONPATH = "$PWD\src"
python -m aes doctor                               # profile 0.2.0 + AMBP bundle r2
python -m aes version                              # 0.2.0 / 2026.12.19-r2 / aes-joint
python -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

或直接呼叫 `aes.paases_bridge.verify_bundle(AMBP/bundle)`。

## 不要誤讀

- 此 AMBP 是 v0.2.0 主用版本（`MAIN_PRIMARY`；Owner 2026-12-19 由候選升格並併入 main），不是正式 OSS release/formal qualification/J5；`1+1>2` 等主張仍依證據邊界。
- `bundle.json` 的 `scope_state=OPEN` 只表示來源無 `missing` 阻斷項；不表示所有主張已 `VERIFIED`。
- 任何 `1+1>2`、品質/成本勝過原生、native Plan E2E 的主張，在對應證據（真 CEE/真 host attestation）前均為 `NOT_PROVEN` / `LIMITED`。
- PA-ASES `PRODUCT_HOLD`/J5 pending、CKRS v0.6.1 release 與 license `PENDING`、AES LICENSE 待 Owner 決定，均不因本升級改變。
