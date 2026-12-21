# 01 — Intent & Outcomes（AES v0.7.0／AMBP 2026.12.21-r8）

## 1. Owner 原意

1. AES 是 PA-ASES × CKRS 的 thin execution control plane，貼合 Native Codex 的 Goal／Plan／subagent／worktree／resume 能力，不重作原生研究能力。
2. 以完整可執行的 AMBP 為單一施工與驗收契約；Main 唯一 canonical writer，子代理只在互斥 write scope 合作。
3. 以 bounded LOOP、三輪 delivery、早停、兩策略上限、UNKNOWN reconcile、fail-closed receipts 維持工程誠信。
4. CEE 僅描述性 `DESCRIPTIVE_ONLY`；不恢復已撤回的相對優勢比較需求、門檻或 claim keys。

## 2. 本輪成果

- R2-P8 全量 runtime 已實作並本地測試：OIRP、AIKD、CEE／evidence、SBB、RCA Specialist、strict gate／evidence、CKRS handoff／tree pin、host／dogfood。
- 版本：AES `0.7.0`、CKRS `0.6.0`、Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`；AMBP `2026.12.21-r8`。
- 立即使用：單一 `aes-joint` profile family、三個既有 plugin、AES／PA／CKRS CLI；無第四 plugin／runtime／scheduler。

## 3. 成功條件

- AC-60..68、72、74、75、77 全部有 executable code、exact test node、raw evidence，狀態 `PASS_TESTED`。
- 文件契約 AC 為 `DOC_CONTRACT_TESTED`；無 runtime 缺口被留為 PLANNED。
- 三 repo 全量 pytest、T-G28 七類 dogfood、fresh review、manifest、secret scan、install/readback、remote push 全部實際通過。

## 4. 不可違反

- 作品授權維持現狀；外部獨立評測、J5／宿主簽章列可選待辦，不阻斷全功能使用。
- 本地證據為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不得冒充宿主簽章或 formal qualification。
- 原始上游唯讀；舊 tags／ZIP bytes／歷史 evidence 不改寫；CEE 只描述性；不改 ruleset。
