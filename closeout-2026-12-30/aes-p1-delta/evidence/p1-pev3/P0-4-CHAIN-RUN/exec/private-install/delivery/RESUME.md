# RESUME · PA-ASES-NATIVE-CONSTRUCTION（當前狀態）

更新：2026-12-09（Asia/Taipei）｜控制包：**r3.1.2**（Closure & Authority）｜Native Goal：**active（本 thread）**

> 本段只放可操作現況。R20–R25B 歷史已移至檔尾「歷史原文」，僅作 lineage；衝突時以更晚 live 讀回與正式 consumer 為準。不把任何固定 SHA／run／PR 當授權或路由條件。

## 1. 權威位置（本次 live 快照見控制包 §9）

| 項目 | 值 |
|---|---|
| `R` | `C:\Projects\Agent_Workspace\PA-ASES_Workspace` |
| `M` | `R\_construction\PA-ASES-NATIVE-CONSTRUCTION` |
| AMBP active | `2026.12.08-local.5-step0a`（spec `7e647814…`；27／156／291／291／12；manifest 158／158） |
| main | `4652d8d`（僅資格骨架，無產品；tree `8feaa7c9…`） |
| trust-root | `fb7c1a6c…`（ruleset `28907936` active） |
| main ruleset | `28904758` active：deletion／non_fast_forward／pull_request；無 required check、bypass 空 |
| 升格 PR | **#12** open／mergeable=clean／head `b029f20`／base `4652d8d`；未合併。舊 #11（head `9cdf10a`）已被取代，保留歷史 |
| 合格主體 | **`b029f20`**（`candidate-r25c`、tree `5c64625…`、run `48223365887` PASS、scope `product-r25c`）；歷史 `3743fc7`／`9cdf10a` 保留 |
| 交付候選 | `candidate-r25c`（240 檔、0 刪除、0 workflow 變更；226 案、291 trace、J1–J4 true） |
| 私人安裝 | `R\PA-ASES_PRIVATE`（0.1.0、135 檔、readback 全 true） |
| 公開證據分支 | `session-2026-12-07-product`（遠端 `1f46ad4`；Standing Grant 後續 checkpoint 續推） |

## 2. 正式判定

**226/291、JQ 五維 NOT_PASS（J1–J4 true、J5 待獨立簽署）、tasks 0/12、`PARTIAL_HOLD`、deliverable=false。** 不宣告 PRODUCT_QUALIFIED／DELIVERED／CLOSED。

## 3. 授權與資源

- Owner 2026-12-09 提交並採用 `PA-ASES_新SESSION_啟動薄PROMPT_r3.1.2-UNIFIED.3`，構成同 Mission 的 **Standing Grant**：授權施工、研究、修補、測試、備份/回復、commit、合法分支 push、main 審核 PR、受保護 qualification dispatch、Artifact 下載/驗證、Plugin 安裝/刷新、Computer Use、原生多子代理及控制包限域修補；不逐 commit/run/PR/切片再批准。
- 取消固定 Token、工程預算、活動子代理數與運行時間上限；不新增付費；同根因最多 2 種策略與成品 bounded budget 保留。
- Maker 憑證僅 `R\PA-ASES Maker (restricted)_API.txt`；管理憑證 `API KEY\GITHUB-REPO_SHW097-4.txt` 只可由真正隔離管理面使用。Maker live 仍 admin=true（隔離未成立），預授權不等技術隔離。
- Standing Grant 記錄：`R\PA-ASES_AMBP\GRANT-STANDING-R3.1.2.json`（sha256 `14389ed6…`）。

## 4. 工作面狀態

| 面 | 狀態 | 現況與證據 | 下一個安全動作 |
|---|---|---|---|
| W0 接續／停點 | **DONE（本 Session）** | r3.1.2 控制包落盤（45,290 bytes／`07ba07f4…`）；備份 `_backups\control-r3.1.2-pre-20261209\`；Standing Grant 落 `GRANT-STANDING-R3.1.2.json` 並掛入 ACTIVE-TARGET；Native Permission 實測（sandbox/network/CUA） | 每次接管重做 live 讀回；已有效部分不重做 |
| W1 信任治理 | **PREPARABLE＋HOLD_EXTERNAL** | `promote_safe.py`（9/9）、`promote_apply.py`（PR 流程 11/11）、`release_gate.py`（22 負測）、`pa-ase/qualified` 部署件、正負校準；R25C 新增 `W1-ISOLATION-READINESS-R25C.md`、兩份 ruleset 回復快照、`W1-WORKFLOW-SECURITY-REVIEW-R25C.md`＋`qualification-hardening.patch`（修 HIGH：非 trust-root caller、manifest 交叉核對、scope 驗證、concurrency；套用後 YAML 9/9 checks PASS）、`A08-ERRATA-MEMBER-CANDIDATE.json`（member 內容與 consumer 分析已備，未套用），並以 `maker_identity_check.py` live 重驗 **Maker `shw097` 仍 admin=true／maintain=true（未隔離）** | 由 Owner／有權面建立非 admin Maker 與獨立 promotion principal；A08 待原 CR 批准；Maker 不自授 |
| W2 真產品 | **READY（僅真缺陷）** | 受保護 run 226 案 0 rejected；`bundle.py`／`execution.py`／`tasks.py` 已按 TaskRef／strict import／durable effect 施工；MAX_PATH、破壞性操作守衛、IN_FLIGHT intent、chain exit code 已修；**T22/G8 release gate 已接入 `promote_safe`／`promote_apply`／`verify_all --require-release`（missing/REFUSE/subject mismatch 皆拒；tools 143 tests 0 fail）**；loopback 與安裝版 E2E PASS | 正式 caller 必須帶 gate；任何新 observed 漂移補真核心與負測 |
| W3 真宿主 | **Codex＋Chat＋Work 均已有真實完成；同件檔案閉包待補** | Codex 0.3.0／0.1.0；Chat 兩 plugin 實體讀回（`Plugin_b3dea8e0…` 0.3.0、`Plugin_650313b6…` 0.1.0）；**Work web 模式真跑 `fde-execute` 任務：state=COMPLETE、8 tests passed、8 執行緒同 URL 只一筆**（`W3-WORK-NATIVE-BUILD-R3.1.2.json`） | Work 檔案下載／digest 未取得；Work 未消費已匯入 bundle（直接實作），需補同件 bundle→builder 閉包；cloud plugin manifest hash 未揭露 |
| W4 OVE／證據 | **MEASURED＋HOLD_EXTERNAL 裁決** | OVE 9 runs×12 metrics 已量；docket 15/15、226+65 exact partition、凍結預期逐字；**b029f20 的 Sigstore attestation 已由 `gh attestation verify` 密碼學驗證 PASS**（signer `qualification.yml@trust-root`、signer digest `fb7c1a6c…`、run `48223365887`、Rekor timestamp）；JQ 五維合取仍 NOT_PASS | 獨立裁決者逐案簽署＋J5；不把 Maker 端驗證或 Work advisory 當 JQ |
| W5 自舉／交付 | **QUALIFIED_SUBJECT＋HOLD_EXTERNAL 合併** | vN `c86e658` → vN+1 `5a4fa07`（bundle-info）；B6 兩次 rebuild 相同；R25C 對修改後樹兩次 build（177 檔）、兩次安裝 readback、LKG、rollback 全 true；**`candidate-r25c` @ `b029f20`（tree `5c64625`）受保護 run `48223365887` PASS：226 案、291 trace、required checks 全 true、J1–J4 true、J5 pending、240 檔、0 刪除、0 workflow**；PR #12 open／clean；BX 8 PROVEN＋BX03 PROVEN_MACHINE＋BX07 PARTIAL | 65 案／J5、required check 部署與強制、隔離合併 PR #12、A08 errata、Chat/Work 見證 |

## 5. 待辦（依狀態排序）

1. **HOLD_EXTERNAL（Owner 核准）**：公開證據分支有 3 個已審 commit（R25B×2＋R25C）待推；R25C 推送被風險審查拒絕，需 Owner 明示核准此 payload 再推並遠端讀回。r3.1.1、RESUME 當前段、W0 快照已放入本機公開投影。
2. **READY**：以 `verify_all --product <R25 工作樹> --evidence M\evidence` 重跑並留證；確認 release gate 仍 fail-closed。
3. **PREPARABLE**：W1 隔離 principal 分離實測腳本、required check 部署件與回復點；W4 裁決包與 gate 模板維持可簽狀態。
4. **HOLD_EXTERNAL**：PR #11 合併（有權管理面）；`pa-ase/qualified` required check；正式 promotion；65 案＋J5 獨立裁決；A08 errata 批准；Chat/Work 外掛安裝與 Owner 使用見證。

## 6. 驗證指令

```powershell
python M\worktrees\r25-2026-12-08\product\delivery\tools\verify_all.py --base M --product <product> --evidence M\evidence
python -m pytest <product>\tests -q
python <product>\delivery\tools\pin_gate.py --pins ... --provenance ... --host-parity ...
python <product>\delivery\tools\release_gate.py --subject <commit> ...
```

## 7. 禁制

- 不得停用／降級 ruleset、force-push、使用歷史 `promote.py` 停保護路徑、以 Maker 自核或 latest run 代替獨立裁決。
- 不得把管理 PAT、子代理或兩個 PAT 當隔離；秘密不得進模型／命令列／URL／log／Git／artifact。
- PowerShell `$HOME` 唯讀，不可作自訂變數；刪除／搬移前先驗絕對路徑前綴。
- worktree 的 `.git` 是檔案；複製用 `/XF .git`。
- 不得為對齊歷史 SHA 回退成果；UNKNOWN 先對帳再重試。

## 8. 停點

目前只差真正外部條件：Owner 公開推送核准、有權管理面（升格／required check）、獨立裁決（65 案＋J5）、Owner 宿主操作（Chat/Work）、原 CR 批准（A08）。其餘 READY／PREPARABLE 持續執行；不以單一 HOLD 宣告全域停工。

---

## 歷史原文（R20–R25B，僅追溯）

# RESUME 歷史 · 自 R20 起（原文保留）

| 欄位 | 值 |
|---|---|
| 正式 verdict | **226/291**，run `47958454241`，228 checks（=226+2） |
| trust-root | `fb7c1a6c18c3cd5935067404e375d32cc0eecdbd` |
| 產品候選 | `79850e1`（flat-v33） |
| tasks.md | **0/12**（main 的 9/12 未具退出證據） |
| JQ | 五維合取 **NOT_PASS** |
| 剩餘 | 65（AGG 2 / EVID 12 / EXCL 2 / ELSEWHERE 20 / HOST 6 / HUMAN 15 / PARTIAL 8） |
| 本輪新證據 | GUARD-R20、BINDINGS-R20（PARTIAL 30/31）、CALIBRATION-R20-LOCAL、SLICE-EXIT-AUDIT、STATUS-DRIFT-R20(-POST)、CODEX-HOST-INSTALL |
| 升格 | **BLOCKED**：ruleset 無 bypass，Maker 不得停用；見 delivery/ACTION-REQUIRED-promotion.md |

## 下一步（依序）
1. Owner 一次 artifact 下載/公開上傳 → bindings 31/31。
2. Owner 獨立管理面升格（若需新候選）；主控只做 dispatch/guard/bindings/status。
3. main tasks.md 與工作副本對齊（0/12）或補真退出證據。
4. HUMAN_REQUIRED 機械化審計包（PB-G01/G03/G05），裁決仍留獨立身分。
5. Chat/Work 宿主由 Owner 實機；Codex 已證。

## 發佈
- 本輪 checkpoint commit 已在 R（git log -1）；公開 clone 已有同內容 commit。
- `git push` 未完成：無已存憑證；Owner 以既有 Maker 流程推送 PR #8，或授權後由主控推送。


## R22
- 新工具：jq_packet_check（17/17）、dossier_check（10/10）、provenance_check（7/7）；交付工具測試 36。
- provenance：runtime deps []、0 第三方 import、LICENSE/NOTICE hash；PB-G05/T-PIN/G-PROVIDER 已綁證據（仍 HUMAN_REQUIRED）。
- 公開 clone checkpoint：86c40d0（push 仍待憑證）。


## R22 收斂
- 所有剩餘動作集中於 product/delivery/OWNER-ACTIONS-R22.md（8 項，全部需 Owner／獨立權威／平台）。
- 工作副本含未升格新候選：本地 226/226 PASS；正式仍 226/291（79850e1）。



## R23（W0 接管）
- Artifact 三件已下載、SHA256 與控制包相符；`BINDINGS-R22.json` 32/32 PASS。
- 公開交付分支已 push：`47e8e6e4b17d6952b613401e8d31bfe179cc5a58`；PR #8 head 同步。
- Maker token identity `shw097`，仍具 repo admin（F1 未解）；不得用於升格。
- 正式仍 226/291、JQ NOT_PASS、tasks 0/12；下一步 W1/W2/W4/W5。

## R23 續（r2）
- W0：三 artifact 下載＋SHA 相符；BINDINGS-R22 32/32；交付分支已 push（c787f02），PR #8 head 同步。
- 穩定身分：新增 content_digest；compile/build 兩次相同；226/226 PASS；舊 determinism CR superseded。
- W1：qualified_check 工具＋10 負測；實測 Maker 無 workflow/checks 權限；producer 必須是受保護 Actions。
- 待 Owner：token 輪替、workflow 部署、main ruleset、Chat/Work、JQ、OVE、promotion。


## R23 本地補強（未公開）
- 乾淨重建：空 workspace、tree digest 不變、pytest 0、chain COMPLETE（CLEAN-REBUILD-R23.json）。
- AC10 真實無權寫入證據；WEAK-OBSERVED-R23 補強 7 案語義。
- 上述 evidence 依審查僅留本地，未推送；公開遠端仍為 1957c10。



## R23：v34b 正式候選
- 新候選 `78f34ea75fd05ef6dbeccc5710338e05d7fbbca6`（candidate-v34b-flat）於受保護 run `47987479003` attempt 1 **PASS**：三 job success、226 案、228 checks、七項 required 全 true。
- 三個 artifact SHA 與 API digest 相符；artifact raw 與本機重判 **226/226 MATCH**。
- trust-root 仍 `fb7c1a6…`；v34b **尚未升格**，正式升格仍待獨立管理面。

## STEP 0A（2026-12-08）— 修補編制交付
- 狀態：**PARTIAL**；四類工件、核驗、獨立反查、本地 commit 完成；公開推送待 Owner 明示核准（未發生遠端寫入）。
- 交付：M\STEP0A-REPAIR-2026-12-08\delivery\（r2.1、GOAL、薄 PROMPT、ADOPTION-SUMMARY、W0-HANDOFF、VERIFICATION、PUBLIC-PUSH-STATUS）。
- AMBP 候選：R\PA-ASES_AMBP\candidates\2026.12.08-STEP0A-r1\（PROPOSED；未改 canonical spec／ACTIVE-TARGET）。
- 本地分支：step0a/repair-2026-12-08（head 以 git log -1 為準）。
- 下一步：Owner 核准公開推送並採用；新 Session 依 W0-HANDOFF.md 進 W0，再按 r2.1 W1–W5。
## STEP 0A 採用與施工授權（2026-12-08 20:01 +08）
- Owner 明示採用 STEP 0A 四類工件；construction_authorized=true。
- active 控制包：R\控制包 ＋ 薄 PROMPT\PA-ASES_施工實作_ODD-SDD_工作流控制包_r2.1.md。
- active GOAL／薄 PROMPT：同名檔已替換；舊版備份於 STEP0A-REPAIR-2026-12-08\originals\pre-adoption-2026-12-08\。
- AMBP A01–A08 候選授權 W0 落盤；canonical spec／ACTIVE-TARGET 未改。
- 施工授權：最長 12h、額外 NT、最多 3 個活動 Native subagents、同 RCA 最多 2 策略、不重置配額；W0 先核實際平台 grant／餘額。
- W0 尚未開始；入口：R\控制包 ＋ 薄 PROMPT\START-HERE-2026-12-08.md 與 STEP0A-REPAIR-2026-12-08\delivery\W0-HANDOFF.md。
## STEP 0A 正式落盤完成（2026-12-08）
- ACTIVE-TARGET → 2026.12.08-local.5-step0a；舊 2026.12.05-local.4 已移入 
evisions\_archive。
- manifest 158／158、payload hash、canonical spec 7e647814…、27／156／291／291／12、OpenSpec strict PASS。
- 施工控制包 r3 active；薄 PROMPT 已同步；GOAL 原文保留。
- READPATH-VERIFICATION：all_pass。
- 全量備份：_backups\PA-ASES_AMBP_pre-2026.12.08-step0a-2001。
- W0 先讀回確認，再啟動 W1–W5；本次未啟動產品施工，產品仍 PRODUCT_HOLD。
## R25 最終狀態（2026-12-08）
- W0 READBACK PASS；A08 根因已定位（原始 local.4 ZIP 自我索引過期），未改原 manifest，正式 errata 待批准。
- Codex host readback：fde-stack 0.1.0 對齊；blueprint compiler host 0.3.0 vs dist 0.1.0 列 finding。
- 新專案縱貫：cw-fixture/1 → bundle 1f743c3b… → import PASS → bmk 3/3 tests PASS。
- 公開 checkpoint：session-2026-12-07-product @ 9f10ba0（PR #8 open）；推送後已遠端讀回。
- 正式仍 226/291、JQ NOT_PASS、tasks 0/12；A05/A08/Chat-Work/JQ/65 案仍 HOLD，集中見 delivery/ACTION-REQUIRED-R25.md。


## R25 最終資格（2026-12-09）
- candidate-r25-flat @ 4765ad1 受保護 run 48086973977 attempt 1：scope product-r25-flat-final，verdict PASS。
- product_subject.required=true、ok=true、required_checks_ok=true，226 案 0 rejected；JQ J1–J4 true，J5 待獨立簽署。
- 公開 PR #8 head 32ede16（僅推送已審核源碼、文件與去敏資格摘要；17MB artifact/raw 留本機，未公開）。
- 仍未完成：65 案獨立裁定、J5、Chat/Work 真宿主、pa-ase/qualified 部署與正式 promotion；整體仍 PARTIAL/HOLD。





## R25 最終停點（2026-12-09）
- 已完成：candidate-r25-flat @ 4765ad1 受保護 run 48086973977（scope product-r25-flat-final）PASS；product_subject.required/ok/required_checks_ok 全 true，226 案 0 rejected；JQ J1–J4 true。
- 已完成：EOL-stable package lock、扁平 candidate 排除 projection、凍結 core/2026.12.07-r1、baseline local.5-step0a、compiler plugin 0.3.0、B6 content rebuild、BX10 清潔、D01–D18（15 proven／3 partial）、A08 errata CR candidate、剩餘案 binding 摘要。
- 公開：PR #8 head 32ede16（去敏摘要；大型 artifact/raw 留本機）。
- 真實阻斷（需外部）：J5 獨立 authority 簽署；226 之外六十五項的獨立裁定；Chat/Work 真宿主使用；pa-ase/qualified 部署與正式 promotion；A08 原 CR/ADR 批准。
- 狀態：PARTIAL／BLOCKED；不宣告 PRODUCT_QUALIFIED／DELIVERED／CLOSED。

## 施工控制包 r3.1 修補（2026-12-08）
- active r3.1：4b3bb7c1…；舊 r3 bbbde6b9… 保留備份，只作歷史。
- 薄 PROMPT：a6754721…；GOAL 099ba035… 原文保留；ACTIVE 記錄已指向 r3.1。
- R25 W0 已 PASS；promotion subject 以 4765ad1／run 48086973977／PR #8 f17fa78 為準；6799fcd 只作歷史。
- 五項修補已寫入 r3.1 §2／§3 W0／§4.1／§4.3／§5／§6；原 AMBP／產品成果／保護規則未改。
- 公開分支 step0a/repair-2026-12-08 head 9bbf9e3…；公開 r3.1 8de16caf…；AMBP manifest 158／158。

## R25 TaskRef 完成（2026-12-09）
- candidate-r25-taskref @ c86e658；受保護 run 48101949380（scope product-r25-taskref）PASS；product_subject.required/ok/required_checks_ok 全 true，226 案 0 rejected；J1–J4 true。
- 新接縫：`pa_ases execute --registry <project registry.py>`；bmk bundle T01–T03 APPLIED，A1–A3 3/3 PASS。
- 公開 PR #8 head 32ede16（源碼、TaskRef 證據、去敏資格摘要；大型 artifact/raw 留本機）。
- 仍未完成：六十五項獨立裁定、J5 簽署、Chat/Work 真宿主、required check 與正式 promotion。


- 新增 INSTALL-VERIFY-R25-TASKREF：install/dist_digest/ui_start/upload/backup/restore/rollback/version 全 true（dist_digest df47e184…）。


- OVE 9 runs x 12 metrics 已 MEASURED（o2d-v1/report.json）；JQ 仍 NOT_PASS，等獨立裁決。公開 head 32ede16。


- TaskRef interrupt/resume：STOPPED_FOR_INTERRUPT -> reuse T01 -> STOPPED -> reuse T01/T02 -> COMPLETE；產物 tests 3/3 PASS。公開 head 32ede16。


- B5：vN c86e658 私裝入口經 self-update TaskRef 產生 vN+1 5a4fa07（bundle-info 新命令）；vN+1 受保護 run 48105580467 PASS；B6 兩次 rebuild content_digest 612e6516… 相同。公開 head 32ede16。


- PR #8 product tree 已同步 vN+1 bundle-info 功能與繁中 USER-GUIDE；head 32ede16。


- A05 部署準備：promote_safe.py + PROMOTE-SAFE-PREP.md（9/9 tests）；不連網/不停保護/不讀憑證；實際 GO 待隔離管理面。公開 head 32ede16。


- BX04 由 PINS-R25-VNEXT 補齊；BX01-10 目前 9 proven／1 partial（BX07 Chat/Work）。公開 head 32ede16。


- 真 ChatGPT Chat：產出四 PACK+dag，chat_bundle bundle ad6e62…，import PASS；vN+1 TaskRef builder 建 bmk T01–T03 APPLIED，A1–A3 3/3 PASS。公開 head cbae14c。


- 真 ChatGPT Work：GPT-6.2 Sol 高在 workspace 建 bmk.py/test_bmk.py/README.md，6 tests PASS，8 併發同 URL 只一筆；D01-D18 18/18（12 PROVEN＋6 PROVEN_LOCAL）。公開 head cbae14c。

- 65 案獨立 review 已提交 ChatGPT Work（review packet 38.6KB）；CUA session 連續 timeout，回應尚未消費，未計入 verdict；tab 可能仍在處理。


- 65 案獨立 Work 審查完成：2 PASS（BX01/BX02）／0 FAIL／63 HOLD；明細 WORK-INDEPENDENT-REVIEW-R25.json。正式仍 226/291，不把 2 PASS 逕行加計。公開 head cbae14c。


## R25 續（2026-12-09）— 逐案凍結預期、可裁決材料與 fail-closed 閘門
- 新增 `evidence/CASE-DOCKET-R25.json`／`.md`：65/65 案均含**逐字凍結預期**（權威 `acceptance/cases.tsv`）、權威錨點、證據清單（存在性＋SHA256 驗證）、殘餘缺口與關閉條件。
- 新增 `delivery/ADJUDICATION-SIGNOFF-R25.md`：單一逐案簽署表（PASS/FAIL/HOLD＋依據＋簽署識別），供具權限之獨立裁決者使用。
- 新增 `evidence/BX03-REGRESSION-R25.json`：vN `c86e658`／run `48101949380` 與 vN+1 `5a4fa07`／run `48105580467` 的 trusted/oracle digest 全同、226 案 exact set 相同、0 變更、全數 ACCEPTED。
- 新增 `evidence/BX08-REPAIR-DIFF-R25.json`（故障碼、修補內容、T02 attempt 2 APPLIED、事件序列）與 `evidence/BX09-SAME-VERSION-R25.json`（同版 134/134 檔相符、content_digest 相同、LKG 讀回）。
- 新增 `evidence/AC-TEST-MATRIX-R25.json`：72 測試、71 PASS、1 環境 skip（有替代覆蓋）、critical fail/skip=0、AC→測試對照。
- 新增 `evidence/OWNER-INTERVENTION-R25.json`：3 個 TaskRef run、20 事件、owner interventions = 0。
- 新增 `evidence/RELEASE-GATE-R25.json`：FAIL-CLOSED 釋出閘門，`releasable=false`；35 項必要 gate 皆待獨立裁決，未解 finding 不得被新 PASS 掩蓋。
- `verify_all`（mission layout）：**PASS 5/5**（status CONSISTENT 0、jq 17/17、dossier 10/10、provenance 7/7、guide 4/4）。
- 公開 head：`session-2026-12-07-product` @ `5c106fd2e5494a1d4e54d96dd63d8cd725cd2d1b`（PR #8），已遠端讀回。
- 沿用 Owner 追加要求：Work 相關測試以 Owner 已開 GPT APP 獨立視窗、預設 DeepSeek 模型執行，不另開新視窗。
- 仍未完成（需外部）：65 案獨立裁決與 J5、Chat/Work plugin 同版安裝、`pa-ase/qualified` required check 與正式 promotion、A08 CR 批准。整體仍 **PARTIAL／HOLD**，不宣告 PRODUCT_QUALIFIED。


## R25 續二（2026-12-09）— Work 真宿主（DeepSeek 預設）與缺口補實
- Work 依 Owner 指示在**已開 GPT APP 獨立視窗**、模式 Work、模型 `OpenCode Go · DeepSeek V4.1 Flash 高` 執行；未另開新視窗。
- Work 首輪裁決（14 案）：0 PASS／0 FAIL／14 HOLD，逐案列出缺件；證據 `evidence/WORK-INDEPENDENT-REVIEW-R25D.json`（advisory，非正式 JQ）。
- 依其缺件新增並已測試：
  - `evidence/SBT-IBT-EXACT-SET-R25.json`：226 run IDs 全在 291 exact set，65 案明確列出（G-VERIFY）。
  - `evidence/PIN-GATE-R25.json` + `product/delivery/tools/pin_gate.py`（8/8 負測）：現有 pins 缺 vuln pin → REFUSE；補記錄後 → ADMIT（T-PIN）。
  - `evidence/BX08-INTERRUPT-R25.json`：真實 process kill（非 stop_after），重跑後 T01 未重做、T02/T03 APPLIED、產物 3 tests PASS（BX08）。
  - `evidence/BX09-DIGEST-RECONCILIATION-R25.json`：dist_digest 為 per-build（created_at）、content_digest 為身分；LKG 切換/回滾時序（00:19:22→00:19:24）已列出（BX09）。
- Work 補充封包（四案）已送出，尚未回覆；訊息在「確認裁決封包」對話中，可續取。
- `verify_all`（mission layout）：PASS 5/5。
- 公開 head：`session-2026-12-07-product` @ `f8e21df`（PR #8）。
- 仍未完成：65 案獨立裁決與 J5、Chat/Work plugin 專屬安裝、required check 與正式 promotion、A08 CR。整體仍 PARTIAL／HOLD。


## R25 續三（2026-12-09）— Work 補充裁決 2 PASS 與五項缺口補實
- Work 補充裁決（同視窗、DeepSeek 預設）：**2 PASS（CTRL01:BX08、CTRL01:BX09）／0 FAIL／2 HOLD（SRC06:G-VERIFY、SRC06:T-PIN）**；`evidence/WORK-INDEPENDENT-REVIEW-R25E.json`。
- T-PIN：逐維度實跑 `pin_gate.py`——provider/runtime 缺、rights/licence 缺、host parity 缺、host parity UNKNOWN、vuln 缺、candidate 格式錯，各自 **REFUSE（exit 1）**；完整記錄 **ADMIT（exit 0）**；8 個測試逐名列出（`PIN-GATE-MATRIX-R25.json`）。
- GQ/GS：`AC-QS-MAPPING-R25.json` 顯示 **AC-Q01–Q11 與 AC-S01–S11 共 22/22 在受保護 run 皆 ACCEPTED**；餘下為 paper/live 分離與 CR-05/CR-06 治理狀態。
- AC04：`HOST-TRIGGER-OUTPUT-R25.json` 把 Chat（四 PACK＋dag，bundle/回應 digest）、Work（bmk.py/test/README，6 tests）、Codex（TaskRef T01–T03，3 tests）逐一綁定 trigger→output→verification。
- G-RECOVERY：`W0-RECONCILIATION-R25.json`—W0 三件 artifact digest、raw recompare **MATCH 226/226**、UNKNOWN 先對帳、失敗紀錄 `events.jsonl` 與 task state 逐檔 SHA256。
- G-EVIDENCE：`FINDINGS-CLOSURE-R25.json`—14 項 finding **12 FIXED／2 OPEN**（F-R20-07 tasks.md、F-R20-08 升格），每項附依據或外部依賴。
- `verify_all`：PASS 5/5。公開 head：`fe0c378`（PR #8），已讀回。
- 仍未完成（需外部）：65 案獨立裁決（Work 只給 2 PASS 建議，未計入正式）、J5、Chat/Work plugin 專屬安裝、required check 與正式 promotion、A08 CR。整體 **PARTIAL／HOLD**。


## R25 續四（2026-12-09）— 升格就緒實跑與 Slice 退出審計
- `evidence/PROMOTION-READINESS-R25.json`：以候選 `5a4fa07…`／run `48105580467` 實跑 `promote_safe.py` → **NO_GO**，原因 `CANDIDATE_NOT_ANCESTOR`（main `4652d8d` 非候選祖先，無法 fast-forward）＋ `REQUIRED_CHECK_NOT_ENFORCED/NOT_SUCCESS/SOURCE/SUBJECT`；完整記錄則回 **GO**，證明工具可用且 fail-closed。
- `evidence/SLICE-EXIT-AUDIT-R25.json`：鏈上完成 **S01/S02/S03/S06/S09**；exit 已過但被 S05 阻擋 **S07/S08/S10/S11**；自身 exit 未成立 **S04/S05/S12**。main 的 9/12 無證據支撐、工作副本 0/12 正確（F-R20-07 維持 OPEN）。
- ACTION-REQUIRED 新增 §H：升格 NO_GO 原因與 slice 審計；升格除 required check 外，還需先解決 **main 與候選的分叉**（合併或重建後重新受保護驗收）。
- `verify_all`：PASS 5/5。公開 head：`5781992`（PR #8），已讀回。
- 仍未完成：65 案獨立裁決與 J5、Chat/Work plugin 專屬安裝、required check＋分叉處理＋正式 promotion、A08 CR。整體 **PARTIAL／HOLD**。


## R25 續五（2026-12-09）— 分叉解除：mainline 候選受保護 PASS
- 發現並證實：候選歷史根 `78f34ea` 與 main 根 `552040e` 不同（無共同祖先），原候選 **不可能 fast-forward**。
- 解法：以「同樹重掛父提交」建立 `3743fc746123deb536827c1307eb228a85b9d02b`（branch `candidate-r25-mainline`），tree 與 `5a4fa07` 完全相同（`a19c543…`），父提交為 main `4652d8d`；**未改任何產品內容**。
- 受保護 run `48127261693`（scope `product-r25-mainline`）**PASS**：226 案、trace 291、product_subject required/ok/required_checks_ok 全 true、J1–J4 true、trusted harness 同 digest。證據 `evidence/QUALIFICATION-R25-MAINLINE.json`。
- `promote_safe` 以新候選重跑：ancestor=true、fast-forward 可行；**NO_GO 僅剩 required check**（`REQUIRED_CHECK_NOT_ENFORCED/NOT_SUCCESS/SOURCE/SUBJECT`），補上後即 **GO**（`evidence/PROMOTION-READINESS-R25.json`）。
- 公開 branch 已推 `candidate-r25-mainline`；文件 head `0aa4ffe`（PR #8）。
- 仍未完成：65 案獨立裁決與 J5、Chat/Work plugin 專屬安裝、required check 部署＋隔離管理面 promotion、A08 CR。整體 **PARTIAL／HOLD**。


## R25 續六（2026-12-09）— 授權鏈與安全態勢
- `evidence/GRANT-CHAIN-R25.json`：Owner delegation → approval（`…STEP0A`，subject `7e647814…`）→ ACTIVE-TARGET baseline → live trust-root `fb7c1a6c…`（ls-remote 讀回）→ 受保護 run `48127261693` → 三件 artifact digest。
- 發現 `GRANT-01`（MEDIUM）：ACTIVE-TARGET 記錄的 `trust_root.commit=3f6795b6…` 已過期，live 為 `fb7c1a6c…`；需 Writer 以讀回證據刷新指標（未自行改動）。
- `evidence/SECURITY-POSTURE-R25.json`：零第三方執行期依賴、stdlib-only、6 項安全測試（路徑攻擊、secret 不入 log、無網路、UTF-8、大小上限、錯誤訊息）全 PASS、host 拒絕證據；殘餘為離線無法做外部 CVE 掃描與 rights 簽署。
- `verify_all`：PASS 5/5。公開 head：`09ae97d`（PR #8），已讀回。
- 仍未完成：65 案獨立裁決與 J5、Chat/Work plugin 專屬安裝、required check 部署＋隔離管理面 promotion、A08 CR。整體 **PARTIAL／HOLD**。


## R25 續七（2026-12-09）— 任務台帳（逐需求證據）
- `evidence/MISSION-AUDIT-R25.json`：22 項需求逐項列狀態與證據；8 PROVEN、2 PROVEN_LOCAL、1 EVIDENCE_COMPLETE、8 PARTIAL、3 BLOCKED_EXTERNAL；總判定 **NOT_COMPLETE**。
- 台帳明確標示：正式 226/291、JQ NOT_PASS、product_stage PARTIAL_HOLD、deliverable=false；外部阻擋五項（65 案＋J5、required check＋promotion、A08 CR、Chat/Work plugin 安裝、Owner 使用見證）。
- `verify_all`：PASS 5/5。公開 head：`367f730`（PR #8），已讀回。


## R25 續八（2026-12-09）— 以升格主體實測建置／安裝／回復
- 由 `3743fc7` 全新 detached checkout：兩次 `deliver build` → **content_digest 相同**（`a13dfaef…`）、dist 僅 created_at 不同；135 檔。
- `deliver install` → 135/135 readback ok；再安裝第二份 → LKG 輪替；`deliver rollback` → 還原 `5d5a9c34…`（0.1.0）。
- `pytest tests`：**72 passed / 1 skipped**（環境 skip）。
- 證據 `evidence/MAINLINE-DELIVERY-R25.json`；與 B6 的 `612e6516…` 不同，原因為 B6 重建的是較早的 product-tree 快照，之後交付文件有變；各自樹內皆具決定性（已如實記錄）。
- 事故與處置：一次安裝腳本誤用 PowerShell 唯讀變數 `$HOME`，導致 `Remove-Item` 指向 `C:\Users\user`；指令因「使用中」失敗。已即時核對：使用者根目錄無 `core/src/delivery/scripts`、無 `install-receipt.json`，`Documents`／`.codex` 完好，**無任何檔案被寫入或刪除**；隨後以白名單前綴守衛重做成功。
- `verify_all`：PASS 5/5。公開 head：`e716656`。


## R25 續九（2026-12-09）— 受保護負測與凍結 digest 逐案綁定
- `evidence/NEGATIVE-TESTS-R25.json`：受保護 run `48127261693` 的 8 項 metamorphic negative（spec／cases／exact set／fixture／freeze／oracle+manifest 竄改皆拒、control 接受）與 11 項凍結 digest（oracle、cases、exact set…expected==actual）逐項綁定。
- 綁定到 `SRC04:T20`、`SRC05:T17`、`SRC06:T-INDEP`、`SRC06:G-INDEPENDENCE`、`SRC06:G-VERIFY`，把原本「間接」的敘述改為可核對的逐項結果。
- docket 與簽署表同步重建（65/65 證據齊備）。`verify_all`：PASS 5/5。公開 head：`300ff73`。


## R25 續十（2026-12-09）— BX 矩陣對齊主體
- `evidence/BX01-10-R25.json` 重建：候選改為升格主體 `3743fc7`（同樹 `5a4fa07`），逐項改綁新證據（BX03 回歸、BX08 真實中斷、BX09 digest 對帳、Work 補充 PASS）。
- 現況：**8 PROVEN＋1 PROVEN_MACHINE（BX03，J5 待簽）＋1 PARTIAL（BX07 Chat/Work plugin）**。
- 任務台帳同步（BX 列更新）。`verify_all`：PASS 5/5。公開 head：`1bcd5d7`。


## R25 續十一（2026-12-09）— 裁決卷宗與簽署表一致性自檢
- `evidence/DOCKET-CHECK-R25.json`：12 項檢查全 PASS——
  65 筆、ID 唯一、與剩餘集完全相同、全部在權威 cases.tsv、與受保護 run 的 226 案**無交集**、
  **凍結預期逐字等於權威 expected**、權威錨點一致、證據全存在、簽署表 65 列且 ID 集合相同、spec sha 與 ACTIVE-TARGET 相符。
- 意義：Owner／獨立裁決者要簽的那份表，已用獨立程式驗證沒有轉錄錯誤或漏案。
- `verify_all`：PASS 5/5。公開 head：`c291696`。


## R25 續十二（2026-12-09）— 隔離管理面用的 fail-closed 升格執行器
- 新增 `product/delivery/tools/promote_apply.py`＋`tests/test_promote_apply.py`（**7/7 PASS**）：`verify()` 必須 GO → live main 必須等於記錄值 → live ruleset 必須 active 且無 bypass → 必須 fast-forward → `force=False` 更新 → **readback 相等**；token 只從環境變數讀、不落檔。
- 無憑證 dry-run：**REFUSED MISSING_TOKEN_OR_REPO**（證明不會自行取用憑證）。
- 證據 `evidence/PROMOTE-APPLY-R25.json`；`PROMOTION-READINESS-R25.json` 已加 executor 欄位。
- 註：此工具屬「管理面執行器」，不改變已合格的 subject `3743fc7`（subject 仍以該 commit 為準）。
- `verify_all`：PASS 5/5。公開 head：`6819f48`。


## R25 續十三（2026-12-09）— main 規則實地讀回與 PR 執行器
- 實讀 `rulesets`：除 trust-root `28907936` 外，另有 **`28904758 PA-ASES protected main`（active）**，規則含 `pull_request`（核准 0、允許 merge/squash/rebase）、`non_fast_forward`、`deletion`；**無 required_status_checks**；bypass 為空；舊 branch protection API 404。
- 影響：**直接更新 main ref 會被拒**；promotion 必須走 PR 合併。原 `promote_apply.py`（ref PATCH）不適用，已改寫為 PR 流程並加 tree 檢查——**11/11 測試**、無憑證 dry-run REFUSED。
- 證據：`evidence/MAIN-RULESET-R25.json`、`evidence/PROMOTE-APPLY-R25.json`；`PROMOTION-READINESS-R25.json` 與 ACTION-REQUIRED §H 已更新策略。
- `verify_all`：PASS 5/5。公開 head：`3ac3974`。


## R25 續十四（2026-12-09）— 升格 PR #10 開立（未合併）
- 開立 `candidate-r25-mainline → main` 的 PR #10；讀回 open／mergeable=true／clean／195 files。
- 未合併、未停保護、未 force；交有權面審核合併。證據 `evidence/PROMOTION-PR-R25.json`。
- 公開 head：`366615d`。


## R25 續十五（2026-12-09）— PR #10 可供審核
- 重新讀回：PR #10 仍 open、mergeable=true、head `3743fc7`；main 仍 `4652d8d`；rulesets 仍為 28904758／28907936（無新增 required check）。
- 修正 PR 說明（原本錯誤指向本 PR 內不存在的 `product/projection/evidence/`），改指向 PR #8 分支的正確證據路徑；並加上 reviewer 證據地圖留言（comment `7527354938`）。
- 證據 `evidence/PROMOTION-PR-R25.json` 已更新（description_revised、reviewer_comment_id、revalidation）。公開 head：`cf22ebd`。


## R25 續十六（2026-12-09）— 外掛來源與現況重驗
- 重驗外部狀態：PR #10 仍 open／未合併；main 仍 `4652d8d`；rulesets 未變。
- `evidence/PLUGIN-ORIGIN-R25.json`：Codex 已安裝 `pa-ases-fde-stack` 0.1.0（remote id `Plugin_650313b688448191aae95f0c809c4919`、9 檔含 SHA256），來源為 Owner 自己的 remote marketplace；Chat／Work 安裝仍待 Owner。
- 嘗試以 UI 讀取 Work 外掛商店時因視窗幾何不可用失敗（未進行任何安裝）；已改用檔案系統證據記錄來源。
- 公開 head：`91dc94f`。


## R25 續十七（2026-12-09）— 安全交付 commit 合格，PR #11
- 發現 PR #10 合併會：改兩個 workflow 各一行（空白）＋刪除 `receipt-unpacked/protected-receipt.json`；已關閉 #10。
- 以 main 為父、保留 main 的 `.github` 與 `receipt-unpacked`，疊加合格產品 → `9cdf10a`（tree `cb9f405…`），差異 192 檔、+16,254／−15、**0 刪除**、**0 workflow 變更**。
- 受保護 run `48135657381`（scope `product-r25-delivery`）**PASS**：226 案、trace 291、product_subject 全 true、J1–J4 true、J5 待簽。
- 已開 **PR #11**（open，未合併）；#10 已關閉並留說明。公開 head：`4f4950d`。


## R25 續十八（2026-12-09）— 交付 PR 的產品身分證明
- 以 `9cdf10a`（PR #11）建置 → `content_digest a13dfaeff24bfb3b74bdb8c23cfad9f726fbe2ce04fb74e51bd39f5958eac845`，與合格主體 `3743fc7` 的建置**完全相同**、135 檔。
- 三者差異僅 `.github/`、`receipt-unpacked/`、`tasks.md`，**不影響產品內容**；且 `9cdf10a` 本身已有受保護 run `48135657381` PASS。
- 重驗：PR #11 仍 open、mergeable、head `9cdf10a`；PR #10 已 closed。
- 證據 `evidence/DELIVERY-CONTENT-IDENTITY-R25.json`。公開 head：`29adf45`。


## R25 續十九（2026-12-09）— JQ 快照對齊交付 run
- `evidence/JQ-5D-R25.json` 快照改指向交付 run `48135657381`／candidate `9cdf10a`／scope `product-r25-delivery`；維度判決**未變**（OVE MEASURED_PENDING_INDEPENDENT、RCV/IAQA/GACA/EIFS PARTIAL、合取 NOT_PASS）。
- 同步補入交付證據：RCV/IAQA 加 run 48135657381、GACA 加 main ruleset 28904758（PR 規則、無 bypass、無 required check）、EIFS 加交付 artifact digests。
- 公開 head：`0952e60`。外部狀態重驗：PR #11 仍 open、main 仍 `4652d8d`。


## R25 結案（2026-12-09）— CLOSEOUT／HANDOFF／衛生
- 產出 `delivery/CLOSEOUT-R25-CONTINUATION.md`、`delivery/HANDOFF-R25-CONTINUATION.md`；已上推 docs 分支（PR #8）。
- 升格稽核 `evidence/PROMOTION-STATUS-AUDIT-R25.json`：main 仍無產品（PR #11 open）；證據在本機＋PR #8 分支；私人安裝已改建置到 `R\PA-ASES_PRIVATE`。
- 私人安裝 `evidence/PRIVATE-INSTALL-R25.json`：0.1.0、135 檔、readback 全 true、dist `bc8dce15…`。
- 衛生 `evidence/HYGIENE-R25.json`：移除 2 個 scratch worktree、6 個暫存目錄、18 個中間檔、82 個快取；保留所有被證據引用的 work 目錄。
- `verify_all` PASS 5/5；公開 head：`08a4386`。
- 狀態不變：226/291、JQ NOT_PASS、PARTIAL_HOLD、Goal blocked。


## R25B（2026-12-09）— T22 可執行 Fail-Closed Release Gate 落地
- 新增 `product/delivery/tools/release_gate.py`：把「未解 finding 不得被新 PASS 掩蓋」變成 exit code（ADMIT=0／REFUSE=1，預設 REFUSE）。35 個 gate 必須逐案具備**同 subject、可信 allowlist、≤72h、證據存在且 sha256 相符**的獨立 PASS；任一 non-FIXED finding、JQ 非 PASS、promotion 非 GO、空清單、缺簽、自簽、過期、subject 不符、證據缺/超界/digest 不符、board 標示 evidence 未完整，一律 REFUSE。
- 實跑現況：subject `9cdf10a` → **REFUSE 41 reasons**（35 未裁決＋F-R20-07/08＋JQ NOT_PASS＋promotion NO_GO）。正控（合成完整記錄）→ **ADMIT 0 reasons**，證明不是死鎖。證據 `evidence/RELEASE-GATE-EXECUTED-R25B.json`。
- 聚合接線：`verify_all` 新增 optional `--release-gates/--subject/--trusted-principal`；未提供時 SKIP（維持 5/5），提供且 REFUSE 時整體 **FAIL**（實測 failed=['release']）。
- **F-R25B-01（HIGH，已修）**：`verify_all --base M` 的 product 實際解析到 `M\product`（R24 `cee9ed5`），先前 PASS 5/5 量的是舊樹而非交付主體。已加 `--product`／`--evidence`，以 R25 工作樹重跑：預設 PASS 5/5、帶 release FAIL（正確）。舊紀錄仍可視為 R24 樹的檢查，但不得再引用為 `9cdf10a` 的證據。
- 測試：新增 22 個負向測試；delivery tools 120 passed；core 70 passed／2 skipped／0 failed。
- SRC06:T-PIN：9 個逐字 CLI process（exit/stdout/stderr 全錄），provider/runtime、license、host parity 缺、parity UNKNOWN、vulnerability、candidate 格式、third-party、spec digest 各自 REFUSE；baseline ADMIT。證據 `evidence/PIN-GATE-VERBATIM-R25B.json`。
- 簽署工具：`evidence/ADJUDICATION-GATES-TEMPLATE-R25B.json`（35/35 gate、每筆證據含 sha256；AMBP 檔以絕對路徑綁定）。空白模板餵入閘門 → REFUSE 144（4 個欄位問題 ×35＋2 open finding＋JQ＋promotion），證明未簽名不能通關。
- `CASE-DOCKET-R25` 的 T22 residual_gap（gate 不存在）由本節取代；docket 未重建，避免改動已自檢的 65 案簽署表。
- 未變：正式 226/291、JQ NOT_PASS、tasks 0/12、main `4652d8d`、PR #11 未合併；35 gate 仍需獨立簽署。
