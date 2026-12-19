# AES Master Blueprint（v0.4.0／AMBP 2026.12.20-r4）

**狀態：** `AES 0.4.0` 全域整合升級候選；AMBP `2026.12.20-r4`。Owner 2026-12-20 決策：CKRS `v0.5.0` 唯一基線、`v0.6.1`／`v0.6.2` 失敗反例；Owner 同日撤回前版相對優勢比較需求與原意；CEE 僅描述性比較。formal release `NOT_AUTHORIZED`。

## 1. 身分與憲法

- **Product**：AES（Agentic Engineering Stack），PA-ASES 與 CKRS 的組合／路由契約。
- **Single Owner**：Owner 決定目標、權限、預算與界線；無人值守不等於放棄核准。
- **Main canonical writer**：Main 是唯一合併與狀態寫入者；子代理 `read_only=true`、`canonical_writer=false`。
- **Native-first**：使用既有 Codex Goal／Plan／subagent、PA-ASES Blueprint Compiler／FDE Stack、CKRS v0.5.0；AES 只做薄契約與路由。
- **Read-only upstream**：`PA-ASES_Workspace`、`CKRS_Workspace`、`AES_Workspace/source` 不改；`src/aes` 不 import `pa_ases`／`ckrs`。
- **No fourth runtime**：3 plugins＋1 profile＋1 CLI；不新增 scheduler、daemon、第二 Goal／Plan 或第二 ledger。

## 2. 版本與資產

| 項目 | 現行值 |
|---|---|
| AES | `0.4.0`；bundle digest 見 `core/AES.lock.json` |
| AMBP | `2026.12.20-r4`；15 turns／25 REQ／27 DAG／36 AC |
| Plugins | blueprint-compiler `0.3.4`、fde-stack `0.1.0`、CKRS `0.5.0` |
| CKRS plugin tree | `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f` |
| AES-PA-ASES | PA main `8a9493e`；tree `54b886d…`；PRODUCT_HOLD／J5 pending |
| AES-CKRS | CKRS main `2ec7090`；tree `b48c570…`；v0.5.0；license PENDING |
| License | AES／CKRS `PENDING`；PA-ASES private-use；無正式 release 授權 |

## 3. 核心模組

| 模組 | 責任 |
|---|---|
| `core/profiles/aes-joint.json` | 版本、plugin bindings、三輪、early stop、lane caps、M0–M4、activation 規則、claim_status |
| `src/aes/orchestration.py` | profile 驗證、host probe、GoalCard／ExecPlan DAG／LaneMatrix、scope 正規化、activation 驗證 |
| `src/aes/round_guard.py` | 單一 SQLite：missions、rounds、strategies、effects、goal_bindings、activations |
| `src/aes/cee.py` | 描述性 CEE：preregister、holdout、trial、provenance、evaluate |
| `src/aes/ckrs_v050_bridge.py` | CKRS v0.5 read-only binding receipt；雜湊綁定與 legacy 拒絕 |
| `src/aes/ckrs_bridge.py` | 僅 legacy 0.6.x 證據遷移稽核 |
| `src/aes/paases_bridge.py` | AMBP bundle 唯讀驗證 |
| `src/aes/evidence.py` | 相對路徑 SHA-256 manifest build／verify |
| `src/aes/cli.py` | `python -m aes` JSON CLI |

## 4. v0.4.0 變更（CR-AES-018）

1. **需求撤回**：移除前版相對優勢比較之需求、原始意圖、設計目標、驗收與 claim。
2. **Profile**：`claim_status` 只允許 `native_plan_e2e` 與 `formal_release`；其他 key → `PROFILE_INVALID`。
3. **CEE**：evaluate 的所有結果固定 `claim_scope="DESCRIPTIVE_ONLY"`；移除退役結果欄位；保留 prereg／holdout／provenance 與 legacy 觀測欄位。
4. **AMBP**：sources r4、25 REQ、27 DAG、36 AC；四 PACK 與 OpenSpec 同步；重編 bundle。
5. **保留**：CKRS v0.5.0 baseline、P-1 snapshots、單一 Owner／Main、LOOP ≤5／L3 ≤3、HOLD／license／LIMITED。

## 5. 執行模型

### 5.1 有界狀態

- mission 最多 3 delivery rounds；`ACCEPTED` early stop；round 3 `FAILED` → `EXHAUSTED`；`UNKNOWN` → `BLOCKED_UNKNOWN`。
- `goal_key` 64-hex 且跨 mission alias 不可重用；ACCEPTED 必須帶 64-hex `acceptance_digest` 與非空 `evidence_ref`。
- 每 mission／root cause 最多 2 distinct strategies；第三個回 `STRATEGY_CAP`。
- `effect_id` 穩定；`attempt_id` 分離；`APPLIED` 冪等；`UNKNOWN` 需非空 evidence reconcile；`NOT_APPLIED` 恰一次重試。

### 5.2 Activation 與 lanes

- M1–M4 需要 ACTIVE ExecPlan／LaneMatrix；M2–M4 另需 GoalCard 與 HostCapabilityReceipt。
- M2–M4 `--ckrs-full` 需合法 `AES_CKRS_V050_BINDING_RECEIPT`；M1 需 `single_lane_reason`。
- CKRS full 宣告 2–4 條 read-only lanes；shared active children ≤3；4 lanes 分波 `[3,1]`；write scope 互斥；Python threads 不計 lanes。
- 缺 native Plan 時 portable ExecPlan fallback，標 `LIMITED`；不宣稱 native Plan E2E。

### 5.3 CEE 描述性模型

- `preregister` 一次；holdout `seal`／`open` 各一次；trial 不超 cap、不重複、不需先 open；evaluate 前必須 open 且重驗 holdout hash。
- 非 synthetic trial 需 `telemetry_verified=true`、非空 `raw_ref`、有效 `judge_provenance`；缺／錯型 → `EVIDENCE_UNVERIFIED`。
- evaluate 只作描述性統計與 legacy 觀測（完整配對、interaction、CI、均值、reason、verdict、G0–G2 欄位）；**所有結果固定 `claim_scope="DESCRIPTIVE_ONLY"`**。
- synthetic demo 只證 harness；不是真實研究證據，也不產生任何相對優勢宣稱。

### 5.4 CKRS v0.5 與 PA-ASES

- `bind-ckrs-v050` 驗 brief↔JIT、必要 JIT 節點、triggered O6、query-summary、report-audit、delivery-manifest 與 canonical report 雜湊；輸出結構 receipt。
- `doctor --ckrs-root` 唯讀比較 CKRS name/version/plugin tree/runtime dependency；不符 fail-closed。
- PA-ASES Blueprint Compiler 只讀編譯 `sources.json` → bundle；AES 不寫 PA-ASES 原 repo。

## 6. 驗證與交付

- `pytest`：9 個測試模組、121 passed／1 named skip；結果存 `evidence/tests/pytest-v04.txt` 與 receipt。
- E2E：host probe、activation、round guard、CKRS v0.5 binding、CEE synthetic、AMBP bundle、live doctor。
- Fresh review：v0.4 fresh-context 檢查現行 normative 不再列退休需求、profile 拒退役 key、CEE 僅描述性、邊界未放寬。
- Security／delivery：secret scan 0；wheel／隔離 install／LKG restore；DELIVERY-MANIFEST verify；push readback；clean clone 重跑。
- 工程 LOOP：≤5 iterations；log 在 `evidence/loop/LOOP-LOG-v0.4.0.md`。

## 7. 不宣稱

- 不宣稱正式 release、`PRODUCT_QUALIFIED`、`DELIVERED`、`CLOSED` 或 J5 通過。
- 不宣稱 host authenticity、native Plan E2E 或真實 CEE 效果。
- 不定期把 v0.6.1／v0.6.2 帶回 active baseline。
- 不重新引入 Owner 已撤回的相對優勢比較需求或原意。
