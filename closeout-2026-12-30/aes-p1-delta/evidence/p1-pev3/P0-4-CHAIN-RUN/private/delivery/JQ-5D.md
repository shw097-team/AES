# JQ 五維合取（AMBP 04.5）

快照：trust-root `fb7c1a6c18c3cd5935067404e375d32cc0eecdbd`、run `47958454241`、candidate `79850e1`、正式 226/291、剩餘 65。

> J1–J5 僅為驗收器自檢，**不得**取代產品資格；本表為正式合取。

## OVE · Value / outcome evidence — **MEASURED（資料）／待獨立裁決**

- 定義：Matched A/B (and C when needed) trials on the same fixture, model, oracle, permissions, environment and limits, recording the twelve AMBP comparison metrics; small smoke samples are NOT_MEASURED.
- 證據：O2D first batch A 3/3、B-core 3/3（12 指標）；B-qualified 0/3；delivery/tools/o2d_trial.py（協議已凍結，尚未執行 → NOT_MEASURED）；src/pa_ases/bench.py (paired trial, twelve metrics, NOT_MEASURED rule)；src/pa_ases/compare.py (same dataset/run/version gate, judge cannot mask a hard fail)
- 證據：O2D 九次（A 3/3、B-core 3/3、B-qualified 3/3）、12 指標全量；硬 gate 全真
- 缺口：Maker 以外身分的獨立裁決（量測資料不等於 JQ PASS）

## RCV · Requirements conformance — **PARTIAL**

- 定義：Every applicable REQ/AC is executed against the frozen exact set with the frozen expected text, raw re-adjudication and zero unresolved blocking findings.
- 證據：protected run 47958454241: 226/291 formal, 228/228 checks；trace_integrity 6/6 (291 unique, links/phases resolve, expected == frozen table)
- 缺口：65 cases not executed or awaiting adjudication (226/291 formal)

## IAQA · Architecture / implementation quality — **PARTIAL**

- 定義：Trusted verifier with mutation negatives; no dual controller; required skills trigger; independently reviewed architecture and implementation.
- 證據：8 metamorphic negatives (oracle/known-good/manifest co-tamper, fixtures, freeze, cases, exact set, spec)；expected_matches_frozen (trusted oracle == frozen table == baseline expected)；admission/controller/skill checks inside the harness
- 缺口：independent architecture and implementation review (PB-G02 / G-INTENT)；first-hand per-host surface parity

## GACA · Governance / authorization compliance — **PARTIAL**

- 定義：Controlled promotion with change request, fast-forward only, ruleset restored, authoritative readback, and a genuinely independent admin identity.
- 證據：CR + manifest digests, ruleset disable->push->restore->readback on every promotion；ADMIN-BYPASS-PROBE: direct push and force push rejected (GH013)；AUDIT-PROMOTION-PRIVILEGE.json (findings F1-F6)
- 缺口：separate admin identity (Maker and admin are the same account shw097)；environment reviewers / required approval on the promotion workflow

## EIFS · Evidence integrity / freshness / sufficiency — **PARTIAL**

- 定義：Per-run raw evidence, digests, manifest and receipt binding; fresh at decision time; sufficient to re-adjudicate without trusting the producer.
- 證據：RESULT-MANIFEST + protected-receipt + PROMOTION-RECEIPT per promotion；attested result job success on the protected run；CALIBRATION-*-LOCAL records with runner re-adjudication
- 缺口：independent re-adjudication of the raw set by a party other than Maker

## 合取：**NOT_PASS**

- 規則：PASS only when all five dimensions are PASS at the same trust-root
- 任一維非 PASS 即不得宣告 PRODUCT_QUALIFIED；獨立裁決須由 Maker 以外之身分完成。
