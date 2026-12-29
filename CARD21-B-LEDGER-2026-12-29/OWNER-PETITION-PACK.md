# Owner 呈請包（只備不按）— 卡21

- 狀態：PREPARED_ONLY_NOT_PRESSED；本票未按、未代簽。
- 宣稱上限：TEST_ENV_ONLY；active routing 變更仍是真門。

| # | 工單 | 真門（唯一那一下） | 不按的後果 | 到期 | 到期後機械動作 |
|---|---|---|---|---|---|
| C21-OTG-01 | C21-OWNER-GATE-01 / HCS-S5-006 | Owner ACCEPT or REJECT MODEL-CHAIN-DECISION | Direct official route remains; router fallback-only; no active routing change | 2027-01-15 | 到期未按：自動失效、重新分類並自動呈報 Owner |
| C21-OTG-02 | C21-OWNER-GATE-02 / HCS-S7-038 | Owner presses one UAC once in present window | S-grade thin signing stays frozen; TEST_ENV_ONLY | 2027-01-05T00:00:00Z | 到期未按：自動失效、重新分類並自動呈報 Owner |
| C21-OTG-03 | C21-OWNER-GATE-03 / HCS-S7-047 | Owner completes gh login (if needed) so T11 remote facts can be verified and 6 conditions evaluated | No push/remote readback; local sealed baseline remains; authorization lapses 2027-01-05 | 2027-01-05T00:00:00Z | 到期未按：自動失效、重新分類並自動呈報 Owner |
| C21-OTG-04 | C21-OWNER-GATE-04 / HCS-S7-048 | Owner presses one UAC prompt once in present window | No elevation; S-grade thin signing remains frozen; TEST_ENV_ONLY | 2027-01-05T00:00:00Z | 到期未按：自動失效、重新分類並自動呈報 Owner |
| C21-OTG-05 | C21-OWNER-GATE-05 / HCS-S8-008 | Owner ACCEPT or REJECT MODEL-CHAIN-DECISION | Direct official route remains; router fallback only; active routing unchanged | 2027-01-15 | 到期未按：自動失效、重新分類並自動呈報 Owner |
| C21-OTG-06 | C21-OWNER-GATE-06 / HCS-S8-009 | Owner ACCEPT or REJECT model chain candidate | No active routing change; direct route remains | 2027-01-15 | 到期未按：自動失效、重新分類並自動呈報 Owner |
| C21-OTG-07 | C21-OWNER-GATE-07 / HCS-S8-022 | Owner presses one UAC prompt once in present window | No elevation; S-grade thin signing remains frozen; TEST_ENV_ONLY | 2027-01-05T00:00:00Z | 到期未按：自動失效、重新分類並自動呈報 Owner |
