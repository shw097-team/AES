# AES v0.7.0 Goal（AMBP 2026.12.21-r8）

## 1. 定案

| 項目 | 值 |
|---|---|
| Mission | `AES` |
| Product version | `0.7.0` |
| AMBP revision | `2026.12.21-r8` |
| Governance | `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（主用＋可執行施工） |
| Package release | `RELEASED_MAIN_PRIMARY_V0_7_0`（tag `v0.7.0`） |
| Runtime | `V070_R2_P8_IMPLEMENTED_LOCAL_TESTED` |
| R2-P8 | `IMPLEMENTED_LOCAL_TESTED`；全部 P8 runtime AC `PASS_TESTED` |
| Plugins | Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`（tree `6ec12a4d…`） |
| 本地證據 | `TEST_ENV_ONLY`、`host_authenticity_verified=false` |
| 可選待辦 | 作品授權維持現狀、外部獨立評測、J5／宿主簽章（不阻斷全功能使用） |

## 2. 目標

1. 整合 `research/aes-r2p8-rca-2026-12-21/` RCA 與 `research/aes-r2p8-remediation-2026-12-21/` 方案，將 R2-P8 全部 runtime 缺口補齊。
2. 修補 AMBP、AES、AES-PA-ASES、AES-CKRS，完成 OIRP、AIKD、CEE／evidence、SBB、RCA、strict gate、CKRS handoff／tree pin、host／dogfood。
3. 完成版本化封裝、install/readback、manifest、secret scan 與 GitHub 推送。

## 3. 硬邊界

- 單一 Owner、Main 唯一 canonical writer；子代理唯讀或互斥 write scope，不新增第四 plugin／runtime／scheduler。
- 原始上游 `PA-ASES_Workspace`／`CKRS_Workspace`／`AES_Workspace/source` 唯讀；舊 tags／ZIP bytes／歷史 evidence 不改寫。
- CEE 固定 `DESCRIPTIVE_ONLY`，不得恢復已撤回的相對優勢 claim。
- RoundGuard 三輪、early stop、resume 不重置、同根因最多兩策略、UNKNOWN 先 reconcile。
- 憑證只由本機 helper／環境使用，不進 repo／log／argv／artifact；push 前 secret scan 0。
- 本地 receipt 為 `TEST_ENV_ONLY`；不冒充 host attestation、J5 或 formal qualification。

## 4. 驗收

- sources：21 turns／48 REQ／51 DAG／77 AC。
- P8 runtime AC：AC-60..68、72、74、75、77 全數 `PASS_TESTED`；文件契約為 `DOC_CONTRACT_TESTED`。
- 三 repo 全量 pytest 通過；T-G28 七類 dogfood 7/7、fresh reviewer、manifest/secret scan/readback 通過。
- 成功即停；無新進展、terminal 或工程 LOOP 上限即停並如實報告。
