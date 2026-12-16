# CLOSEOUT — Current: CKRS-FINAL-CLOSURE (2026-12-16)

| Item | Value |
|---|---|
| Mission | `CKRS-FINAL-CLOSURE` |
| Candidate | CKRS plugin `v0.2.1` final-closure candidate (not formally released) |
| Outcome | **PRIVATE CANDIDATE TREE — acceptance is receipt-bound outside this subject; formal release NOT_AUTHORIZED** |
| A takeover & RED | Contract/harness included in this tree; raw evidence is subject-bound externally |
| B mature reuse | Implementations/wiring included; exact local acceptance verdict lives in bound receipts |
| C native real research/RCA | Native execution evidence must be post-freeze host-session receipts; none is asserted by this file |
| D same-subject 64 | Not self-declared here; read the external exact-set receipt + independent review bound to the product tree digest |
| E private/public | Official Loader install/rollback and public delivery readback are recorded externally after verification |
| Formal release | `NOT_AUTHORIZED` |
| v0.2.1 delta | plugin-root self-sufficiency, native host branch, rollout/exit/review integrity; verdicts remain external receipts |

This frozen product tree deliberately does not embed mutable pass/fail claims.
The authoritative evidence and boundaries are the external same-subject
receipts together with `HANDOFF.md` and `STATUS.md`. Formal release authority
remains outside the Maker.

---

# Historical CLOSEOUT — CKRS-AMBP-REPAIR（2026.12.14-r2，superseded）

| 項目 | 值 |
|---|---|
| Mission | `CKRS-AMBP-REPAIR` |
| 狀態 | `REPAIR_COMPLETE`／`PRIVATE_CANDIDATE` |
| 施工閘門 | `READY`／`execute_allowed=true`／next `C01` |
| 產品 | `NOT_RUN`（C01–C10 未執行） |
| 正式發布 | `NOT_APPLICABLE`（G05–G08 NOT_RUN；CR11/12） |
| 結案時間 | 2026-12-14（Asia/Taipei） |
| 主用入口 | `../ACTIVE-CKRS-AMBP.json` → `../CKRS_AMBP` |

## 1. Owner 授權（本輪逐字）

1. EP §1 所載預授權：「用戶預授權，對於進行『檢測、檢查、修補』後產出的修補升級新版定案，直接升格/授權/宣達為『主用 + 可執行施工』。」
2. 本輪明示：「用戶授權，把修補新版升格為主用+授權可執行施工。」

授權記錄：

- `approvals/OWNER-CONSTRUCTION-AUTHORIZATION-2026.12.14.json`（Owner 明示；C01–C10）
- `approvals/CKRS-AMBP-2026.12.14-r2.approval.json`（delegated approval；subject 同件）
- `snapshots/ckrs-ambp-2026.12.14-r2.snapshot.json`（r1 base）

限制：不改 PA-ASES 本體、不擴張未准外送／付費／其他 Repo／U1、不改 oracle、未跑不得宣產品 PASS。
本輪**未執行 C01–C10**；授權與入口已備妥，交由新 Session 續行。

## 2. 最終身分（同件）

| 層 | 值 |
|---|---|
| AMBP | `2026.12.14-r2` |
| Bundle | 公開 `2026.12.14-ckrs-2-public`／`71e293e8…`；私有 `2026.12.14-ckrs-2`／`0bf8feec…` |
| content_digest | `55cde6e5bea15825c4c2dd80abb562e164675abbebaf50f6363be84104cf809b` |
| subject / target_ref | `57490ce5e750dd6eb9e4ffd95ec6cc9db0894f5d22ee8c790fd2d8d79a65d5df` |
| base_ref | `9d746a446440a6bf35c4557212d385ecc72d9fab7bb7849b0734598b89d3589a`（r1） |
| formal root | `私有 formal root`（`formal=true`、`scope OPEN`） |
| product checkout | `私有 product checkout`（`product/c01`，`f5299d7`／tree `ffb2e5f`） |
| 公開 head | `35069d1bafd7640972b577044f5dab07ac5ff481`／tree `63b1d27…` |
| 公開 tag | `ambp-2026.12.14-r2`（annotated `92e7bfeb…`；tag commit `f09e143`） |
| 公開 content | `58bfd886eeff52ab19d73a08ff39292b29534706`／tree `6e339733…` |
| 公開 Bundle | `71e293e821c5b1a09d7d0362bbf673f7f98f1e5746ffa852472f6ccb9a7f9a6c`（去敏投影） |

## 3. 升格層級稽核（本次要求）

| 項目 | 原本層 | 現在層 | 判定 |
|---|---|---|---|
| r2 OpenSpec／tasks／cases／DAG | 候選 | **主用** `CKRS_AMBP` | 已升格 |
| r2 Bundle／subject | 候選 | **主用**＋formal root | 已升格＋正式匯入 |
| delegated approval／snapshot | 候選 | **主用** `approvals/`、`snapshots/` | 已升格 |
| Owner 施工授權 | 本輪新增 | **主用** `approvals/OWNER-…json` | 已記錄 |
| Gate／VERSION／STATUS／README／BOOTSTRAP／RESUME | r1 HOLD | **主用** r2 READY | 已升格 |
| verifier／wrapper／registry 模板 | 工作稿 | **主用** `support/` | 已升格 |
| tooling registry／pins／intent map／source registry | 工作稿 | **主用** `sources/` | 已升格 |
| r1 完整 snapshot | 主用 | **歷史** `私有 AMBP history/r1-2026.12.14` | 正確降級 |
| r1 candidate import（formal=false） | 主用證據 | **證據** `evidence/candidate-import`（已加 README 標示） | 正確留證據，不是 activation |
| public projection | 工作 staging | **公開主線** `repo/CKRS`＋GitHub | 已上推 |
| `work/candidate`、`work/public`、`bundle-ckrs-2`、`public-bundle` | 工作副本 | **刪除** | 與主用同 digest，可重建；避免第二主用 |
| B3 sandbox | 工作副本 | **刪除** | 可重建；結論留在 B3 報告 |
| `askpass.cmd` | 臨時憑證 helper | **刪除** | 短生命週期，含敏感性 |
| C01–C10 產品 | 未開始 | **未開始** | 不是漏升格；依 EP 不提前施工 |

結論：沒有「已過審卻被錯放候選／可棄層」的項目。唯一刻意留在非主用的是**產品本身未施工**與**formal=false 的 r1 歷史證據**。

## 4. 實際驗證

```text
openspec validate build-ckrs --strict       -> valid
preflight                                   -> STRUCTURAL_PASS_ONLY 32/10/64/18
pa_ases compile                             -> 2026.12.14-ckrs-2 (6 files)
pa_ases bundle-info                         -> 0bf8feec…8822069
formal_import (approval + snapshot)         -> formal=true / scope OPEN
verify_ambp.py                              -> PASS（digest＋語義＋gate＋subject）
verify_ambp.py --selftest                   -> 7/7 negative cases rejected
construction_entry.py                       -> C01 READY
git archive HEAD → verify --public          -> PASS（LF／digest 可重現）
GitHub readback                             -> main 35069d1 / tag ambp-2026.12.14-r2
```

## 5. 本輪修補摘要

- 閘門三層化：施工就緒／切片就緒／產品驗收與發布；C01 不再等 G05–G08。
- `target_ref` 改冷凍主體 SHA-256；approval/snapshot 同件；正式 root 非舊 candidate。
- DAG 四組非祖先寫域重疊 → 0；tasks/dag/sources 三方一致。
- 12 條弱覆蓋 scenario 補 U1/U2/ledger/budget/loader 可驗條件；仍 32 REQ／64 case。
- 自檢加 spec/case、trace、DAG、gate、subject、MANIFEST、PACK 語義與 7 負測。
- N1–N5 改原話節錄；新增 G02/G03；來源 registry 與反向映射。
- 40 項工具 registry＋pins；CR 分施工前提／切片前提／發布前提／歷史。
- native `execute/import` 缺陷以 wrapper 包住，不改 PA-ASES 本體。

## 6. 工程衛生（本輪）

| 動作 | 對象 | 理由 |
|---|---|---|
| 保留 | `私有 work/repair-2026.12.14-r2/audit/B1–B3` | 審查證據 |
| 保留 | `私有 work/repair-2026.12.14-r2/tools/` | 可重建腳本，非 Runtime |
| 刪除 | `work/.../candidate` | 與主用同 digest 的重複主用 |
| 刪除 | `work/.../public`、`public-bundle` | 與 `repo/CKRS`／bundle 同 bytes |
| 刪除 | `work/.../bundle-ckrs-2` | 與主用 bundle 同 digest |
| 刪除 | `work/.../audit/sandbox` | B3 可重建實驗副本 |
| 刪除 | `askpass.cmd` | 短生命週期憑證 helper |
| 刪除 | `__pycache__`、`_tmp*` | bytecode／暫存 |
| 新增 | `.gitattributes` `* -text` | 防止 CRLF 轉換破壞 bundle digest |
| 新增 | `evidence/candidate-import/README.md`、`私有 AMBP history/r1-2026.12.14/README.md` | 防止層級誤讀 |

清理後 `私有 work/repair-2026.12.14-r2` 約 219 KB（僅 audit、tools、README）。

## 7. 安全與公開邊界

- GitHub token 只存在短生命週期環境變數；不進 argv、URL、log、Git config 或工件。
- 公開樹掃描：0 token、0 私鑰、0 絕對本機路徑、0 `PA-ASES private` 路徑。
- 公開投影移除 §8.7 逐字 Owner prompt 與附錄 A–D；N1–N5 改摘要。
- 公開與私有同 subject，但 Bundle digest 不同；不得互換或冒用。
- 公開 Repo 不持有正式 formal root；施工授權在私有 AMBP。

## 8. 殘留風險與未完成

| 項目 | 狀態 |
|---|---|
| C01–C10 產品施工 | NOT_RUN |
| G05 研究品質／G06 安全共存／G07 私人交付 | NOT_RUN |
| G08 正式產品發布 | NOT_APPLICABLE；CR11 license/NOTICE、CR12 權面 |
| CR04 Hyperresearch／CR06 QMD/Docling／CR07 RAGFlow／CR08 RLM／CR09 背景／CR10 specialists | 切片前提，未安裝／未驗 |
| 2,176 原件逐字審計 | CR13 PARTIAL |
| native PA-ASES execute/import 缺陷 | 已知；由 wrapper 規避，未改本體 |

## 9. 回復點

- r1 完整快照：`私有 AMBP history/r1-2026.12.14`（bundle `9d746a…`）
- r1 公開 tag：`ambp-2026.12.14-r1`（保留）
- r2 私有 bundle：`bundle/`（`0bf8feec…`）
- r2 formal root：`私有 formal root`
- r2 公開 tag：`ambp-2026.12.14-r2`（tag commit `f09e143`）
- 公開 head：`35069d1`（receipt commit 可再追加，tag 不動）

## 10. 判定

本 Session 完成「檢查修補、核證、採納、正式匯入、升格主用、上推宣達、工程衛生、結案移交」。
CKRS 產品本身仍未施工；不得宣產品完工、G05–G08 PASS 或正式發布。
下一 READY：**C01**，見 `HANDOFF.md`。
