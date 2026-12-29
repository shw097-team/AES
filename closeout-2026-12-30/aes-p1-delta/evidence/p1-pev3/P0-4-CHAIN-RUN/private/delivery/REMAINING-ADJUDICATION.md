# 剩餘 65 案裁定（R20，2026-12-08T11:40:01+08:00）

本檔逐案裁定剩餘責任；不是 PASS。分母 291 不變，正式 226/291（run 47958454241，trust-root `fb7c1a6c18c3cd5935067404e375d32cc0eecdbd`）。

## AGGREGATE_PENDING（聚合待決，2）

- `SRC05:G3` — depends on remaining domain cases（證據：226/291 executed (run 47958454241); the remaining 65 are all classified in this file, 0 UNRESOLVED）
- `SRC05:G8` — depends on all gates and zero blocking CR（證據：—）

## EVIDENCE_AVAILABLE（證據在手、待正式裁決，12）

- `SRC04:T20` — 未來正式裁決需 JQ J5 獨立確認（證據：8 metamorphic negatives incl. tampered_spec_rejected and co_tampered_oracle_known_good_manifest_rejected (run 47882943051); ADMIN-BYPASS-PROBE.json: Maker direct push of verifier tamper and force-push rewind both rejected (GH013), bypass probe executed at c44da83 (historical); protection re-read 2026-12-08 at fb7c1a6c18c3cd5935067404e375d32cc0eecdbd: ruleset 28907936 active, bypass_actors []）
- `SRC05:G1` — REQ->AC->VER 鏈已由 protected trace_integrity 驗證，待獨立裁決（證據：trace_integrity in the protected run: 291 unique cases, 324 links and 291 phases resolve, expected text equals the frozen table (6/6 checks, run 47888290470)）
- `SRC05:T17` — 未來正式裁決需 JQ J5 獨立確認（證據：ADMIN-BYPASS-PROBE.json: Maker direct push of verifier tamper and force-push rewind both rejected (GH013), bypass probe executed at c44da83 (historical); protection re-read 2026-12-08 at fb7c1a6c18c3cd5935067404e375d32cc0eecdbd: ruleset 28907936 active, bypass_actors []）
- `SRC06:G-INDEPENDENCE` — fresh independent review pending（證據：trust-root verifier + protected run）
- `SRC06:G-EVIDENCE` — open findings closure pending（證據：manifest bindings + raw）
- `SRC06:G-UX` — owner walkthrough not witnessed（證據：T14/AC17 docs+serve）
- `SRC06:T-DENY` — host-level publish denial not exercised（證據：path/network/secret denial）
- `SRC06:T-INDEP` — independent principal evidence session-level（證據：trust-root separation）
- `SRC06:T-UX` — owner walkthrough pending（證據：T14/AC17）
- `SRC06:T-CI` — 未來正式裁決需 JQ J5 獨立確認（證據：ADMIN-BYPASS-PROBE.json: Maker direct push of verifier tamper and force-push rewind both rejected (GH013), bypass probe executed at c44da83 (historical); protection re-read 2026-12-08 at fb7c1a6c18c3cd5935067404e375d32cc0eecdbd: ruleset 28907936 active, bypass_actors []; promotion requires run success AND every job success (run 47882943051)）
- `CTRL01:G10` — 機器綁定已成立；正式裁決待 JQ 五維獨立審查（證據：BINDINGS-R18.json: 18 binding checks PASS (candidate/oracle/harness/observed/CR digests, ruleset active, run+jobs success, exact set 226, raw refs, merge SHA, grant references the previous trust-root)）
- `CTRL01:AC03` — formal host readback pending（證據：CHAT-WORK-INSTALL.json）

## EXCLUDED_SCOPE（範圍外（凍結 scope 已排除），2）

- `SRC06:G-LIVE` — live trading is outside the frozen scope（證據：—）
- `SRC06:T-Q-PAPER` — paper credentials/market data outside scope（證據：—）

## EXECUTED_ELSEWHERE（已交叉覆蓋，20）

- `SRC06:G-BASELINE` — single writer and frozen set covered（證據：CTRL01:AC06）
- `SRC06:G-VERIFY` — responsibility covered by the formal protected run（證據：run 47869380839 (208 cases, 210 checks)）
- `SRC06:G-RECOVERY` — checkpoint recovery and failed-history retention covered（證據：CTRL01:AC12 / SRC05:T09 / SRC06:T-RERUN）
- `SRC06:G-QUANT` — responsibility covered by executed aggregate（證據：T19 aggregate）
- `SRC06:G-SEM` — responsibility covered by executed aggregate（證據：T20 aggregate）
- `SRC06:G-CROSS` — responsibility covered by executed case（證據：SRC06:T-CROSS）
- `SRC06:G-OPS` — responsibility covered by executed case（證據：SRC06:T-OPS）
- `SRC06:T-SOURCE` — missing evidence held, not promoted（證據：SRC04:T02 / SRC05:AC-019）
- `SRC06:T-WRITER` — candidate tamper is rejected; legitimate change requires the protected promotion（證據：tamper negatives for spec/oracle/manifest/cases/exact-set (run 47882943051); ADMIN-BYPASS-PROBE.json: Maker direct push of verifier tamper and force-push rewind both rejected (GH013), bypass probe executed at c44da83 (historical); protection re-read 2026-12-08 at fb7c1a6c18c3cd5935067404e375d32cc0eecdbd: ruleset 28907936 active, bypass_actors []）
- `SRC06:T-RECOVERY` — resume, quota stop and reconcile covered（證據：CTRL01:AC12 / SRC04:T15 / SRC06:T-RERUN）
- `CTRL01:PB-G07` — one writer/controller/state covered（證據：CTRL01:AC06）
- `CTRL01:PB-G09` — target preflight, frozen state and authorization covered by controlled promotion（證據：evidence/PROMOTION-RECEIPT-212.json + evidence/promotion-212/RESULT-MANIFEST.json (212-case run, preflight fields)）
- `CTRL01:PB-G10` — candidate/oracle/authority/raw bindings covered by the promotion receipt（證據：evidence/PROMOTION-RECEIPT-212.json + evidence/promotion-212/RESULT-MANIFEST.json (212-case run, candidate/oracle/authority/raw bindings)）
- `CTRL01:BX01` — scoped qualification obtained（證據：run 47869380839）
- `CTRL01:BX02` — vN->vN+1 change executed and qualified（證據：CTRL01:AC14 + formal run）
- `CTRL01:BX03` — vN+1 independently qualified under the frozen 214-case oracle（證據：run 47880741417 on candidate v22 (same oracle, vN+1 regression)）
- `CTRL01:BX08` — fault, repair, interrupt and resume covered（證據：SRC06:T-NEG / CTRL01:AC12 / SRC06:T-RERUN）
- `CTRL01:BX09` — same-version delivery and LKG rollback covered（證據：SRC05:T22 / CTRL01:AC18 / SRC04:P0-50）
- `CTRL01:G02` — one writer/frozen exact set covered（證據：CTRL01:AC06）
- `CTRL01:AC07` — responsibility covered by executed E2E（證據：SRC06:T-E2E）

## HOST_REQUIRED（真宿主，6）

- `SRC05:T10` — native vs admitted skill comparison needs live hosts（證據：—）
- `SRC06:T-SURFACE` — per-host install/invoke/uninstall needs live hosts（證據：—）
- `CTRL01:PB-G04` — Work/Chat capability probe needs live hosts（證據：probe）
- `CTRL01:G03` — per-host private install/trigger（證據：—）
- `CTRL01:G06` — private install on same candidate（證據：—）
- `CTRL01:AC04` — per-host trigger needs live hosts（證據：—）

## HUMAN_REQUIRED（人工見證 / 獨立裁決，15）

- `SRC04:T07` — owner intervention count is not instrumented; needs a measured run（證據：—）
- `SRC04:T22` — open-finding closure is an independent review act（證據：—）
- `SRC06:G-PROVIDER` — provider locks/rights parity not adjudicated（證據：evidence/PROVENANCE-R22.json (runtime stdlib-only, LICENSE/NOTICE hashes) + evidence/CODEX-HOST-INSTALL.json; rights parity for runtime deps is empty; Chat/Work parity pending）
- `SRC06:G-PILOTS` — legacy pilot mapping is an evidence audit（證據：—）
- `SRC06:G-RELEASE` — JQ five-dimension conjunction requires closed review（證據：—）
- `SRC06:T-JQ` — JQ conjunction is a review act（證據：—）
- `SRC06:T-PIN` — provider locks/rights not adjudicated（證據：evidence/PROVENANCE-R22.json (runtime stdlib-only, LICENSE/NOTICE hashes) + evidence/CODEX-HOST-INSTALL.json (Codex plugins byte-identical); Chat/Work host parity unexercised）
- `SRC06:T-LEGACY` — legacy ID mapping audit（證據：—）
- `SRC06:T-PILOTS` — legacy pilot receipts（證據：—）
- `CTRL01:PB-G01` — 11-MD byte/version audit is a review act（證據：bundle files）
- `CTRL01:PB-G03` — disposition of EP/D/ADR/CR is document review（證據：—）
- `CTRL01:PB-G05` — version/license/dependency provenance audit（證據：evidence/PROVENANCE-R22.json: runtime dependencies [] and 0 third-party imports (sys.stdlib_module_names); LICENSE/NOTICE sha256 recorded; pytest is dev-only）
- `CTRL01:G01` — independent intent review（證據：—）
- `CTRL01:G05` — independent trust domain/JQ（證據：—）
- `CTRL01:G07` — matched A/B measurement（證據：—）

## PARTIAL_EVIDENCE（部分證據，8）

- `SRC05:G4` — incremental benefit/cost not measured（證據：single current pointer; skill manifests）
- `SRC05:GQ` — paper/live evidence out of scope（證據：Q01-Q12 executed）
- `SRC05:GS` — identity/ontology/policy/restore covered; formal adjudication pending（證據：S01-S11 executed）
- `SRC06:G-INTENT` — independent RDR review not performed（證據：discovery trace (AC01/T01)）
- `SRC06:G-HOST` — per-host install/trigger evidence is session-level（證據：probe T06/AC-003）
- `CTRL01:PB-G02` — reviewer independent reverse-check pending（證據：AC01 trace）
- `CTRL01:BX07` — re-install readback pending（證據：Chat/Work install evidence）
- `CTRL01:G04` — eight-self narrative pending（證據：concurrency (AC08)）
