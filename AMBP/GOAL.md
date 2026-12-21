# AES v0.8.0 Goal（AMBP 2026.12.21-r9）

## 1. 定案

| 項目 | 值 |
|---|---|
| Mission | `AES` |
| Product version | `0.8.0` |
| AMBP revision | `2026.12.21-r9` |
| Governance | `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（主用＋可執行施工） |
| Package release | `RELEASED_MAIN_PRIMARY_V0_8_0`（tag `v0.8.0`） |
| Runtime | `V080_FULLSTACK_FSC_IMPLEMENTED_LOCAL_TESTED` |
| Plugins | Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`（tree `6ec12a4d…`） |
| 本地證據 | `TEST_ENV_ONLY`、`host_authenticity_verified=false` |
| 可選待辦 | 作品授權維持現狀、外部獨立評測、J5／宿主簽章（不阻斷全功能使用） |

## 2. 目標

1. 以《AES全棧工程閉環_升級藍圖》(AES-FSC-2026.12.21-r1) 與《AES 全棧閉環_升級_討論》升級現行 AMBP r8 至 r9。
2. 在既有 AES 控制面新增 DOP（用途驅動治理）、RCC（需求→能力→任務→驗收閉合）、TRC（工具落地義務）、EDL（實質進化 Dogfood）、JIT 全能力路由投影；不新增第四 runtime/scheduler。
3. 修補 CI 可重現性、closure preflight、Owner 摘要；同步 blueprint、OpenSpec、bundle、profile、lock、plugin-dist、release ZIP、manifest 與證據。
4. 版本化推送 GitHub main + tag v0.8.0 並 readback；保留歷史 r8/舊 tags/bytes。

## 3. 硬邊界

- 單一 Owner、Main 唯一 canonical writer；子代理唯讀或互斥 write scope；無第四 plugin／runtime／scheduler。
- 原始上游與 source 唯讀；舊 tags／ZIP bytes／歷史 evidence 不改寫。
- CEE 固定 `DESCRIPTIVE_ONLY`；不恢復已撤回之相對優勢 claim；不改 ruleset。
- 憑證只由本機 helper／環境使用，不進 repo/log/argv/artifact；push 前 secret scan 0。
- 本地 receipt 為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不冒充 host attestation、J5 或 formal qualification。

## 4. 驗收

- sources：27 turns／60 REQ（REQ-AES-001..060）／69 DAG（T01..T69）／97 AC（AC-AES-01..97）；未實作缺口＝0。
- AC-AES-78..97 全部有 exact test node + raw evidence（AC-93 為 DOC_CONTRACT_TESTED）。
- 全量 pytest（AES/PA/CKRS）、Tier A dogfood、EDL Tier B IMPROVED、closure preflight 正負測、manifest/secret scan、release v0.8.0 install/readback 通過。
- 成功即停；無新進展、terminal 或工程 LOOP 上限即停並如實報告。
