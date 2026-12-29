# ACTION-REQUIRED · R25（只列真正需要 Owner／獨立身分的事）

日期：2026-12-08（Asia/Taipei）｜Mission：`PA-ASES-NATIVE-CONSTRUCTION`

> Maker 已完成所有不需管理憑證的合法 READY。以下每一項都缺真正的隔離 principal 或真宿主操作，不能由 Maker 自核、代簽或降保護完成。

## R25C 更新（2026-12-09，W0 r3.1.1）

**本節取代下方所有固定 SHA／run／PR 的「操作主體」地位；下方文字保留為歷史理由與證據索引。** 每次實際操作先以 live 讀回確認（本次：main `4652d8d`、**PR #12 open／clean／head `b029f20`**、PR #11 已被取代、main ruleset `28904758` 無 required check、trust-root `fb7c1a6c`）。

| 項目 | 現況 | 真正需要誰 | 成功讀回 |
|---|---|---|---|
| 公開成果同步 | 本機 docs 分支有 3 個已審 commit（R25B×2＋R25C）未推；R25C 推送被風險審查拒絕 | **Owner 明示核准此 payload 公開** | 遠端分支 head 等於本機；PR #8 讀回 |
| PR #12 合併 | open、mergeable=clean、head `b029f20`、tree `5c64625…`、240 檔、0 刪除、0 workflow；main 仍無產品 | 有權管理面（先部署 required check） | main merge commit tree 等於 `5c64625…`；required check 綁 exact subject；ruleset 仍 active |
| `pa-ase/qualified` | 未在 main ruleset；部署件 `delivery/W1-qualified-check-job.yml` 已備 | 有權管理面 | required check 綁 exact subject／merge SHA；負測全拒 |
| 正式 promotion | `promote_apply.py` PR 流程 11/11、`promote_safe.py` 9/9；以 live 驗證器 NO_GO 僅因 required check | 隔離管理面 | GO→PR→merge→main tree 讀回 |
| 新候選 qualification | `candidate-r25c` 已本地就緒（head 以 `git log` 為準；base main、0 刪除、0 workflow、core 79／tools 138 tests、build content 與交付樹相同，見 `CANDIDATE-R25C.json`） | **Owner 核准 push 此新分支**；之後 Maker 可 dispatch | 受保護 run 對 `product-r25c` PASS、J1–J4 true；J5 仍獨立 |
| 65 案＋J5 | docket 65/65、簽署表自檢 12/12；Work advisory 2 PASS 不計 | 獨立裁決者 | 65 列無 FAIL／無 UNRESOLVED；J5 簽署；五維合取 PASS |
| A08 errata | 根因已定位（原 ZIP 自我索引過期）；CR 候選已備 | 原 CR/ADR 權威 | errata＋readmission；manifest 159/159 |
| Chat／Work 宿主 | Codex 已證；Chat 四 PACK＋import PASS；Work 6 tests PASS | Owner 安裝同版外掛並實際使用 | 版本／來源讀回；一次非工程啟動／停止／復原 |

本次 Maker 另完成：r3.1.1 控制包落盤（備份 `_backups\control-r3.1.1-pre-20261209-w0-r311\`）、RESUME 分當前／歷史、ACTIVE-TARGET `trust_root.commit` 以 live 讀回刷新（GRANT-01）、Windows MAX_PATH 匯入修正、`safe_fs.py` 破壞性操作守衛、Executor effect 前耐久 `IN_FLIGHT` intent（重啟轉 `UNKNOWN`，不重送）。另重建 65 案 docket 的證據綁定（13 筆更新、移除自引用、目錄改源碼清冊），新 `docket_check.py` 實跑 **15/15 PASS**；凍結預期、case id、類別與狀態皆未變。證據：`evidence/W0-READBACK-R311.json`、`evidence/R25C-SAFETY-AND-CORE.json`、`evidence/DOCKET-REBIND-R25C.json`、`evidence/DOCKET-CHECK-R25C.json`。

## A. 管理面（A05／Required Check／正式升格）

**為什麼不能由 Maker 做**：**2026-12-09 以 `maker_identity_check.py` 對 live GitHub API 重驗，Maker token `shw097` 仍具 `admin=true`、`maintain=true`（F1 未解）**；契約禁止 Maker 使用管理權限、停保護或自核升格，正式 promotion 必須由真正隔離且被授權的管理 principal 執行。證據：`evidence/MAKER-IDENTITY-R25C.json`。

**明確禁止**

- 不得執行歷史 `promote.py` 或其停保護再 push 路徑。
- 不得暫時停用／降級 ruleset、不得以 Maker 自核 hash、latest run 或 CI SUCCESS 代替精確 subject。
- 不得用 `scope=r25-flat-eol` 這類未要求 product_subject 的薄 scope 冒充完整 product qualification。

**已具備的完整 product-scope 資格（2026-12-09 最新）**

- 候選：`candidate-r25c` @ `b029f20d18d6d8f65c64e2707fff0d928b5de7f8`（tree `5c6462526216c26f365141ed9646101971cc4e98`）
- 受保護 run：`48223365887` attempt 1，verdict **PASS**
- scope：`product-r25c`；`product_subject.required=true`、`ok=true`、`required_checks_ok=true`，226 案無 rejected；trace 291
- JQ：J1/J2/J3/J4 全 true；J5 仍待獨立簽署
- 歷史主體 `3743fc7`／`9cdf10a`／`5a4fa07` 保留，但不再作首選 promotion subject

**建議操作（獨立管理面）**

1. 以真正隔離的管理 principal 登入 `https://github.com/shw097-team/PA-ASES`；不沿用 Maker token。
2. 讀回目前實際 default/ref、main 與 trust-root ruleset、required checks、environment reviewers 與 ancestry；確認 `28907936` 仍 Active、bypass 為空。
3. 以已核准的固定可信程式處理 promotion：只接受 release authority 指定、且已受保護 PASS 的精確 candidate／run／artifact digest／`RESULT-MANIFEST`。**首選主體：`b029f20d18d6d8f65c64e2707fff0d928b5de7f8`／run `48223365887`（scope `product-r25c`，J1–J4 true、J5 pending、tree `5c64625…`）**。歷史主體 `5a4fa07`／`c86e658`／`4765ad1` 保留；`6799fcd` 僅為歷史，不得作為主體。在受保護環境完成 ancestry/序列化/ref 更新，不得由輸入 ref 決定持秘密執行的程式。
4. 部署 `product/delivery/W1-qualified-check-job.yml` 與平台 `pa-ase/qualified` required check；**部署前先套用 `delivery/workflows/qualification-hardening.patch` 並完成 `W1-WORKFLOW-SECURITY-REVIEW-R25C.md` 的負測**（拒絕非 trust-root caller、manifest 的 candidate_sha／scope／run／attempt 交叉核對、scope 格式驗證、有效 concurrency）。required check 必須綁 exact subject/source/merge SHA，並以缺 check、錯來源、錯 SHA、skip/cancel、stale/tamper 負測。
5. 成功讀回：main 新 SHA、`pa-ase/qualified` 的 exact subject/source/結論、ruleset 仍 Active、trust-root 未被改寫、LKG 可回復。
6. 失敗或 Unknown：保留保護與舊 LKG，先 reconcile 再重試；不得為排除失敗而停保護。

## B. A08 errata 與再准入

**現況**：已證實是原始 local.4 封裝內 `b2/manifest.json` 的自我索引過期；READINESS 實際 bytes 與原始 ZIP、root、governance manifest 一致。原 manifest 未被改寫。

**需要**：由原 CR/ADR 的有權批准流程，对以下內容作正式 errata／readmission：

- 原 ZIP member `b2/READINESS.md` 3658／`b305fcff…`
- `b2/manifest.json` 宣告 3595／`b0790608…`
- 受保護 runner 不消費該 `files` 索引項，canonical spec／291／oracle 未受影響
- 不在原 manifest 上重算 hash 冒充閉合

**成功讀回**：新 errata 記錄的 approval id、subject digest、受影響 consumer 清單與結論。**未成立前 A08 維持 HOLD。**

## C. Chat／Work 真宿主功能（W3／S04／B7）

**為什麼不能由 Maker 做**：Chat 與 Work 的真登入、同意、安裝與使用屬 Owner 私人宿主操作；Codex local 不能代替。

**操作**

1. 在 ChatGPT **Chat** 貼上 `product/delivery/chat-work-fixture.md` 的「需求」與「產出要求」，使用 `pa-ases-blueprint-compiler` 0.3.0；回傳四 PACK／bundle zip 或其路徑。
2. 在 **Work** 使用同一 fixture，讓 Native Builder 執行；回傳 `state`／專案路徑。
3. 主控收到後以 `pa_ases import`、`pa_ases status` 驗收；同一份 fixture 才算同件。

**成功讀回**：兩邊的版本、bundle digest、import PASS、實際行為與停止／回復。**未完成前 S04、AC03/04、G03/G06、T-SURFACE、T10 等維持 HOST_REQUIRED。**

## D. JQ 五維獨立裁決（OVE／RCV／IAQA／GACA／EIFS）

**需要**：Maker 以外的獨立簽署者，對同一 trust-root 與同一 subject 完成：

- OVE：同 fixture／模型／oracle／權限下的配對試驗，原定三次、十二指標；不得以 smoke 代替。
- RCV：291 exact set 的逐案裁定與 raw 反查。
- IAQA：架構／實作的獨立審查。
- GACA：隔離管理與 promotion 的治理證據。
- EIFS：raw／digest／manifest／receipt 的獨立可重判。

**合取規則**：任一維 FAIL／MISSING／NOT_MEASURED，整體不得 PRODUCT_QUALIFIED；不得平均、不得事後 N/A。

## E. 65 案逐案裁定

**現況**：R25 已產出 `evidence/CASE-DOCKET-R25.json`／`.md`：65/65 均含**逐字凍結預期**（權威 `acceptance/cases.tsv`）、權威錨點、證據清單（存在性與 SHA256 已驗證）、殘餘缺口與關閉條件。簽署表：`delivery/ADJUDICATION-SIGNOFF-R25.md`。仍全部需 Maker 以外的獨立身分裁決。

**需要**：獨立裁決者依 `evidence/CASE-DOCKET-R25.json`（含凍結預期與證據 digest）、`REMAINING-ADJUDICATION.json` 與 `ADJUDICATION-DOSSIER.json` 逐 ID 核定 exact subject／scope／fixture／oracle／runner／run／attempt／raw／freshness；缺、重複、foreign、skip、tamper、stale 一律 HOLD 受影響責任。

**成功讀回**：新版 adjudication 的逐案 verdict、分母仍 291、無 UNRESOLVED。

## F. Plugin 同版交付（版本已對齊；剩主機內容刷新與 Chat/Work 安裝）

**2026-12-09 live 比對**：Codex host 與 product `plugin-dist` 兩者皆為 compiler **0.3.0**、fde-stack **0.1.0**，版本落差已不存在。LF 正規化後唯一內容差異是 `references/manifest.json` 的 `baseline.revision`：host 仍 `2026.12.05-local.4`，product 為 `2026.12.08-local.5-step0a`；其他內容相同（host 多 `.codex-plugin/plugin.json` 中繼資料）。證據 `evidence/PLUGIN-PARITY-R25C.json`。

**需要 Owner**：

- 在 Codex 重裝／刷新兩個 plugin，取得 local.5 manifest（或確認 marketplace 上的版本內容）。
- 在 Chat／Work 安裝同版並各做一次真使用；這是 S04／B7 剩餘的宿主見證。

**未完成前**：B7 D01/D18 與 BX07 仍 PARTIAL，不宣告同版跨宿主交付完成。

## 目前不得宣告

`PRODUCT_QUALIFIED`、`DELIVERED`、`CLOSED`、tasks 12/12、291/291 或 JQ PASS 均未成立。正式狀態以 `RESUME.md` 與 `CLOSEOUT-R25.md` 為準。





- 部署準備：`delivery/PROMOTE-SAFE-PREP.md` 與 `delivery/tools/promote_safe.py`（9/9 tests PASS）；只做 fail-closed 驗證，不連網、不停保護、不讀憑證。實際 GO 仍須隔離管理面以真實 ruleset/main/check 資料執行。

## 六十五案獨立 Work 技術審查（2026-12-09）
- Review packet：38.6KB；ChatGPT Work（GPT-6.2 Sol 高）逐案審查。
- 結果：2 PASS（CTRL01:BX01、BX02）、0 FAIL、63 HOLD。
- 明細與每案 missing evidence：`delivery/WORK-INDEPENDENT-REVIEW-R25.json`。
- 這是獨立技術意見，不是正式 JQ/authority 簽署；正式 verdict 仍 226/291，不把 2 PASS 逕行加計。


## G. R25 新增可裁決材料（Maker 已完成，僅待獨立裁決）

- `evidence/CASE-DOCKET-R25.json`／`.md`：65 案凍結預期＋證據＋缺口＋關閉條件（65/65 證據齊備）。
- `delivery/ADJUDICATION-SIGNOFF-R25.md`：單一逐案簽署表（PASS/FAIL/HOLD＋依據＋簽署識別）。
- `evidence/BX03-REGRESSION-R25.json`：vN/vN+1 受保護 run 的 trusted/oracle digest 全同、226 案 exact set 相同、0 變更。
- `evidence/BX08-REPAIR-DIFF-R25.json`：注入故障碼、修補內容、T02 attempt 2 APPLIED、完整事件序列。
- `evidence/BX09-SAME-VERSION-R25.json`：同版交付與安裝 134/134 檔逐檔相符、content_digest 相同、LKG 讀回。
- `evidence/AC-TEST-MATRIX-R25.json`：72 測試（71 PASS／1 環境 skip 且有替代覆蓋）、AC→測試對照、critical fail/skip=0。
- `evidence/OWNER-INTERVENTION-R25.json`：實測 3 個 TaskRef run、20 事件、owner interventions = 0。
- `evidence/RELEASE-GATE-R25.json`：FAIL-CLOSED 釋出閘門；目前 `releasable=false`（未解 finding 不得被新 PASS 掩蓋）。

公開 head：`session-2026-12-07-product` @ `5c106fd2e5494a1d4e54d96dd63d8cd725cd2d1b`（PR #8）。


## H. 升格就緒（實跑 promote_safe，NO_GO）與 Slice 審計（2026-12-09）

### 升格目前 NO_GO（`evidence/PROMOTION-READINESS-R25.json`）

以候選 `5a4fa07…`／run `48105580467` 實跑 fail-closed 驗證器，結果 **NO_GO**，原因：

- `CANDIDATE_NOT_ANCESTOR`：main 目前 `4652d8dd7031fcf6ce9c62fa814868107aa91444` **不是**候選的祖先，**無法 fast-forward**；需先決定合併／重建路徑（例如以 main 為基底重放候選變更後重新受保護驗收）。
- `REQUIRED_CHECK_NOT_ENFORCED`／`NOT_SUCCESS`／`SOURCE`／`SUBJECT`：`pa-ase/qualified` 尚未部署或未在 exact subject 上取得成功。

同一驗證器在「ancestor=true＋required check success/trusted/同 subject」的完整記錄下回 **GO**，證明工具本身可用。

### Slice 退出審計（`evidence/SLICE-EXIT-AUDIT-R25.json`）

- 鏈上完成（exit 全 ACCEPTED 且上游完成）：**S01、S02、S03、S06、S09**。
- exit 已 ACCEPTED 但上游被 S05 阻擋：**S07、S08、S10、S11**。
- 自身 exit 未成立：**S04（AC03/AC04）、S05（AC07）、S12（BX03/BX07）**。
- 結論：main 的 tasks.md 9/12 **無退出證據支撐**；工作副本 0/12 為正確現況（F-R20-07 維持 OPEN）。


### 更新（2026-12-09 06:40）：分叉已解，僅剩 required check

- 已建立 **mainline-aligned 候選** `3743fc746123deb536827c1307eb228a85b9d02b`（branch `candidate-r25-mainline`）：樹與 `5a4fa07` **完全相同**（tree `a19c543…`），但父提交為 main `4652d8d`。
- 受保護 run `48127261693`（scope `product-r25-mainline`）**PASS**：226 案、trace 291、product_subject required/ok/required_checks_ok 全 true、J1–J4 true。證據 `evidence/QUALIFICATION-R25-MAINLINE.json`。
- `promote_safe` 以新候選重跑：**ancestor=true、fast-forward 可行**；NO_GO 僅剩 `REQUIRED_CHECK_NOT_ENFORCED/NOT_SUCCESS/SOURCE/SUBJECT`。加上 required check 後即 **GO**（`evidence/PROMOTION-READINESS-R25.json`）。
- 根因：候選歷史根 `78f34ea` 與 main 根 `552040e` 不同（無共同祖先），故原本無法 fast-forward；以「同樹重掛父提交」解決，未改任何產品內容。


### 更新（2026-12-09 10:00）：main 由 PR 規則保護，promotion 必須走 PR 合併

實地讀回 `GET /repos/shw097-team/PA-ASES/rulesets/28904758`：

- 規則：`deletion`、`non_fast_forward`、**`pull_request`**（必要核准 0；允許 merge／squash／rebase）
- `bypass_actors: []`、`enforcement: active`、**沒有** `required_status_checks` 規則
- 舊式 branch protection API 回 404（以 ruleset 為準）

因此：

1. **直接 PATCH `refs/heads/main` 會被拒**；必須從候選分支開 PR 再合併。
2. 執行器已改為 PR 流程：`promote_apply.py`（11/11 測試）——verify GO → live main 相符 → ruleset active／無 bypass／含 PR 規則 → fast-forward → PR head 等於候選 → `merge_method=merge` → 讀回 main 等於 merge commit 且 **tree 等於合格樹**。
3. `pa-ase/qualified` 目前**不在** ruleset 中；若要成為 required check，需管理面新增規則（此為治理決定，非 Maker 可代）。
4. 證據：`evidence/MAIN-RULESET-R25.json`、`evidence/PROMOTE-APPLY-R25.json`、`evidence/PROMOTION-READINESS-R25.json`。


### 更新（2026-12-09 10:20）：升格 PR 已開立（未合併）

- **PR #10**：`candidate-r25-mainline` → `main`，https://github.com/shw097-team/PA-ASES/pull/10
- 讀回：open、`mergeable=true`、`mergeable_state=clean`、1 commit、+16,256/−57、195 files、候選 SHA 上 0 check runs
- 內容：合格樹 `a19c543…`（同 `5a4fa07`）；合併後 main 會由「僅資格骨架」變成含完整產品
- 未合併：交有權管理面審核與合併；`promote_apply.py` 可在隔離面執行同一流程並驗證 tree
- 證據：`evidence/PROMOTION-PR-R25.json`


### 更新（2026-12-09 11:55）：改以 PR #11 交付（PR #10 已關閉）

- **PR #11**：`delivery-mainline`（`9cdf10a0ad7705671bf6417bafaf0e89b22a71e2`）→ `main`，受保護 run `48135657381`（scope `product-r25-delivery`）**PASS**：226 案、trace 291、product_subject 全 true、J1–J4 true。
- 與 main 的差異：192 檔、+16,254／−15、**0 刪除**、**未改任何 workflow**、`receipt-unpacked` 保留；唯一修改是 `tasks.md`（把無證據的 9/12 改為有依據的 0/12＋退出審計）。
- 原 PR #10（精確合格樹）已關閉：它會改兩個 workflow 各一行空白並刪除 `receipt-unpacked/protected-receipt.json`，屬不必要風險。
- 證據：`evidence/QUALIFICATION-R25-DELIVERY.json`、`evidence/DELIVERY-PR-R25.json`、`evidence/PR10-MERGE-IMPACT-R25.json`。


## I. R25B（2026-12-09）— T22 release gate 已可執行，等簽署

- 已交付：`product/delivery/tools/release_gate.py`（22 負測）、`verify_all` optional release 檢查與 `--product/--evidence`。
- 現況實跑：subject `9cdf10a` → REFUSE 41 reasons；聚合 gate 帶 release 時整體 FAIL（正確）。
- F-R25B-01：先前 verify_all 以 R24 `M\product` 為 product，PASS 5/5 不代表 R25 交付主體；已修正並重跑。
- 需要：具權限的獨立裁決者依 `evidence/ADJUDICATION-SIGNOFF-R25.md` 逐 gate 簽署（verdict 必須 `PASS`、signer 在 allowlist、subject 等於受測 commit、時效 ≤72h、evidence 指到實際檔案與 sha256）。
- 簽署後以同一工具重跑；只有 ADMIT 才能進 PRODUCT_QUALIFIED 路徑。
- 簽署表格：`evidence/ADJUDICATION-GATES-TEMPLATE-R25B.json` 已備好 35 列，填入 verdict/signer/signed_at 後即可餵 `release_gate.py`。
