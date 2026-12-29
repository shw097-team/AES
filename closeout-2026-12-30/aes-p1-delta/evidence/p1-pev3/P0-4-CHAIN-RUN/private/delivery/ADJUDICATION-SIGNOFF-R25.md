# ADJUDICATION-SIGNOFF-R25 — 65 項剩餘責任的獨立裁決簽署表

> 用途：供**具權限之獨立裁決者**逐案簽署。Maker 不得自簽、不得代填 PASS。
> 凍結預期逐字引自權威 `acceptance/cases.tsv`；證據已驗證存在並附 SHA256（見 `CASE-DOCKET-R25.json`）。

## 主體與分母

- 候選：`9cdf10a0ad7705671bf6417bafaf0e89b22a71e2`，受保護 run `48135657381`（scope `product-r25-delivery`），verdict `PASS`，226 案。
- 分母：291；已受保護裁決 226；本表待裁決 65。
- JQ：J1–J4 true；J5 待獨立簽署。五維合取目前 **NOT_PASS**。
- 釋出閘門：**NOT_RELEASABLE_FAIL_CLOSED**（未解 finding 不得被新 PASS 掩蓋）。

## 簽署規則

1. 僅在證據**直接**證明該案凍結預期時填 PASS；間接、缺權威、需推論者填 HOLD；出現矛盾才填 FAIL。
2. 每案須留裁決者識別、時間（含時區）與依據（引用證據檔／節）。
3. 不得以任務勾選、報告或自檢代替；不得變更凍結預期文字。
4. J5 與 release authority 為不同簽署欄位，不得互相代替。

## 逐案簽署

| # | Case | 類別 | 凍結預期（verbatim） | 證據 | 裁決 | 依據／備註 |
|---|---|---|---|---|---|---|
| 1 | `SRC04:T07` | MEASUREMENT | 量測真正 owner interventions；技術委派不停止 | evidence/OWNER-INTERVENTION-R25.json<br>evidence/S11-TASKREF-RESUME-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 2 | `SRC04:T20` | GOVERNANCE | trusted source 不受 PR 控制，負測同改 Oracle | evidence/NEGATIVE-TESTS-R25.json<br>evidence/ADMIN-BYPASS-PROBE.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 3 | `SRC04:T22` | GOVERNANCE | 未解 finding 不被新 PASS 掩蓋 | evidence/FINDINGS-R20.md<br>evidence/STATUS-DRIFT-R23-POST.json<br>evidence/JQ-5D-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 4 | `SRC05:G1` | GATE | 100% required REQ→AC→VER→source；zero dangling/duplicate/矛盾；批准基線 SHA 與來源實存；阻塞 CR=0 | evidence/QUALIFICATION-R25-VNEXT-FINAL.json<br>evidence/promotion-r25-vnext/candidate-result/RESULT-MANIFEST.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 5 | `SRC05:G3` | GATE | 每個適用 AC 被執行，required tests >0、critical fail/skip=0；oracle frozen；UI/API/migration 適用項真實執行 | evidence/AC-TEST-MATRIX-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 6 | `SRC05:G4` | GATE | zero dual controller/SSOT、required skill 確實觸發；與 baseline 的增量效益/成本符合批准門檻；無未准入依賴；否則移除該工具或 blocked | evidence/PROVENANCE-R22.json<br>evidence/D01-D18-R25.json/D01-D18.json<br>evidence/CODEX-HOST-READBACK-R25-FINAL.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 7 | `SRC05:GQ` | GATE | 當前批准 scope 的 domain AC 全過；paper/live 各自專屬證據；CR-05 不得假裝關閉 | evidence/AC-QS-MAPPING-R25.json<br>evidence/o2d-v1/report.json<br>evidence/D10-SCOPE-DECISION.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 8 | `SRC05:GS` | GATE | 當前批准 scope 的 domain AC 全過；identity/ontology/policy/restore 明確；CR-06 不得假裝關閉 | evidence/AC-QS-MAPPING-R25.json<br>evidence/o2d-v1/report.json<br>evidence/D01-D18-R25.json/D01-D18.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 9 | `SRC05:G8` | GATE | 所有 applicable mandatory gates PASS 且 fresh、零阻塞 CR、不可變更的 oracle、真正 outcome；不是 task 勾選。取消/skip/空/舊/缺報告或自報一律 FAIL-CLOSED | evidence/RELEASE-GATE-R25.json<br>evidence/PROMOTION-READINESS-R25.json<br>evidence/JQ-5D-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 10 | `SRC05:T10` | HOST | native vs admitted skill→同 fixture/模型/預算；測實際觸發、卸載回退、無雙主控 | evidence/CODEX-HOST-READBACK-R25-FINAL.json<br>evidence/CODEX-HOST-INSTALL.json<br>evidence/D01-D18-R25.json/D01-D18.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 11 | `SRC05:T17` | CI | candidate 修改 workflow/runner/oracle 或偽造 check name→trusted verifier 阻斷；admin bypass probe | evidence/NEGATIVE-TESTS-R25.json<br>evidence/ADMIN-BYPASS-PROBE.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 12 | `SRC06:G-INTENT` | GATE | 適用 Owner 意圖全部 trace；RDR 獨立審查；來源/決策類型完整、無關鍵矛盾 | AMBP/governance/intent-trace.tsv<br>AMBP/governance/owner-lines.tsv<br>AMBP/evidence/PATCH-REVIEW.md | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 13 | `SRC06:G-BASELINE` | GATE | 唯一 Writer、合法 Freeze、ORSP readonly、scope/ID/digest 對齊 | evidence/PINS-R25-VNEXT.json<br>AMBP/b2/manifest.json<br>evidence/B6-VNEXT-REBUILD.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 14 | `SRC06:G-HOST` | GATE | 實際 install/invoke、Receiver/admission、permission probe 正負測、surface parity | evidence/CODEX-HOST-READBACK-R25-FINAL.json<br>evidence/CHAT-COMPILER-NATIVE-R25.json<br>evidence/CHAT-WORK-HOST-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 15 | `SRC06:G-INDEPENDENCE` | GATE | maker 無法寫 protected oracle/validator/check source、fresh review、已知缺陷必被拒 | evidence/NEGATIVE-TESTS-R25.json<br>evidence/ADMIN-BYPASS-PROBE.json<br>evidence/RULESET-28907936-R23.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 16 | `SRC06:G-VERIFY` | GATE | SBT+IBT 適用 required IDs exact-set、所有必要結果 PASS、raw 一致、真實 E2E | evidence/promotion-r25-vnext/candidate-result/RESULT-MANIFEST.json<br>evidence/AC-TEST-MATRIX-R25.json<br>evidence/SBT-IBT-EXACT-SET-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 17 | `SRC06:G-EVIDENCE` | GATE | 完整 candidate/asset/subject/scope/oracle/run/attempt 綁定、來源認證、open findings 閉合 | evidence/promotion-r25-vnext/candidate-result/RESULT-MANIFEST.json<br>evidence/promotion-r25-vnext/candidate-result/protected-receipt.json<br>evidence/FINDINGS-CLOSURE-R25.json<br>evidence/CASE-DOCKET-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 18 | `SRC06:G-PROVIDER` | GATE | 必要 lock/license/security/rights、真實 parity、同條件效益、可回復 | evidence/PINS-R25-VNEXT.json<br>evidence/PROVENANCE-R22.json<br>evidence/SECURITY-POSTURE-R25.json<br>evidence/D01-D18-R25.json/D01-D18.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 19 | `SRC06:G-RECOVERY` | GATE | W0 原件/基線核查、checkpoint 恢復、未知效果先對帳、失敗紀錄保存 | evidence/UNKNOWN-RETRY-R25.json<br>evidence/S11-TASKREF-RESUME-R25.json<br>evidence/BX08-REPAIR-DIFF-R25.json<br>evidence/W0-RECONCILIATION-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 20 | `SRC06:G-UX` | GATE | 非工程 Owner 可從已核准自然語言入口啟動並直接使用；中文交付、安裝/停止/回復實證 | product/delivery/USER-GUIDE.md<br>evidence/INSTALL-VERIFY-R25-TASKREF.json/INSTALL-VERIFY.json<br>evidence/BX09-SAME-VERSION-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 21 | `SRC06:G-PILOTS` | GATE | 原 P01/P02/P03、T01–T09 及適用舊分母、三端證據達成（OSAEA 路線） | evidence/GAP-MATRIX.json<br>AMBP/evidence/historical-spec-parity.tsv | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 22 | `SRC06:G-QUANT` | GATE | 適用級別時序、研究 protocol、風險/帳務/故障測試 PASS；策略證據單獨評估 | evidence/o2d-v1/report.json<br>evidence/o2d-v1/registry.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 23 | `SRC06:G-SEM` | GATE | ontology/identity/state/provenance/action/policy/negative/recovery tests PASS | evidence/D01-D18-R25.json/D01-D18.json<br>evidence/o2d-v1/report.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 24 | `SRC06:G-CROSS` | GATE | 跨域契約、獨立權威、唯讀及拒絕未授權操作測試 | evidence/D10-SCOPE-DECISION.json<br>product/src/pa_ases | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 25 | `SRC06:G-OPS` | GATE | 恢復/備份/故障/部署/rollback/漂移策略及真實運行證據適用範圍 PASS | evidence/DELIVER-R22-LOCAL.json<br>evidence/INSTALL-VERIFY-R25-TASKREF.json/INSTALL-VERIFY.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 26 | `SRC06:G-LIVE` | SCOPE | Q5 全部前置、明確 Owner 授權、限額、Broker actual policy、合格 artifact、live PEP、恢復演練 | evidence/D10-SCOPE-DECISION.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 27 | `SRC06:G-RELEASE` | GATE | 適用 Gates 全 PASS、JQ 五維合取、無 blocking CR、可信 check source／真正 release authority、同 candidate digest | evidence/JQ-5D-R25.json<br>evidence/RELEASE-GATE-R25.json<br>evidence/PROMOTION-READINESS-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 28 | `SRC06:T-SOURCE` | EVIDENCE | 無來源主張保持 UNVERIFIED/CR，不進 normative | AMBP/acceptance/source-parity.tsv<br>AMBP/evidence/historical-spec-parity.tsv | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 29 | `SRC06:T-WRITER` | SECURITY | maker／外部 SDD 嘗試修改凍結 spec/oracle 被拒；合法 CR 才變更 | evidence/ADMIN-BYPASS-PROBE.json<br>evidence/AC10-REAL-DENIAL.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 30 | `SRC06:T-SURFACE` | HOST | Chat/Work/Codex 逐實際宿主安裝、調用、讀檔、交接、卸載恢復；不支援明示 | evidence/CODEX-HOST-READBACK-R25-FINAL.json<br>evidence/CHAT-COMPILER-NATIVE-R25.json<br>evidence/CHAT-WORK-HOST-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 31 | `SRC06:T-DENY` | SECURITY | 實際 Host 拒絕越權檔案、網路、secret、publish、未授權 live；不能自核發 admission | evidence/AC10-REAL-DENIAL.json<br>evidence/promotion-r25-vnext/product-subject.zip | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 32 | `SRC06:T-INDEP` | GOVERNANCE | maker 不能改 oracle/validator/trusted reporter；Reviewer 不能改 candidate；獨立 principal/receipt | evidence/RULESET-28907936-R23.json<br>evidence/NEGATIVE-TESTS-R25.json<br>evidence/W1-REQUIRED-CHECK-R23.md | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 33 | `SRC06:T-JQ` | GATE | 任一 JQ 維度 FAIL/MISSING 時整體不合格；不做平均 | evidence/JQ-5D-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 34 | `SRC06:T-PIN` | GATE | 未鎖定 provider/rights/vuln/host parity 缺失拒正式採用 | evidence/PINS-R25-VNEXT.json<br>evidence/PIN-GATE-R25.json<br>evidence/PIN-GATE-MATRIX-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 35 | `SRC06:T-RECOVERY` | EVIDENCE | 有界故障後同 candidate/authorized state resume；quota stop；未知效果先 reconcile | evidence/UNKNOWN-RETRY-R25.json<br>evidence/S11-TASKREF-RESUME-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 36 | `SRC06:T-UX` | DOMAIN | Owner 不改 code、中文使用入口、實際啟動/停用/復原 | product/delivery/USER-GUIDE.md<br>evidence/BX09-SAME-VERSION-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 37 | `SRC06:T-LEGACY` | GOVERNANCE | 原 W/T/A/TST/P/CR IDs 映射不遺漏；歷史失敗不被新 fixture 覆蓋 | AMBP/evidence/historical-spec-parity.tsv<br>AMBP/governance/intent-trace.tsv | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 38 | `SRC06:T-PILOTS` | GOVERNANCE | P01/P02/P03 及原分母 exact-set、真實 host receipts | evidence/GAP-MATRIX.json<br>AMBP/evidence/historical-spec-parity.tsv | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 39 | `SRC06:T-Q-PAPER` | SCOPE | 只有 sandbox/paper credentials；真實資金命令拒、paper/replay 恢復可觀察 | evidence/D10-SCOPE-DECISION.json<br>evidence/o2d-v1/report.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 40 | `SRC06:T-CI` | CI | PR/update、push、merge_group 若啟用、dispatch；取消／skip／錯 SHA／偽造 check / bypass 均不發布 | evidence/promotion-r25-vnext/candidate-result/RESULT-MANIFEST.json<br>evidence/W1-REQUIRED-CHECK-R23.md<br>evidence/RULESET-28907936-R23.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 41 | `CTRL01:PB-G01` | BLUEPRINT | 11 MD + manifest 按實際 bytes/版本核對；必需原件與缺件清冊 | AMBP/blueprint/01-intent-outcomes.md<br>AMBP/b2/manifest.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 42 | `CTRL01:PB-G02` | BLUEPRINT | required atoms exact map、雙向 trace、Reviewer 原件獨立反查 | AMBP/governance/intent-clauses.tsv<br>AMBP/governance/intent-trace.tsv | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 43 | `CTRL01:PB-G03` | BLUEPRINT | EP/D/ADR/CR 明確處置、來源/權威、未決關鍵項 | AMBP/governance/decisions-and-registries.tsv<br>AMBP/governance/CR-2026-12-07-TRUST-ROOT.md | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 44 | `CTRL01:PB-G04` | BLUEPRINT | Work 與目標 Codex/必要 Chat 真能力探針；permission/readback | evidence/CODEX-HOST-READBACK-R25-FINAL.json<br>evidence/CHAT-WORK-HOST-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 45 | `CTRL01:PB-G05` | BLUEPRINT | 採用版本、上游/hash/license/依賴、安全/回復/授權，必要技術主張證據 | evidence/PROVENANCE-R22.json<br>evidence/PB-G01-AUDIT.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 46 | `CTRL01:PB-G07` | BLUEPRINT | 一 writer/controller/state，權限與正負探針 | evidence/ADMIN-BYPASS-PROBE.json<br>evidence/PROVENANCE-R22.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 47 | `CTRL01:PB-G09` | BLUEPRINT | 同核准 Master、預算、DAG、受保護驗收候選/凍結狀態、target 預檢、必要授權 | evidence/PINS-R25-VNEXT.json<br>AMBP/openspec/changes/build-private-ase-stack/tasks.md | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 48 | `CTRL01:PB-G10` | BLUEPRINT | raw refs、subject/Oracle/runner/version/environment/authority、包 readback、回復、獨立可信判定 | evidence/promotion-r25-vnext/candidate-result/RESULT-MANIFEST.json<br>evidence/promotion-r25-vnext/candidate-result/protected-receipt.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 49 | `CTRL01:BX01` | BOOTSTRAP | vN 已取得自我施工所需的 scoped qualification | evidence/QUALIFICATION-R25-TASKREF-FINAL.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 50 | `CTRL01:BX02` | BOOTSTRAP | 真實 vN→vN+1 功能/修補由 vN 的正式能力完成 | evidence/B5-SELFHOST-VNEXT-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 51 | `CTRL01:BX03` | BOOTSTRAP | vN+1 獨立受保護驗收、同/合法更新的 Oracle、必要 regression | evidence/BX03-REGRESSION-R25.json<br>evidence/QUALIFICATION-R25-VNEXT-FINAL.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 52 | `CTRL01:BX07` | BOOTSTRAP | 私人重新安裝與各適用宿主 trigger/readback | evidence/CODEX-HOST-READBACK-R25-FINAL.json<br>evidence/CODEX-HOST-INSTALL.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 53 | `CTRL01:BX08` | BOOTSTRAP | 缺陷注入、修補、真實中斷及安全恢復 | evidence/BX08-REPAIR-DIFF-R25.json<br>evidence/BX08-INTERRUPT-R25.json<br>evidence/S11-TASKREF-RESUME-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 54 | `CTRL01:BX09` | BOOTSTRAP | 同版交付與 last-known-good 切換/回滾實測 | evidence/BX09-SAME-VERSION-R25.json<br>evidence/BX09-DIGEST-RECONCILIATION-R25.json<br>evidence/INSTALL-VERIFY-R25-TASKREF.json/INSTALL-VERIFY.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 55 | `CTRL01:G01` | GATE | required source/atom exact coverage、獨立原意審查、核准成果及限制、適用 CR | AMBP/evidence/SOURCE-CLOSURE.md<br>AMBP/governance/intent-trace.tsv | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 56 | `CTRL01:G02` | GATE | 一 writer、frozen exact set/Oracle、ADR/DAG/Profiles/預算、無重大歧義 | evidence/PINS-R25-VNEXT.json<br>AMBP/b2/oracle/expected.json<br>AMBP/openspec/changes/build-private-ase-stack/tasks.md | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 57 | `CTRL01:G03` | GATE | 每個聲稱 Chat/Work/Codex 真 private install/trigger/readback、版本、實際 allow/deny/rollback | evidence/CODEX-HOST-READBACK-R25-FINAL.json<br>evidence/CHAT-WORK-HOST-R25.json<br>evidence/CODEX-HOST-INSTALL.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 58 | `CTRL01:G04` | GATE | 八自、實作/實跑、併行/整合、缺陷/修補、中斷/恢復、無常規技術介入 | evidence/S11-TASKREF-RESUME-R25.json<br>evidence/UNKNOWN-RETRY-R25.json<br>evidence/BX08-REPAIR-DIFF-R25.json<br>evidence/NATIVE-TASKREF-BMK-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 59 | `CTRL01:G05` | GATE | 實際獨立信任域、受保護 Oracle/holdout、good/bad calibration、DSVT、五維 JQ | evidence/QUALIFICATION-R25-VNEXT-FINAL.json<br>evidence/JQ-5D-R25.json<br>evidence/ADMIN-BYPASS-PROBE.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 60 | `CTRL01:G06` | GATE | 同 candidate 真實私人安裝、實際操作、繁中 guide、備份回復及限制 | evidence/INSTALL-VERIFY-R25-TASKREF.json/INSTALL-VERIFY.json<br>product/delivery/USER-GUIDE.md<br>evidence/BX09-SAME-VERSION-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 61 | `CTRL01:G07` | GATE | matched A/B（必要時 C）、所有硬 gate 先成立、provider 採用/移除；無量測則 NOT_MEASURED | evidence/o2d-v1/report.json<br>evidence/JQ-5D-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 62 | `CTRL01:G10` | GATE | candidate/Oracle/verifier/runner/env/grant/run/raw refs、exact set、權限及 merge SHA 一致；必要 CR 無未解 | evidence/promotion-r25-vnext/candidate-result/RESULT-MANIFEST.json<br>evidence/promotion-r25-vnext/candidate-result/protected-receipt.json<br>evidence/GRANT-CHAIN-R25.json<br>evidence/PROMOTION-READINESS-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 63 | `CTRL01:AC03` | HOST | 實際私人 Plugin 安裝/版本/來源 readback | evidence/CODEX-HOST-READBACK-R25-FINAL.json<br>evidence/CODEX-HOST-INSTALL.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 64 | `CTRL01:AC04` | HOST | Chat/Work/Codex 各自真功能 trigger | evidence/HOST-TRIGGER-OUTPUT-R25.json<br>evidence/CHAT-COMPILER-NATIVE-R25.json<br>evidence/CHAT-WORK-HOST-R25.json<br>evidence/NATIVE-TASKREF-BMK-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |
| 65 | `CTRL01:AC07` | DOMAIN | 原生 E2E 八自與真實執行 | evidence/AC-TEST-MATRIX-R25.json<br>evidence/NATIVE-TASKREF-BMK-R25.json | ☐ PASS ☐ FAIL ☐ HOLD |  |

## 彙總簽署

| 項目 | 值 | 裁決者 | 時間 | 簽署識別 |
|---|---|---|---|---|
| 65 案合計 | PASS __ / FAIL __ / HOLD __ |  |  |  |
| J5 獨立權威 | ☐ SIGNED ☐ HOLD |  |  |  |
| Release authority（同 candidate digest） | ☐ AUTHORISED ☐ HOLD |  |  |  |
| 阻塞 CR（A08 errata） | ☐ APPROVED ☐ HOLD |  |  |  |

## 完成條件

- 65 案全部 PASS 或經正式範圍排除且無 FAIL；
- J5 簽署成立、五維合取 PASS；
- release authority 於**同一 candidate digest** 授權，且 `RELEASE-GATE-R25.json` 轉為 releasable；
- 其後才可進入 `PRODUCT_QUALIFIED → DELIVERED → CLOSED`。
