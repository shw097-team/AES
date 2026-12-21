# Design — AES v0.7.0 / AMBP 2026.12.21-r8

## 架構

AES 是 PA-ASES × CKRS 的 thin execution control plane；唯一 Owner、Main 唯一 canonical writer、子代理互斥 scope；不新增第四 plugin/runtime/scheduler。

## 狀態與證據

- AMBP 治理：`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`；runtime `V070_R2_P8_IMPLEMENTED_LOCAL_TESTED`。
- 驗收：P8 runtime AC `PASS_TESTED`；文件契約 `DOC_CONTRACT_TESTED`；acceptance 無待實作項目。
- 本地 receipt：`TEST_ENV_ONLY`、`host_authenticity_verified=false`；不冒充宿主簽章或 formal qualification。

## P8 runtime 設計

1. OIRP：strict role projection、AI 建議不得升 explicit、source→atom→body→REQ→case 反向閉合。
2. AIKD：DOC-00/EEE/五 route／12-slot、三分母、capsule+prose、partial preview/replacement 門檻、可選 NRTV 介面。
3. CEE／evidence-verify：DESCRIPTIVE_ONLY、semantic/independence/challenge 加嚴。
4. SBB：Named→Selected→Qualified→Active、per-tool pin/license/smoke/exit/grant、不自動安裝。
5. RCA：R0–R3／八責任／最小 fix handoff、oracle 不變、CKRS C08 材料。
6. strict gate／handoff：trusted expected IDs、explicit trusted raw root、approved root/DB ACL/fencing、exact member profile、request/brief/scope/plan/task binding、strict_guard 接入 exporter、tree pin registry。
7. host／dogfood：真實本機 process/git probe、host raw root、M2–M4 gating、hash-pinned CI candidate、T-G28 七類 dogfood。

## 邊界

作品授權維持現狀；外部評測、J5／宿主簽章列可選待辦，不阻斷；CEE `DESCRIPTIVE_ONLY`；不改 ruleset；歷史資料不改寫。


## r9 FSC 設計

- RCC/TRC/EDL/DOP/JIT 全部投影到既有 AES profile/orchestrator/plan_registry/bundle/Assure/Deliver；不新增 scheduler/daemon/第四 plugin。
- 新模組皆 stdlib-only：closure.py、tool_realization.py、capability_routing.py、purpose.py；scripts/closure_preflight.py、scripts/edl_dogfood.py。
- 所有新功能結果固定 STRUCTURAL_PASS_ONLY / TEST_ENV_ONLY；本地證據不冒充宿主簽章或 formal qualification。
