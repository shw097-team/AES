# HANDOFF — Current: CKRS r6 review-gate repaired candidate (v0.3.0, 2026-12-17)

## Current takeover (read this first)

- Mission: `CKRS-R6-REVIEW-GATE-REPAIR`; candidate plugin **v0.3.0** (`product/c01`)
  aligned from v0.2.2 `4199fbf` via CKRS_AMBP r6 review-gate repair.
- State: **C01–C09 APPLIED, gate READY next C10**; C10 requires external
  fresh/foreign `CKRS_REVIEW_RECEIPT` and exact-set receipts bound to the
  final product tree. `product_acceptance=NOT_RUN`, `g05_g08=NOT_RUN`,
  release `NOT_APPLICABLE`; this product tree does not self-declare PASS.
- Local r6 verification: 15 contract tests + 98 product regression tests
  passed (TEST_ENV_ONLY); formal existence/acceptance remains external.
- Historical v0.2.1 fixes below remain preserved for lineage: the
  installed plugin is self-sufficient after relocation (bundled config, no
  dev-repo paths), and acceptance derives from real host rollout events,
  per-case Oracle exit/raw checks, and a fresh review bound to a sealed
  pre-review behavior set before `CKRS-31-P` is finalized without self-reference.
- Required evidence is same-subject and timestamped after the freeze: clean
  installed Native E2E for three skills; native host-subagent fanout/RLM/
  background/cancel/resume; two-plugin coexistence; real research benchmark;
  paper full-text/versioned-docs/deep synthesis; QMD/mature parser/KB auth/
  Hyperresearch/ARIS reuse. Read the external receipts and their SHA-256
  bindings rather than trusting source presence.
- Same-subject exact-set, fresh reviewer receipt, official Loader
  install/rollback/reinstall and public repo/CI readback belong outside the
  product subject under the workspace convergence evidence.
- Formal promotion remains outside the Maker; never reuse old v0.1.0 or
  pre-freeze receipts as new acceptance.
- Read: `STATUS.md`, `README.md`, `sources/pins.json`,
  `config/ckrs/dependencies.json`, `delivery/ckrs_exact_set.py`,
  `python plugin-dist/ckrs/scripts/ckrs.py capabilities`.

---

# Historical HANDOFF — CKRS-AMBP r2 (superseded)

你接手的是 **已升格主用、已正式匯入、已授權可執行施工** 的 CKRS-AMBP r2。
產品 C01–C10 **尚未執行**；本 Session 沒有做產品實作。

## 0. 一句話

主用 `CKRS_AMBP` r2（私有 bundle `0bf8feec…`；公開投影 `71e293e8…`；subject `57490ce5…`）已 READY；formal root
`私有 formal root` 為 `formal=true／scope OPEN`；下一 READY 是 **C01**。

## 1. 先讀（10 分鐘）

1. `CLOSEOUT.md`（本 Session 做了什麼、升格層級、衛生、殘留）
2. `STATUS.md`、`RESUME.md`、`CONSTRUCTION-GATE.md`
3. `openspec/changes/build-ckrs/proposal.md`、`design.md`、`tasks.md`
4. `openspec/changes/build-ckrs/specs/**/spec.md`（32 REQ）
5. `cases/cases.tsv`、`sources/traceability.tsv`、`sources/intent-map.tsv`
6. `sources/tooling.candidates.tsv`、`sources/pins.json`
7. `sources/CR-register.md`
8. `approvals/OWNER-CONSTRUCTION-AUTHORIZATION-2026.12.14.json`

## 2. 接手前必跑（只讀）

```powershell
cd <workspace>\CKRS_AMBP
openspec validate build-ckrs --strict
python support\verify_ambp.py --source-root ..\source
python support\verify_ambp.py --selftest
python support\construction_entry.py --root .
```

預期：

- `Change 'build-ckrs' is valid`
- `"state": "PASS"`、`"gate": "READY"`
- `negative_cases` 7 項全被拒
- `"next_task": "C01"`、`"formal": true`

任一失敗：先修復／記錄，不要開始 C01。

## 3. 授權與同件

| 項目 | 位置／值 |
|---|---|
| Owner 施工授權 | `approvals/OWNER-CONSTRUCTION-AUTHORIZATION-2026.12.14.json`（C01–C10） |
| delegated approval | `approvals/CKRS-AMBP-2026.12.14-r2.approval.json` |
| snapshot | `snapshots/ckrs-ambp-2026.12.14-r2.snapshot.json` |
| subject | `57490ce5e750dd6eb9e4ffd95ec6cc9db0894f5d22ee8c790fd2d8d79a65d5df` |
| formal root | `..\formal-roots\ckrs-ambp-2026.12.14-r2` |
| product checkout | `..\product\CKRS-c01`（`product/c01`） |
| 公開 head/tag | `35069d1`／`ambp-2026.12.14-r2`（tag commit `f09e143`） |

授權範圍是施工，不是產品驗收或正式發布。G05–G08、license/NOTICE、正式 release 仍另案。

## 4. 下一 READY：C01

### 目標

建 CKRS private plugin walking skeleton：單一 manifest／marketplace、官方 Loader 可安裝、
乾淨 Session 可呼叫三個 namespaced Skills 的入口骨架；不是完整產品。

### 寫域（互斥）

```text
AGENTS.md; README.md; plugin-dist/ckrs/; .agents/plugins/; config/ckrs/
```

### 退出條件

- 真私人成員（manifest／marketplace／plugin-dist）
- `codex plugin` 真 install/list／new session／Skill invocation 讀回
- REQ01/02/03/26 的初次 raw（不是 skeleton 冒充完整產品）
- 不改 `openspec/`、`cases/`、`bundle/`、gate、expected

### 執行入口（唯一合法）

```powershell
# 先確認 C01 READY
python support\construction_entry.py --root .

# 施工（native execute 由 wrapper 檢查 gate/formal/subject 後呼叫）
python support\construction_execute.py `
  --product-root ..\product\CKRS-c01 `
  --registry support\ckrs_registry.py `
  --max-tasks 1
```

`support/ckrs_registry.py` 目前是 fail-closed placeholder：C01–C10 會回
`*_NOT_IMPLEMENTED_IN_REPAIR_MISSION`。新 Mission 必須先在 product checkout 實作 C01，
再把 registry 對應到真 TaskRef。不得把 placeholder FAILED 記成 APPLIED。

## 5. 絕對不要做

- 不要直接 `python -m pa_ases execute` 或 `import`：
  native 不讀 gate、`product_root` 預設指 PA-ASES private、approval-only 也會 formal=true、
  同 digest 會 no-op、import 不驗 DAG。
- 不要因 `bundle/scope_state=OPEN` 或 gate READY 就宣產品 PASS。
- 不要手改 `bundle.json`、`current.json`、`subject`、`cases`、`gate`、digest。
- 不要用 `revise` 改 DAG／HOLD／來源；變更走新 COMPILE。
- 不要把 `evidence/candidate-import`（formal=false）當 activation。
- 不要在 `repo/CKRS` 做產品施工；它是公開投影。
- 不要改 PA-ASES 本體、FAR 原件、plugin cache 或其他 Repo。

## 6. 檔案層級

| 層 | 位置 | 用途 |
|---|---|---|
| 主用 | `CKRS_AMBP/bundle`、`openspec/`、`cases/`、`packs/`、`dag.tsv` | 唯一規格／投影／Bundle |
| 施工授權 | `CKRS_AMBP/construction-gate.json`、`approvals/`、`snapshots/` | gate／approval／subject |
| 施工入口 | `CKRS_AMBP/support/construction_*.py`、`ckrs_registry.py` | wrapper 與 registry 模板 |
| 正式 root | `私有 formal root` | native import 的執行根 |
| 產品 checkout | `私有 product checkout` | C01–C10 寫入目標（worktree） |
| 公開 | `repo/CKRS` → GitHub | redacted 投影 |
| 歷史 | `CKRS_AMBP/私有 AMBP history/r1-2026.12.14` | r1 快照（HOLD） |
| 證據 | `CKRS_AMBP/evidence/`、`私有 work/repair-2026.12.14-r2/audit/` | 讀回與審查 |
| 工作 | `私有 work/repair-2026.12.14-r2/` | audit／tools；不是交付 |

## 7. 失敗／中斷續行

1. 讀 `CLOSEOUT.md` → `RESUME.md`。
2. 跑第 2 節四條；任一失敗先修復。
3. 檢查 `evidence/public-readback.json` 與 GitHub：
   `git -C ..\repo\CKRS log -1`、`git -C ..\repo\CKRS status`。
4. 若 C01 中斷：讀 `formal-roots/.../state/` checkpoint 與 `artifacts/`；
   同一根因最多兩種策略，無進展只封相依工作。
5. 若 formal root／gate／subject 不一致：FAIL-CLOSED，不重送、不手改。

## 8. 開放 CR（不阻 C01）

- CR04 Hyperresearch v0.13.3 隔離 PoC
- CR06 QMD v2.9.0／Docling v2.159.0
- CR07 RAGFlow／既有 RAG read-only endpoint
- CR08 RLM provider（v1.0.0 候選）
- CR09 真背景／長程
- CR10 last30days／ARIS／Context7／Firecrawl（U1 gate）
- CR11 license/NOTICE、CR12 正式發布（發布前提）
- CR13 2,176 原件逐字審計 PARTIAL

## 9. 停止條件

- 無有效授權／formal root／subject 同件 → 停止相依效果。
- digest／exact set／DAG／gate 不一致 → FAIL-CLOSED。
- 同一阻斷三次且無新證據 → 記 `BLOCKED/HOLD` 與精準續行點。
- 不得以 Goal 完成、UI 狀態或 self-check PASS 代替產品驗收。

## r6 review-gate repair (2026-12-17)

- Fresh review receipt automation seam: `delivery/fresh_review_receipt.py` binds real independent reviewer transcript/review-data/host-rollout; Maker never authors them.
- C10 verification is separate from C01–C09 construction readiness; missing `CKRS_REVIEW_RECEIPT` is `HOLD`, not Owner hand-signature work.
- exact-set 64 is local; live-scope receipts only apply to their corresponding capability claims.

## r7 live-scope conditionalization

- `delivery/ckrs_exact_set.py` now distinguishes live-scope receipts: with a
  valid receipt it strictly validates real host/live evidence; without one it
  still runs real local contract smoke and returns
  `EXPLICIT_CAPABILITY_SCOPE_LIMITED`, with no capability PASS or G05-G08 claim.
- `delivery/verify_c10.py` records `scope_limited_cases` and explicitly marks
  capability claims excluded when live-scope receipts are absent.
- r7 AMBP bundle `2026.12.17-ckrs-7` / `b7ba7ee63be5cf403916fef5940fdad97d9ae0ad788cf928a219ec2cbda21523` /
  subject `9df64f4245c3cfb54c3c64e9ecf3bb2938a05248f09677a6666682ae0650175a`; Owner remains sole final authority and is not required
  to hand-sign receipts.
