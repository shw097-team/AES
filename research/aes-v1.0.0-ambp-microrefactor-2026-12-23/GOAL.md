# GOAL — AES v1.0.0 全棧 AMBP 微重構升級（2026-12-23）

- **Owner / 唯一 canonical writer**：Main（單一 Owner；子代理只讀或互斥寫入各自的 lane 報告）
- **目標**：跨 6 組前序 R0 研究與 13 份核心來源，整合為一份可施工的 AES v1.0.0 完整 AMBP（非 MVP、非切片、非研究稿）。
- **範圍**：AES 全棧薄控制面、AES-CKRS 研究核心、PA-ASES Blueprint Compiler、PA-ASES FDE Stack、指揮官／Native PLAN／RRR-ABAR-FSAR 共用審查、JIT 七能力、工具選型、治理、驗收與交付。
- **不減範圍原則**：施工可依 DAG 分階段解鎖，但所有必要工作包（R0-01..18、E01..12、K01..12、BC01..12、FDE-01..12、CORE-01..12）都必須在最終版本落地；任何 `OPTIONAL`、`DEFER` 或 `NOT_APPLICABLE` 須有具名證據與 Owner CR，不得用來降級必要義務。
- **終態**：AMBP 編譯成功、bundle 可匯入、來源/需求/驗收雙向滿覆蓋、破壞性審查 0 blocking、fresh 獨立審查 ACCEPT、E2E 演練與交付 readback 成功。
- **誠實邊界**：本地證據為 `TEST_ENV_ONLY`，`host_authenticity_verified=false`，CEE `DESCRIPTIVE_ONLY`；外部獨立評測、J5/宿主簽章、作品授權為非阻斷可選。


- **狀態**：`AMBP_ADMITTED_READY_FOR_IMPLEMENTATION`（已通過 self-check + fresh review；v1 runtime/Release 尚未執行）。

- **LATE REVIEW CLOSURE**：晚到 REWORK IR-BLOCK-001 + round5 IR-BLOCK-002 均已修補；fresh independent review 通知 `ACCEPT`、0 blocking、review sha256 `73a44e7950092136aec0b38c91da50f9df914ad9fbe066883f7feb9897dac84e`；狀態維持 `AMBP_ADMITTED_READY_FOR_IMPLEMENTATION`。
