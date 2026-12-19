# AES — Agentic Engineering Stack (v0.3.0 · v0.2.0 MAIN_PRIMARY historical)

**AES = PA-ASES × CKRS 的組合與路由契約**：三個既有 Plugin（PA-ASES Blueprint Compiler 0.3.4、PA-ASES FDE Stack 0.1.0、**CKRS 0.5.0**）＋ 一個薄 `aes-joint` profile（資料檔）＋ `aes` 編排 CLI。AES 不新增第四個 Plugin、不建 scheduler、不重作原生 Goal/Plan/多子代理研究能力。

> **狀態：** **v0.3.0 全域整合升級候選**（AMBP `2026.12.20-r3`）；v0.2.0／AMBP `2026.12.19-r2` 為主用歷史版本。Owner 2026-12-20 決策：**CKRS v0.5.0 為唯一整合基線；v0.6.1／v0.6.2 僅是失敗反例**。`1+1>2`、品質／成本勝過原生一律 **`NOT_PROVEN`**；PA-ASES 維持 `PRODUCT_HOLD`/J5 pending，CKRS/AES license 仍 `PENDING`；本地證據 `TEST_ENV_ONLY`。

## 這個 repo 是什麼

| 路徑 | 內容 |
|---|---|
| [`AMBP/`](AMBP/README.md) | **Agent-Ready Master Blueprint Package**：GOAL、四份 Blueprint、PA-ASES Blueprint Compiler 產生的 `bundle/`（`bundle.json`/`packs/`/`dag.tsv`/`discovery.json`）、OpenSpec `build-aes`、acceptance cases、CR register、Owner 授權記錄 |
| [`core/`](core/) | `profiles/aes-joint.json`（三輪、early stop、lane caps、M0–M4、claim 狀態）、`contracts/`（JSON Schemas）、`policies/`（authority/effects/qualification） |
| [`src/aes/`](src/aes/) | 可用 CLI 與模組：`orchestration`、`round_guard`（三輪/goal_key/策略/effect）、`cee`（provenance gate）、`ckrs_v050_bridge`（現行 CKRS v0.5 binding）、`ckrs_bridge`（legacy 0.6.1 only）、`paases_bridge`、`evidence`、`cli` |
| [`tests/`](tests/) | pytest 測試（無網路；每項契約含負測） |
| [`evidence/`](evidence/) | 本輪 LOOP 日誌、真 CLI E2E 輸出、測試 raw、外部 CKRS run 複本、fresh review |
| [`scripts/`](scripts/) | `e2e_demo.py`（真 CLI demo）；`build_ambp.sh`（PA-ASES compile 的重建指令） |
| [`docs/`](docs/) | 快速上手、證據地圖、前輪研究報告、LOOP 報告 |

> **Reuse-first（Owner 追加原則）：** 本專案最大化重用既有工具鏈與 runtime（PA-ASES Blueprint Compiler/FDE Skills、CKRS v0.5.0 OutcomeContract/JIT、Codex 原生 Goal/subagent、SQLite、pytest、Git/GitHub、前輪研究證據），只保留必要的最小自建 glue。完整重用／自建／不採用對照見 [`docs/REUSE-DECISIONS.md`](docs/REUSE-DECISIONS.md)。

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
python -m aes doctor [--root PATH] [--ckrs-root PATH]  # 唯讀：profile + AMBP bundle；可選 live CKRS 0.5.0/tree readback
python -m aes profile show
python -m aes host-probe --tools-json '["goals__get_goal","multi_agent_v1__spawn_agent", ...]'
python -m aes plan validate --plan FILE [--goal-card FILE] [--lenient]
python -m aes round init|begin|finish|status ...    # 三輪上限、early stop、resume 不重置
python -m aes strategy record ...                   # 每根因最多 2 策略
python -m aes effect begin|complete|unknown|reconcile|status ...
python -m aes bind-ckrs --run-dir DIR --mission-id ID --goal-digest SHA64 --plan-digest SHA64  # LEGACY only
python -m aes bind-ckrs-v050 --run-dir DIR --mission-id ID --goal-digest SHA64 --plan-digest SHA64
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
7. **CKRS v0.5.0 研究（如需）**：用 CKRS `brief` → `jit-init/advance` → `search` → `report-audit`／`evidence-verify` → `ledger-summary` → `manifest-build`；以原生 2–4 read-only 子代理執行研究，再用 `aes bind-ckrs-v050` 驗 brief↔JIT、report-audit、query-summary、delivery-manifest 並產生 `AES_CKRS_V050_BINDING_RECEIPT`（`LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`）。
8. **CEE**：`aes cee preregister`（arms 至少 N/P/C/J、門檻/α/seed/trial_cap）→ `seal-holdout` → 實跑後 `record-trial` → `evaluate`（G0→G1→G2；interaction `I=QJ−QP−QC+QN`；無 CI 下界>0 不得宣 `1+1>2`）。

## 設計紅線（Summary）

- **PA-ASES / CKRS 原始 Workspace 只讀**：本 repo 不含也不修改 `PA-ASES_Workspace` 或 `CKRS_Workspace`；`src/aes` 不 import `pa_ases` 或 `ckrs`（有 isolation test）。
- **不捏造證據**：`host-probe`／`bind-ckrs-v050` 是 caller-supplied／結構性 receipt，不是 host 認證；`TEST_ENV_ONLY` 不等於正式資格。`1+1>2` 與勝過原生在真 CEE 實跑 PASS 且 provenance 成立前維持 `NOT_PROVEN`。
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
- CKRS v0.5.0 binding 是檔案／雜湊結構 receipt：`LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`；正式 host attestation 未取得。0.6.1 的舊 gate 只保留作歷史反例。
- 遠端 GitHub 狀態以 repo readback 為準；CI workflow 為候選（不設 required check）。
- CEE 在 repo 內只有合成 demo（明標 synthetic）；真實 effectiveness 需 Owner 核准的受控 study。
- AES v0.3.0 候選不宣稱正式 OSS/formal release；LICENSE 仍待 Owner 選擇（All rights reserved until then）；PA-ASES/CKRS 外部狀態不變。

## v0.3.0 升級重點（2026.12.20-r3）

- **CKRS v0.5.0 rebaseline**：Owner 決策 v0.5.0 唯一基線、v0.6.1／0.6.2 失敗反例；profile `plugin_bindings.ckrs=0.5.0`、plugin tree `6fbabda…`；舊 0.6.1 binding 在 activation 一律 `DEPRECATED_CKRS_BINDING`。
- **P-1 凍結快照**：`AES_Workspace/AES-PA-ASES`（main `8a9493e`）與 `AES_Workspace/AES-CKRS`（main `2ec7090`/v0.5.0）是無 origin 的獨立本機 clone；`freeze-manifests/BASELINE-FREEZE.json` 與兩份 SHA-256 inventory；目錄別名不改 plugin identity。
- **v0.5 bridge**：`aes bind-ckrs-v050` 驗 brief↔JIT、required JIT nodes、triggered O6、query-summary、report-audit、delivery-manifest 與 canonical report；缺件／tamper／legacy 0.6 artifact 皆 fail-closed。
- **live doctor**：`aes doctor --ckrs-root <AES-CKRS/plugin-dist/ckrs>` 唯讀跑 CKRS `version`，JSON object 的 name=`ckrs`、version `0.5.0`、tree `6fbabda…`、`runtime_dependency_on_pa_ases=false` 全符才 `VERIFIED_READBACK`；不符回 `BINDING_MISMATCH`、exit 1；未提供旗標只標 `NOT_PROVIDED`。
- **Goal/Plan 不重置**：`goal_bindings(goal_key PK, mission_id UNIQUE)`；`goal_key` 必填 64-hex（通常 GoalCard canonical_digest），缺 → `GOAL_KEY_REQUIRED`；同 goal_key 新 mission/binding alias → `GOAL_KEY_CONFLICT`；`round finish --outcome ACCEPTED` 必填 `--acceptance-digest` 64 hex 與 `--evidence-ref`，缺 → `ACCEPTANCE_EVIDENCE_REQUIRED`。
- **Activation 真消費**：`activation validate --ckrs-full` 於 M2–M4 無 v0.5 binding → `CKRS_BINDING_REQUIRED`；M1 必須 `single_lane_reason`。
- **CEE provenance**：非 synthetic PASS 需 trial `telemetry_verified`、`raw_ref`、`judge_provenance`（獨立 judge）；缺／錯型 → `EVIDENCE_UNVERIFIED`／`NOT_PROVEN`，synthetic 仍 `NOT_PROVEN`。
- **AMBP r3**：`sources.json` 2026.12.20-r3（14 turns／24 REQ／26 DAG／35 AC）經 PA-ASES Blueprint Compiler 重編，digest 以 `AMBP/bundle/bundle.json` 為準。
- **未變**：`1+1>2`、品質／成本優勢 `NOT_PROVEN`；Native Plan E2E `LIMITED`；PA-ASES `PRODUCT_HOLD`/J5；CKRS/AES license `PENDING`；正式 release `NOT_AUTHORIZED`。

## v0.2.0 升級重點（2026.12.19-r2）

- **Activation 強制閘門**：`aes activation validate --mode M1..M4 --goal-card ... --plan ... --host-receipt ... --lanes ... --state ...`；M1–M4 需 ACTIVE ExecPlan + LaneMatrix（M2–M4 2–4 read-only 互斥 lanes 且 distinct worktree/base_commit），M2–M4 另需 GoalCard 與完整 HostCapabilityReceipt；CKRS binding 若提供則全驗。登記後 `round begin`/`effect begin` 才可執行，缺失回 `ACTIVATION_REQUIRED`；同 mission 第二個不同 activation 回 `ACTIVATION_CONFLICT`。
- **Effect mission 隔離**：`effect begin/complete/unknown/reconcile/status` 與 CLI 全部必填 `--mission`。
- **CEE 硬化**：prereg digest 重驗、trial digest 檢查、holdout seal→record→open→evaluate（open/evaluate 重雜湊、未 open 不得 evaluate）、單 writer 鎖 `STUDY_BUSY`、`confidence==1-alpha`、pair strip、非負成本、synthetic demo 的 `claim_scope` 固定 `NOT_PROVEN`。
- **契約硬化**：full profile validation、scope 嚴格正規化、probe token 邊界、manifest `excluded`/結構檢查/symlink 不跟隨、bundle 必要 5 成員/unique/role、CKRS bridge dict/containment、argparse JSON errors exit 2、`aes lanes validate`。
- **未變**：`1+1>2`／品質成本優勢 `NOT_PROVEN`；native Plan E2E `LIMITED`；`host_authenticity_verified=false`；PA-ASES `PRODUCT_HOLD`/J5、CKRS/AES license 不變；正式 release `NOT_AUTHORIZED`。
- **主用升格／結案／移交**：`CLOSEOUT.md`（結案）、`HANDOFF.md`（新 session 續作入口）、`OWNER-AUTHORIZATION-2026-12-19-r2.md`/`AMBP/OWNER-AUTHORIZATION-2026-12-19-r2.md`、`AMBP/OWNER-AUTHORIZATION-2026-12-19-main-promotion.md`。
- 本次升級證據：`evidence/tests/`（pytest 全綠 + raw）、`evidence/e2e/`（v0.2.0 E2E）、`evidence/review/fresh-review-4.md`、`evidence/delivery/`（push readback、clean clone）、`evidence/loop/LOOP-LOG.md`、`docs/LOOP-REPORT.md`；CKRS 研究 run 在 `AES_Workspace/upgrade-2026.12.19-r2/`。
