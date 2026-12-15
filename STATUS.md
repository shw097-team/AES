# STATUS — Current: CKRS-CAPABILITY-CONVERGENCE (2026-12-15)

| Layer | Status | Evidence |
|---|---|---|
| Candidate | `PRIVATE CANDIDATE / verified local` | v0.2.0 convergence candidate on `product/c01`; formal release NOT_AUTHORIZED |
| Required RLM | `VERIFIED VIA NATIVE RECEIPT` | host-model recursive subagent receipt validates corpus/parent-child trace/locators/token usage; default still fail-closed; deterministic helper unqualified |
| Required mature reuse | `VERIFIED LOCALLY` | pinned QMD v2.9.0 real semantic/exact/rerank/ACL/update; mature PDF/OOXML/Windows OCR equivalent; HMAC bearer server-ACL KB; Hyperresearch v0.13.3 scoped install/vault/resume; ARIS selected prompt methods; public U1 specialist renew verified |
| Native first-layer E2E | `PASS IN CLEAN ISOLATED HOME` | official `codex exec --approve-for-me`, workspace-contained CODEX_HOME, all three installed CKRS Skills executed with command traces + real token usage |
| Native subagents/background | `PASS VIA HOST RECEIPTS` | three real native split shapes, real cancel, host session interruption/STALE_OR_DEAD/reconcile/resume without resend |
| Evidence/RCA hardening | `VERIFIED` | prefilled conclusion/experiment rejected; persisted challenge query receipts; raw stdout-derived experiment; RCA isolated differential tests pass |
| Exact-set 64 | `TEST_ENV_ONLY PASS 64/64` | receipt-bound same-subject final verification; old v0.1.0 receipt remains historical only |
| Main private install / LKG | `v0.2.0 installed/enabled; v0.1.0 LKG retained` | official Loader install/list/readback + rollback/reinstall evidence; local data preserved |
| Formal release | `NOT_AUTHORIZED` | outside Maker authority |

Current handoff and evidence are in `HANDOFF.md`, `RESUME.md`, `CLOSEOUT.md`;
installed capability status is readable with
`python plugin-dist/ckrs/scripts/ckrs.py capabilities`.

---

# Historical STATUS — CKRS-AMBP r2 / C01–C10 (2026-12-15 earlier)

更新：2026-12-14（Asia/Taipei）｜Mission：`CKRS-AMBP-REPAIR`

## 判定

| 層 | 狀態 | 說明 |
|---|---|---|
| 本次 Mission | `REPAIR_COMPLETE` | A–F 的檢查、修補、重編、正式匯入與交付讀回 |
| 主用＋可執行施工 | `READY` | 新 Bundle、正式 root、C01 READY；見 `CONSTRUCTION-GATE.md` |
| CKRS 產品 | `PRIVATE_CANDIDATE` | C01–C10 尚未執行 |
| G05–G08 | `NOT_RUN` | 不得宣產品驗收或正式發布 |
| 正式產品發布 | `NOT_APPLICABLE` | CR11/CR12 仍待有權者 |

> 本 Repo 是公開投影：Bundle `2026.12.14-ckrs-2-public`／`71e293e8…`；
> 私有主用是 `2026.12.14-ckrs-2`／`0bf8feec…`。同 subject，不同 digest。

## 本輪實際完成

| 工作 | 證據 |
|---|---|
| A 基線實跑 | OpenSpec strict valid、`9d746a…` 自檢 PASS、正式／候選狀態辨識 |
| B 三工作面反查 | `私有 work/repair-2026.12.14-r2/audit/B1-intent.md`、`B2-toolchain.md`、`B3-destructive.md` |
| C 最小修補 | 閘門三層化、DAG 寫域互斥、12 條弱覆蓋 THEN 補強、工具 registry/pins、來源反向映射 |
| D 原生重編 | `2026.12.14-ckrs-2`；digest `0bf8feec…8822069`；self-check＋7 負測 PASS |
| E 正式匯入 | 新 formal root；`formal=true`、`scope OPEN`、C01 READY；approval+snapshot 同件 |
| F 升格與交付 | 主用入口、公開投影與遠端讀回（見 `evidence/public-readback.json`） |

## 與 r1 的差異

| 項目 | r1 | r2 |
|---|---|---|
| Bundle | `9d746a44…` | `0bf8feec…` |
| target_ref | delivery branch 字串 | 冷凍主體 SHA-256 `57490ce5…` |
| 閘門 | HOLD／Markdown 勸阻 | READY／JSON＋wrapper 機器檢查 |
| DAG 非祖先寫域重疊 | 4 組 | 0 |
| 自檢 | 固定數量／digest | digest＋語義＋gate/formal＋7 負測 |
| 來源 | N1–N5 摘要標 explicit | 原話節錄＋G02/G03＋反向映射 |

## 未完成（刻意）

| 項目 | 狀態 |
|---|---|
| CKRS 產品 C01–C10 | NOT_RUN |
| G05 研究品質、G06 安全共存、G07 私人交付 | NOT_RUN |
| G08 正式發布 | NOT_APPLICABLE |
| 外部 specialist | UNVERIFIED／NOT_INSTALLED（逐項見 `sources/tooling.candidates.tsv`） |

## 升格層級稽核（2026-12-14 結案複核）

| 項目 | 層級 | 判定 |
|---|---|---|
| r2 OpenSpec／tasks／cases／DAG | 主用 `CKRS_AMBP` | 已升格 |
| r2 Bundle／subject／formal root | 主用＋正式 root | 已升格、formal=true |
| approval／snapshot／Owner 施工授權 | 主用 `approvals/`、`snapshots/` | 已升格 |
| gate／VERSION／README／BOOTSTRAP／RESUME | 主用 r2 READY | 已升格 |
| verifier／wrapper／registry 模板／tooling registry | 主用 `support/`、`sources/` | 已升格 |
| 公開投影 | `repo/CKRS`＋GitHub | 已上推、已讀回 |
| r1 完整快照 | `私有 AMBP history/r1-2026.12.14` | 歷史層（正確） |
| r1 candidate import（formal=false） | `evidence/candidate-import` | 證據層（非 activation，已加 README） |
| `work/candidate`、`public`、`bundle-ckrs-2`、`public-bundle` | 已刪除 | 與主用同 digest，可重建 |
| C01–C10 產品 | NOT_RUN | 未施工，不是漏升格 |

## 工程衛生（2026-12-14）

- 刪除 `私有 work/repair-2026.12.14-r2/candidate`、`public/`、`public-bundle/`、`bundle-ckrs-2/`：
  與主用／公開相同 digest 的重複副本，避免第二主用。
- 刪除 `audit/sandbox/`（B3 可重建實驗副本）、`askpass.cmd`（短生命週期 helper）、
  `__pycache__`、`_tmp*`。
- 保留 `audit/B1–B3`、`tools/`；`私有 work/repair-2026.12.14-r2` 約 219 KB。
- 新增 `.gitattributes` `* -text`，確保公開 checkout 不做 CRLF 轉換、bundle digest 可重現。
- `evidence/candidate-import/README.md` 與 `私有 AMBP history/r1-2026.12.14/README.md` 標明非主用。

## 結案文件

- `CLOSEOUT.md`：升格、驗證、衛生、安全、殘留、回復點。
- `HANDOFF.md`：新 Session 的接手步驟、C01 入口、禁止事項、停止條件。
