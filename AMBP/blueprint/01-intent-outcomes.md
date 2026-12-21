# 01 — Intent & Outcomes（AES v0.9.0／AMBP 2026.12.21-r10）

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


## 5. r9 全棧工程閉環升級（FSC-2026.12.21-r1）

- Owner 用途：單一非工程背景 Owner、個人及授權私人社群、Native E2E 高自主工程；一次授權後自主研究、編制、安裝、施工、實跑、RCA、修補、回歸與驗收。
- 五項整合升級（同一控制面投影，不新增第四 runtime）：DOP 用途驅動治理、RCC 全域需求閉合、TRC 工具鏈落地義務、EDL 實質進化 Dogfood、Native Full-Scope LOOP。
- 能力優先：必要能力不得被定義為 optional 或遺漏；外部資格/授權維持真實狀態但不阻斷日常個人工程；真正的安全、授權、秘密與不可逆邊界仍保留。
- 全量考慮能力、只調用 triggered 能力；正確的 NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY 都要有理由，避免孤兒能力與無故繞過。
- 成果以實際可用、可回復、可驗證為準，不以新增治理文件、收據或守衛代替能力改善；CEE 固定 DESCRIPTIVE_ONLY。


## 6. r10 全棧落地（AES 0.9.0 / AMBP r10）

- 把 r9 的 DOP/RCC/TRC/JIT/EDL 投影完整落地為真實 runtime：工具鏈真實安裝與命令鑑定、closure strict identity、canonical DAG 修補、整合 loop audit、真實缺陷 EDL。
- 消除所有候選、未實作、待實作與阻斷詞樣：必要工具全部 QUALIFIED_ACTIVE；條件式工具 JIT_ON_DEMAND；外部評測/J5/作品授權是非阻斷可選。
- 無第四 runtime/scheduler；CEE 固定 DESCRIPTIVE_ONLY；所有證據 TEST_ENV_ONLY、host_authenticity_verified=false。
