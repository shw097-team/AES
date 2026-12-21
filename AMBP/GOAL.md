# AES v0.9.0 Goal（AMBP 2026.12.21-r10）

## 1. 定案

| 項目 | 值 |
|---|---|
| Mission | `AES` |
| Product version | `0.9.0` |
| AMBP revision | `2026.12.21-r10` |
| Governance | `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（主用＋可執行施工） |
| Package release | `RELEASED_MAIN_PRIMARY_V0_9_0`（tag `v0.9.0`） |
| Runtime | `V090_FULLSTACK_R10_IMPLEMENTED_LOCAL_TESTED` |
| Plugins | Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`（tree `6ec12a4d…`） |
| 本地證據 | `TEST_ENV_ONLY`、`host_authenticity_verified=false` |
| 非阻斷可選待辦 | 作品授權選擇、外部獨立評測、J5/宿主簽章（不影響全功能，不提醒） |

## 2. 目標

1. 把 AMBP r9 的 DOP/RCC/TRC/JIT/EDL 從結構投影落地為真實 runtime 強制與整合 CLI。
2. 真實安裝並鑑定工具鏈（OpenSpec 2.4.1、mise 2026.12.14、REA 7.2.0、zizmor 1.33.1、Node 24.24.0），全部 QUALIFIED_ACTIVE，消除所有候選/未實作/缺口詞樣。
3. 修補真實缺陷 D1/D2、完成 real-defect EDL Tier B、loop audit 整合、全量回歸、CI 同 SHA success、v0.9.0 發布與 readback。

## 3. 硬邊界

- 單一 Owner、Main 唯一 canonical writer；無第四 plugin/runtime/scheduler。
- 原始上游與 r9/舊 tags/bytes/evidence 唯讀保留；CEE DESCRIPTIVE_ONLY；不改 ruleset。
- 本地證據 TEST_ENV_ONLY、host_authenticity_verified=false；外部評測/J5/作品授權為非阻斷可選。
