# Tasks

## C01

- 依賴：`（無）`
- 寫域：`AGENTS.md; README.md; plugin-dist/ckrs/; .agents/plugins/; config/ckrs/`
- 需求：REQ-CKRS-01, REQ-CKRS-02, REQ-CKRS-03, REQ-CKRS-24, REQ-CKRS-26, REQ-CKRS-30, REQ-CKRS-31
- 退出：真私人成員、真 skill invocation 及 REQ01/02/03/26 初次 raw；不得以 skeleton 為完整產品
- [ ] C01 完成實作、原生測試、證據與交接（本 Mission 不執行）

## C02

- 依賴：`C01`
- 寫域：`plugin-dist/ckrs/skills/knowledge-search/; config/ckrs/knowledge/; scripts/; tests/knowledge-search/`
- 需求：REQ-CKRS-04, REQ-CKRS-05, REQ-CKRS-06, REQ-CKRS-14, REQ-CKRS-23
- 退出：REQ04–06、14、23 的原生部分真通過；query/raw/locator
- [ ] C02 完成實作、原生測試、證據與交接（本 Mission 不執行）

## C03

- 依賴：`C02`
- 寫域：`plugin-dist/ckrs/skills/knowledge-search/references/parsing/; config/ckrs/knowledge/parsing/; tests/knowledge-search/parsing/`
- 需求：REQ-CKRS-06, REQ-CKRS-08, REQ-CKRS-09, REQ-CKRS-23
- 退出：REQ06/08/09/23 實際本機/解析/混合驗收；非只 README
- [ ] C03 完成實作、原生測試、證據與交接（本 Mission 不執行）

## C04

- 依賴：`C02,C03`
- 寫域：`plugin-dist/ckrs/skills/knowledge-search/references/connectors/; config/ckrs/knowledge/connectors/; tests/knowledge-search/connectors/`
- 需求：REQ-CKRS-04, REQ-CKRS-07, REQ-CKRS-09, REQ-CKRS-10, REQ-CKRS-14, REQ-CKRS-23
- 退出：REQ04/07/09/10/14/23 真 connector/search/ACL/SSRF/timeout 等；未准部分 HOLD
- [ ] C04 完成實作、原生測試、證據與交接（本 Mission 不執行）

## C05

- 依賴：`C02`
- 寫域：`plugin-dist/ckrs/skills/research/; plugin-dist/ckrs/skills/research/references/orchestration/; tests/research/orchestration/`
- 需求：REQ-CKRS-02, REQ-CKRS-03, REQ-CKRS-04, REQ-CKRS-13, REQ-CKRS-15, REQ-CKRS-16, REQ-CKRS-17, REQ-CKRS-18, REQ-CKRS-24, REQ-CKRS-25
- 退出：REQ03/04/13/15–18/24/25 真研究，真 parallel、recursive、background/kill-recover；適用依賴未完則不宣完整
- [ ] C05 完成實作、原生測試、證據與交接（本 Mission 不執行）

## C06

- 依賴：`C02,C05`
- 寫域：`plugin-dist/ckrs/skills/research/references/specialists/; config/ckrs/research/specialists/; tests/research/specialists/`
- 需求：REQ-CKRS-02, REQ-CKRS-10, REQ-CKRS-18, REQ-CKRS-24
- 退出：REQ10/18/24：真專業查詢與正確日期/版本/原文；不是假調用
- [ ] C06 完成實作、原生測試、證據與交接（本 Mission 不執行）

## C07

- 依賴：`C03,C04,C05,C06`
- 寫域：`plugin-dist/ckrs/skills/research/references/evidence/; schemas/; scripts/; tests/evidence/; evaluation/`
- 需求：REQ-CKRS-11, REQ-CKRS-12, REQ-CKRS-13, REQ-CKRS-14, REQ-CKRS-21, REQ-CKRS-22, REQ-CKRS-23, REQ-CKRS-28, REQ-CKRS-29
- 退出：REQ11–14/21–23/28/29，空證據與衝突負測、二 session、研究集 raw
- [ ] C07 完成實作、原生測試、證據與交接（本 Mission 不執行）

## C08

- 依賴：`C07`
- 寫域：`plugin-dist/ckrs/skills/technical-investigation/; plugin-dist/ckrs/skills/technical-investigation/references/; tests/technical-investigation/`
- 需求：REQ-CKRS-13, REQ-CKRS-19, REQ-CKRS-20, REQ-CKRS-22
- 退出：REQ19/20/22：真工程研究與 RCA cause、修補/回歸交接及 improvement candidate
- [ ] C08 完成實作、原生測試、證據與交接（本 Mission 不執行）

## C09

- 依賴：`C07,C08`
- 寫域：`plugin-dist/ckrs/skills/research/references/knowledge/; plugin-dist/ckrs/skills/knowledge-search/references/shared/; plugin-dist/ckrs/skills/technical-investigation/references/shared/; tests/integration/; delivery/`
- 需求：REQ-CKRS-01, REQ-CKRS-15, REQ-CKRS-19, REQ-CKRS-20, REQ-CKRS-25, REQ-CKRS-28, REQ-CKRS-32
- 退出：REQ01/15/19/20/25/28/32：無依賴與無重複主流程、真使用；PA-ASES 自改另案
- [ ] C09 完成實作、原生測試、證據與交接（本 Mission 不執行）

## C10

- 依賴：`C07,C08,C09`
- 寫域：`delivery/; .github/workflows/`
- 需求：REQ-CKRS-01, REQ-CKRS-02, REQ-CKRS-17, REQ-CKRS-22, REQ-CKRS-23, REQ-CKRS-24, REQ-CKRS-25, REQ-CKRS-26, REQ-CKRS-27, REQ-CKRS-28, REQ-CKRS-29, REQ-CKRS-30, REQ-CKRS-31, REQ-CKRS-32
- 退出：REQ01–32 適用 exact set，無 required skip，raw/subject；private candidate / adopted / formal 分欄
- [ ] C10 完成實作、原生測試、證據與交接（本 Mission 不執行）
