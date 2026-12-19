# AES — Agentic Engineering Stack (v0.2.0 · MAIN_PRIMARY)

**AES = PA-ASES × CKRS 的組合與路由契約**：三個既有 Plugin（PA-ASES Blueprint Compiler 0.3.4、PA-ASES FDE Stack 0.1.0、CKRS 0.6.1）＋ 一個薄 `aes-joint` profile（資料檔）＋ `aes` 編排 CLI。AES 不新增第四個 Plugin、不建 scheduler、不重作原生 Goal/Plan/多子代理研究能力。

> **狀態：** **主用版本 MAIN_PRIMARY**（v0.2.0 / AMBP `2026.12.19-r2`；Owner 2026-12-19 授權由候選升格為主用並併入 main；v0.1.0 `FIRST_USABLE_CANDIDATE` 為歷史基準）。`1+1>2`、品質/成本勝過原生目前一律 **`NOT_PROVEN`**——須依 AMBP 的 CEE 預登記實跑才可宣稱。AES 不改 PA-ASES（維持 `PRODUCT_HOLD`/J5 pending）或 CKRS（v0.6.1, license PENDING）既有狀態。AES 的 LICENSE 待 Owner 指定，見 [LICENSE-PENDING.md](LICENSE-PENDING.md)。

## 這個 repo 是什麼

| 路徑 | 內容 |
|---|---|
| [`AMBP/`](AMBP/README.md) | **Agent-Ready Master Blueprint Package**：GOAL、四份 Blueprint、PA-ASES Blueprint Compiler 產生的 `bundle/`（`bundle.json`/`packs/`/`dag.tsv`/`discovery.json`）、OpenSpec `build-aes`、acceptance cases、CR register、Owner 授權記錄 |
| [`core/`](core/) | `profiles/aes-joint.json`（三輪、early stop、lane caps、M0–M4、claim 狀態）、`contracts/`（JSON Schemas）、`policies/`（authority/effects/qualification） |
| [`src/aes/`](src/aes/) | 可用 CLI 與模組：`orchestration`（probe/GoalCard/ExecPlan/LaneMatrix）、`round_guard`（單一 SQLite 狀態：三輪/策略/effect）、`cee`（預登記/封存/判定）、`ckrs_bridge`（CKRS 0.6.1 binding）、`paases_bridge`（AMBP bundle 驗證）、`evidence`、`cli` |
| [`tests/`](tests/) | pytest 測試（無網路；每項契約含負測） |
| [`evidence/`](evidence/) | 本輪 LOOP 日誌、真 CLI E2E 輸出、測試 raw、外部 CKRS run 複本、fresh review |
| [`scripts/`](scripts/) | `e2e_demo.py`（真 CLI demo）；`build_ambp.sh`（PA-ASES compile 的重建指令） |
| [`docs/`](docs/) | 快速上手、證據地圖、前輪研究報告、LOOP 報告 |

> **Reuse-first（Owner 追加原則）：** 本專案最大化重用既有工具鏈與 runtime（PA-ASES Blueprint Compiler/FDE Skills、CKRS 0.6.1 gate、Codex 原生 Goal/subagent、SQLite、pytest、Git/GitHub、前輪研究證據），只保留必要的最小自建 glue。完整重用／自建／不採用對照見 [`docs/REUSE-DECISIONS.md`](docs/REUSE-DECISIONS.md)。

## 快速開始（Python 3.11+, 無第三方 runtime 依賴）

```powershell
cd <repo-root>
$env:PYTHONPATH = "$PWD\src"
python -m aes version
python -m aes doctor
python -B -m pytest -q -p no:cacheprovider
python scripts\e2e_demo.py
```

可選安裝：`python -m pip install -e .` 後直接使用 `aes ...`。

### CLI 一覽（全部輸出 JSON）

```text
python -m aes version
python -m aes doctor [--root PATH]                  # 唯讀：profile + AMBP bundle digest
python -m aes profile show
python -m aes host-probe --tools-json '["goals__get_goal","multi_agent_v1__spawn_agent", ...]'
python -m aes plan validate --plan FILE [--goal-card FILE] [--lenient]
python -m aes round init|begin|finish|status ...    # 三輪上限、early stop、resume 不重置
python -m aes strategy record ...                   # 每根因最多 2 策略
python -m aes effect begin|complete|unknown|reconcile|status ...
python -m aes bind-ckrs --run-dir DIR --mission-id ID --goal-digest SHA64 --plan-digest SHA64
python -m aes cee preregister|status|seal-holdout|open-holdout|record-trial|evaluate --study DIR ...
python -m aes manifest-build --run-dir DIR --out FILE
python -m aes verify-manifest --manifest FILE --run-dir DIR
```

### 一次典型 AES 啟用（strict profile）

1. **GoalCard**（`goal_id`、objective、constraints、verification、stop_conditions、source=`HOST_NATIVE_GOAL|PORTABLE_GOAL`）。
2. **ExecPlan**（append-only `plan_id/plan_version/goal_id/status/tasks`，每 task 有 `lane`、`write_scope`、`depends_on`、`expected`）；以 `aes plan validate` 驗拓樸與 scope 互斥。
3. **LaneMatrix**（CKRS full 宣告 2–4 read-only lanes；共享同時 active children ≤3，超出以分波 spawn；`canonical_writer=false`）。
4. **host-probe**：實際工具清單 → `HostCapabilityReceipt`。本機 2026-12-19 觀測：`goal/spawn/send/wait/close` 可用、**無 native Plan → `portable_execplan_fallback`（LIMITED）**；缺必要群組回 `BLOCKED_HOST_CAPABILITY`。
5. **RoundGuard**：`round init`（單一 mission binding + deadline）→ `begin` → `finish`（`ACCEPTED` 早停；`FAILED` 第 3 輪 → `EXHAUSTED`；`UNKNOWN` → `BLOCKED_UNKNOWN`；第 4 次 `begin` 拒）。
6. **Effect**：穩定 `effect_id`（不含易變 plan/lane/attempt）與獨立 `attempt_id`；`APPLIED` 冪等重用；`UNKNOWN` 未 reconcile 前不得重送；`NOT_APPLIED` 僅允許一次重試。
7. **CKRS 0.6.1 研究（如需）**：用 CKRS 自己的 gate（`host-activation-probe` → `research-bootstrap` → 原生 2–4 read-only 子代理 → `host-receipt-verify --local-test-env-only` → `research-closeout`），再用 `aes bind-ckrs` 把 CKRS run 的 `brief/goal-card/execplan/gate/activation(/completion)` 綁成 AES 父子 receipt（結構性 `TEST_ENV_ONLY`，`host_authenticity_verified=false`）。
8. **CEE**：`aes cee preregister`（arms 至少 N/P/C/J、門檻/α/seed/trial_cap）→ `seal-holdout` → 實跑後 `record-trial` → `evaluate`（G0→G1→G2；interaction `I=QJ−QP−QC+QN`；無 CI 下界>0 不得宣 `1+1>2`）。

## 設計紅線（Summary）

- **PA-ASES / CKRS 原始 Workspace 只讀**：本 repo 不含也不修改 `PA-ASES_Workspace` 或 `CKRS_Workspace`；`src/aes` 不 import `pa_ases` 或 `ckrs`（有 isolation test）。
- **不捏造證據**：`host-probe`/`bind-ckrs` 是 caller-supplied/結構性 receipt，不是 host 認證；`TEST_ENV_ONLY` 不等於正式資格。`1+1>2` 與勝過原生在 CEE 實跑 PASS 前維持 `NOT_PROVEN`。
- **三輪 / 兩策略 / early stop**：`max_delivery_rounds=3`、`max_same_root_cause_strategies=2`；resume 不得重置。
- **無秘密**：憑證只由本機環境/helper 使用，不入 repo、log、文件或模型輸出。

## AMBP 與交付

- 入口：[AMBP/README.md](AMBP/README.md)、[AMBP/MASTER-BLUEPRINT.md](AMBP/MASTER-BLUEPRINT.md)、[AMBP/GOAL.md](AMBP/GOAL.md)
- 四 PACK：`AMBP/blueprint/01-intent-outcomes.md` … `04-implementation-verification.md`；PA-ASES 編譯產物在 `AMBP/bundle/`
- 驗收：[AMBP/acceptance/cases.tsv](AMBP/acceptance/cases.tsv)、[docs/EVIDENCE-MAP.md](docs/EVIDENCE-MAP.md)
- 本輪 LOOP 證據：[evidence/loop/LOOP-LOG.md](evidence/loop/LOOP-LOG.md)、[docs/LOOP-REPORT.md](docs/LOOP-REPORT.md)
- 交付 manifest：`DELIVERY-MANIFEST.json`（相對於 repo root 的 SHA-256 清單；以 `aes verify-manifest` 重驗）

## 已知限制

- 本機沒有 native `Plan/update_plan` 工具：`plan_available=false`，AES 以 portable ExecPlan + `LIMITED` 標示；不宣稱 native plan E2E。
- CKRS 0.6.1 `--local-test-env-only` 成功為 `STRUCTURAL_ONLY_LOCAL_TEST`，`host_authenticity_verified=false`；正式 host attestation 未取得。
- 遠端 GitHub 狀態以 repo readback 為準；CI workflow 為候選（不設 required check）。
- CEE 在 repo 內只有合成 demo（明標 synthetic）；真實 effectiveness 需 Owner 核准的受控 study。
- AES v0.2.0 主用版本（MAIN_PRIMARY）不宣稱正式 OSS/formal release；LICENSE 仍待 Owner 選擇（All rights reserved until then）；PA-ASES/CKRS 外部狀態不變。

## v0.2.0 升級重點（2026.12.19-r2）

- **Activation 強制閘門**：`aes activation validate --mode M1..M4 --goal-card ... --plan ... --host-receipt ... --lanes ... --state ...`；M1–M4 需 ACTIVE ExecPlan + LaneMatrix（M2–M4 2–4 read-only 互斥 lanes 且 distinct worktree/base_commit），M2–M4 另需 GoalCard 與完整 HostCapabilityReceipt；CKRS binding 若提供則全驗。登記後 `round begin`/`effect begin` 才可執行，缺失回 `ACTIVATION_REQUIRED`；同 mission 第二個不同 activation 回 `ACTIVATION_CONFLICT`。
- **Effect mission 隔離**：`effect begin/complete/unknown/reconcile/status` 與 CLI 全部必填 `--mission`。
- **CEE 硬化**：prereg digest 重驗、trial digest 檢查、holdout seal→record→open→evaluate（open/evaluate 重雜湊、未 open 不得 evaluate）、單 writer 鎖 `STUDY_BUSY`、`confidence==1-alpha`、pair strip、非負成本、synthetic demo 的 `claim_scope` 固定 `NOT_PROVEN`。
- **契約硬化**：full profile validation、scope 嚴格正規化、probe token 邊界、manifest `excluded`/結構檢查/symlink 不跟隨、bundle 必要 5 成員/unique/role、CKRS bridge dict/containment、argparse JSON errors exit 2、`aes lanes validate`。
- **未變**：`1+1>2`／品質成本優勢 `NOT_PROVEN`；native Plan E2E `LIMITED`；`host_authenticity_verified=false`；PA-ASES `PRODUCT_HOLD`/J5、CKRS/AES license 不變；正式 release `NOT_AUTHORIZED`。
- **主用升格／結案／移交**：`CLOSEOUT.md`（結案）、`HANDOFF.md`（新 session 續作入口）、`OWNER-AUTHORIZATION-2026-12-19-r2.md`/`AMBP/OWNER-AUTHORIZATION-2026-12-19-r2.md`、`AMBP/OWNER-AUTHORIZATION-2026-12-19-main-promotion.md`。
- 本次升級證據：`evidence/tests/`（pytest 全綠 + raw）、`evidence/e2e/`（v0.2.0 E2E）、`evidence/review/fresh-review-4.md`、`evidence/delivery/`（push readback、clean clone）、`evidence/loop/LOOP-LOG.md`、`docs/LOOP-REPORT.md`；CKRS 研究 run 在 `AES_Workspace/upgrade-2026.12.19-r2/`。
